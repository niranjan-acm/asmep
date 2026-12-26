from dataclasses import asdict
from decimal import Decimal

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import (
    Company,
    CTCAllowanceSlab,
    CTCConfiguration,
    CTCProfessionalTaxSlab,
    CTCProposal,
    Location,
)
from modules.hrms.selectors import ctc_selectors as selectors
from modules.hrms.services.ctc_calculator import Rules, calculate

RATES = (
    "basic_percent",
    "hra_percent",
    "employee_pf_percent",
    "employer_pf_percent",
    "fixed_pf",
    "esi_limit",
    "employee_esi_percent",
    "employer_esi_percent",
    "gratuity_percent",
)


def _audit(actor, obj, action):
    record_audit(actor=actor, entity_type=obj._meta.label, entity_id=obj.pk, action=action)


def _company(pk):
    company = Company.objects.select_for_update().filter(pk=pk, is_active=True).first()
    if not company:
        raise DomainError("Select an active company.")
    return company


def _check_bands(company, allowances, taxes):
    groups = {None: set()}
    for entry in allowances:
        if entry["gross_from"] in groups[None] or min(entry.values()) < 0:
            raise DomainError("Check allowance amounts and duplicate thresholds.")
        groups[None].add(entry["gross_from"])
    for entry in taxes:
        if not entry["location"]:
            raise DomainError("Select a tax location.")
        starts = groups.setdefault(entry["location"], set())
        if entry["gross_from"] in starts or min(entry["gross_from"], entry["amount"]) < 0:
            raise DomainError("Check tax amounts and duplicate thresholds.")
        starts.add(entry["gross_from"])
    if any(0 not in starts for starts in groups.values()):
        raise DomainError("Start allowance slabs and each location's tax slabs at zero.")
    locations = set(groups) - {None}
    if Location.objects.filter(company=company, is_active=True, pk__in=locations).count() != len(locations):
        raise DomainError("Select active locations in the configuration company.")


@transaction.atomic
def create_configuration(*, actor, company, name, effective_from, allowance_slabs, professional_tax_slabs, **rates):
    selectors.require(actor, "ctc.create")
    org = _company(company)
    if not name.strip() or set(rates) - set(RATES):
        raise DomainError("Check configuration name and rates.")
    try:
        Rules(**rates)
    except ValueError as exc:
        raise DomainError(str(exc)) from exc
    _check_bands(org, allowance_slabs, professional_tax_slabs)
    last = CTCConfiguration.objects.filter(company=org).aggregate(last=Max("version"))["last"]
    actors = {"created_by": actor, "updated_by": actor}
    config = CTCConfiguration.objects.create(
        company=org,
        version=(last or 0) + 1,
        name=name.strip(),
        effective_from=effective_from,
        **actors,
        **rates,
    )
    _audit(actor, config, "create")
    for entry in allowance_slabs:
        slab = CTCAllowanceSlab.objects.create(
            configuration=config,
            gross_from=entry["gross_from"],
            conveyance=entry["conveyance"],
            medical=entry["medical"],
            **actors,
        )
        _audit(actor, slab, "create")
    for entry in professional_tax_slabs:
        slab = CTCProfessionalTaxSlab.objects.create(
            configuration=config,
            location_id=entry["location"],
            gross_from=entry["gross_from"],
            amount=entry["amount"],
            **actors,
        )
        _audit(actor, slab, "create")
    return config


@transaction.atomic
def change_status(*, actor, configuration_id, activate: bool):
    selectors.require(actor, "ctc.activate")
    rows = selectors.configurations(actor)
    company_id = rows.filter(pk=configuration_id).values_list("company_id", flat=True).first()
    org = _company(company_id)
    config = rows.select_for_update().filter(pk=configuration_id, company=org).first()
    if not config or config.status != ("draft" if activate else "active"):
        raise DomainError("Configuration changed. Refresh and try again.")
    if activate:
        if rows.filter(company=org, status="active", effective_from=config.effective_from).exists():
            raise DomainError("An active version already starts on this date.")
        _check_bands(
            org,
            config.allowance_slabs.values("gross_from", "conveyance", "medical"),
            config.professional_tax_slabs.values("location", "gross_from", "amount"),
        )
    config.status = "active" if activate else "inactive"
    config.updated_by = actor
    config.save(update_fields=["status", "updated_by", "updated_at"])
    _audit(actor, config, "activate" if activate else "deactivate")
    return config


def _breakdown(row):
    values = asdict(row)
    for key in ("deductions", "net_salary", "employer_contribution", "rounding_adjustment"):
        values[key] = getattr(row, key)
    return {key: str(value) for key, value in values.items()}


def _estimate(app, params):
    config = selectors.effective(app.job.company_id)
    if not config:
        raise DomainError("Activate a CTC configuration for this company first.")
    allowances = {
        row.gross_from: (row.conveyance, row.medical) for row in config.allowance_slabs.filter(is_deleted=False)
    }
    taxes = config.professional_tax_slabs.filter(is_deleted=False)
    bands = None
    if taxes.exists():
        location = app.job.location_id
        if (
            not location
            or not Location.objects.filter(pk=location, company_id=config.company_id, is_active=True).exists()
        ):
            raise DomainError("Set an active company location on this vacancy for professional tax.")
        bands = dict(taxes.filter(location_id=location).values_list("gross_from", "amount"))
        if not bands:
            raise DomainError("Add professional tax slabs for the vacancy location.")
        if params.get("monthly_professional_tax"):
            raise DomainError("Professional tax is calculated from location slabs.")
    if set(params) - {
        "mode",
        "amount",
        "monthly_professional_tax",
        "annual_variable_pay",
        "annual_estimated_tds",
        "monthly_reimbursement",
    } or not {"mode", "amount"} <= set(params):
        raise DomainError("Invalid calculation inputs.")
    baseline = selectors.baseline(app)
    try:
        estimate = calculate(
            rules=Rules(**{key: getattr(config, key) for key in RATES}),
            allowance_bands=allowances,
            tax_bands=bands,
            current_annual_ctc=Decimal(baseline["current"]) if baseline["current"] else None,
            **params,
        )
    except ValueError as exc:
        raise DomainError(str(exc)) from exc
    return config, {
        **baseline,
        "application": str(app.pk),
        "configuration": str(config.pk),
        "version": config.version,
        "inputs": {key: str(value) for key, value in params.items()},
        "monthly": _breakdown(estimate.monthly),
        "annual": _breakdown(estimate.annual),
        "hike_percent": str(estimate.hike_percent) if estimate.hike_percent is not None else None,
        "tax_source": "location" if bands else "manual",
    }


def reopen_for_offer(*, actor, app, proposal):
    """Caller holds the application lock and has superseded its offer."""
    selectors.require(actor, "ctc.finalize")
    selectors.require(actor, "ctc.save")
    current = selectors.history(app).select_for_update().first()
    if not current or current.pk != proposal or not current.finalized_at or current.superseded_at:
        raise DomainError("Reload the current finalized proposal.")
    current.superseded_at = timezone.now()
    current.updated_by = actor
    current.save(update_fields=["superseded_at", "updated_by", "updated_at"])
    _audit(actor, current, "supersede")
    draft = CTCProposal.objects.create(
        application=app,
        configuration=current.configuration,
        snapshot=current.snapshot,
        revision=current.revision + 1,
        created_by=actor,
        updated_by=actor,
    )
    _audit(actor, draft, "create")


def preview(*, actor, application, inputs):
    app = selectors.application(actor, application)
    return _estimate(app, inputs)[1]


@transaction.atomic
def save_proposal(*, actor, application, inputs, reviewed, revision):
    selectors.require(actor, "ctc.save")
    app = selectors.application(actor, application, lock=True)
    _company(app.job.company_id)
    latest = selectors.history(app).first()
    if (latest and latest.finalized_at) or revision != (latest.revision if latest else 0):
        raise DomainError("Proposal changed or finalized. Reload before saving.")
    config, snapshot = _estimate(app, inputs)
    if snapshot != reviewed:
        raise DomainError("Calculation changed. Preview again.")
    item = CTCProposal.objects.create(
        application=app,
        configuration=config,
        snapshot=snapshot,
        revision=revision + 1,
        created_by=actor,
        updated_by=actor,
    )
    _audit(actor, item, "create")
    return item


@transaction.atomic
def finalize(*, actor, application, proposal):
    selectors.require(actor, "ctc.finalize")
    app = selectors.application(actor, application, lock=True)
    _company(app.job.company_id)
    item = selectors.history(app).select_for_update().first()
    if not item or item.pk != proposal or item.finalized_at:
        raise DomainError("Only the latest open proposal can be finalized.")
    params = {k: v if k == "mode" else Decimal(v) for k, v in item.snapshot["inputs"].items()}
    if item.snapshot != _estimate(app, params)[1]:
        raise DomainError("Calculation changed. Save a new proposal before finalizing.")
    item.finalized_at = timezone.now()
    item.updated_by = actor
    item.save(update_fields=["finalized_at", "updated_by", "updated_at"])
    _audit(actor, item, "finalize")
    return item
