from django.core.exceptions import PermissionDenied
from django.db.models import Prefetch
from django.utils import timezone

from kernel.common.exceptions import DomainError
from modules.hrms.access import ctc_rights
from modules.hrms.models import (
    Applicant,
    Company,
    CTCAllowanceSlab,
    CTCConfiguration,
    CTCProfessionalTaxSlab,
    CTCProposal,
    Location,
)


def require(actor, right: str) -> None:
    if right not in ctc_rights(actor):
        raise PermissionDenied


def companies(actor):
    require(actor, "ctc.view")
    return Company.objects.filter(is_active=True).order_by("name", "pk")


def locations(actor):
    require(actor, "ctc.view")
    return Location.objects.filter(company__tenant_id=actor.tenant_id, company__is_active=True, is_active=True)


def configurations(actor):
    require(actor, "ctc.view")
    return CTCConfiguration.objects.filter(
        is_deleted=False, company__tenant_id=actor.tenant_id, company__is_active=True
    ).prefetch_related(
        Prefetch("allowance_slabs", queryset=CTCAllowanceSlab.objects.filter(is_deleted=False)),
        Prefetch("professional_tax_slabs", queryset=CTCProfessionalTaxSlab.objects.filter(is_deleted=False)),
    )


def effective(company_id):
    return CTCConfiguration.objects.filter(
        company_id=company_id,
        status="active",
        effective_from__lte=timezone.localdate(),
        is_deleted=False,
    ).first()


def application(actor, application_id, *, lock=False):
    require(actor, "ctc.calculate")
    rows = Applicant.objects.select_related("job")
    if lock:
        rows = rows.select_for_update()
    app = rows.filter(
        pk=application_id,
        status=Applicant.Status.SELECTED,
        job__tenant_id=actor.tenant_id,
        job__company__tenant_id=actor.tenant_id,
        job__company__is_active=True,
    ).first()
    if not app or (app.candidate_id and app.candidate.tenant_id != actor.tenant_id):
        raise DomainError("Select an available application with an active vacancy company.")
    return app


def history(app):
    return CTCProposal.objects.filter(application=app, configuration__company_id=app.job.company_id, is_deleted=False)


def baseline(app):
    current = app.candidate.current_ctc if app.candidate_id else None
    expected = app.expected_salary
    if expected is None and app.candidate_id:
        expected = app.candidate.expected_ctc
    return {
        "current": str(current) if current is not None else None,
        "expected": str(expected) if expected is not None else None,
    }
