from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import Applicant, CTCConfiguration, CTCProposal, JobPosting, Location
from modules.hrms.selectors.ctc_selectors import effective
from modules.hrms.services import ctc_service as service

pytestmark = pytest.mark.django_db
D = Decimal
INPUTS = {"mode": "annual_ctc", "amount": D("600000")}


def draft(world, **overrides):
    data = {
        "actor": world.admin,
        "company": world.company.pk,
        "name": "Test rules",
        "effective_from": timezone.localdate(),
        "allowance_slabs": [{"gross_from": D("0"), "medical": D("250"), "conveyance": D("500")}],
        "professional_tax_slabs": [],
    }
    return service.create_configuration(**{**data, **overrides})


def activate(world, config):
    return service.change_status(actor=world.admin, configuration_id=config.pk, activate=True)


def selected(world, location=None):
    job = JobPosting.objects.create(company=world.company, location=location, title="Demo", status="open")
    return Applicant.objects.create(job=job, full_name="Demo", email="test@example.invalid", status="selected")


def test_effective_version_and_duplicate_day(world):
    with tenant_context(world.tenant.pk):
        first = activate(world, draft(world))
        later = activate(world, draft(world, effective_from=timezone.localdate() + timedelta(days=1)))
        assert (first.version, later.version) == (1, 2)
        assert effective(world.company.pk) == first
        duplicate = draft(world)
        with pytest.raises(DomainError, match="already"):
            activate(world, duplicate)
        service.change_status(actor=world.admin, configuration_id=first.pk, activate=False)
        assert effective(world.company.pk) is None
        assert activate(world, duplicate).version == 3


def test_invalid_slabs_and_rates(world):
    with tenant_context(world.tenant.pk):
        band = {"gross_from": D("0"), "medical": D("1"), "conveyance": D("2")}
        for bands in ([], [band, band], [{**band, "gross_from": D("1")}]):
            with pytest.raises(DomainError):
                draft(world, allowance_slabs=bands)
        with pytest.raises(DomainError):
            draft(world, basic_percent=D("101"))
        assert not CTCConfiguration.objects.exists()


def test_pt_and_allowance_rules(world):
    with tenant_context(world.tenant.pk):
        location = Location.objects.create(company=world.company, name="Office")
        taxes = [
            {"location": location.pk, "gross_from": D("0"), "amount": D("0")},
            {"location": location.pk, "gross_from": D("25000"), "amount": D("200")},
        ]
        activate(world, draft(world, professional_tax_slabs=taxes))
        args = {"actor": world.admin, "application": selected(world, location).pk}
        result = service.preview(**args, inputs=INPUTS)
        assert result["monthly"]["professional_tax"] == "200.00"
        assert result["monthly"]["medical"] == "250.00"
        assert not CTCProposal.objects.exists()
        with pytest.raises(DomainError, match="location"):
            service.preview(**args, inputs={**INPUTS, "monthly_professional_tax": D("1")})
        with pytest.raises(DomainError, match="location"):
            service.preview(actor=world.admin, application=selected(world).pk, inputs=INPUTS)


def test_proposals_are_reviewed_versioned_and_locked(world):
    with tenant_context(world.tenant.pk):
        activate(world, draft(world))
        args = {"actor": world.admin, "application": selected(world).pk}
        reviewed = service.preview(**args, inputs=INPUTS)
        with pytest.raises(DomainError, match="Calculation changed"):
            service.save_proposal(**args, inputs=INPUTS, reviewed={**reviewed, "annual": {}}, revision=0)
        save = {**args, "inputs": INPUTS, "reviewed": reviewed}
        first = service.save_proposal(**save, revision=0)
        with pytest.raises(DomainError):
            service.save_proposal(**save, revision=0)
        second = service.save_proposal(**save, revision=1)
        with pytest.raises(DomainError):
            service.finalize(**args, proposal=first.pk)
        assert service.finalize(**args, proposal=second.pk).finalized_at
        with pytest.raises(DomainError):
            service.save_proposal(**save, revision=2)
        assert CTCProposal.objects.count() == 2
        assert Applicant.objects.get(pk=args["application"]).status == "selected"


def test_activation_change_invalidates_review(world):
    with tenant_context(world.tenant.pk):
        first = activate(world, draft(world))
        args = {"actor": world.admin, "application": selected(world).pk, "inputs": INPUTS}
        reviewed = service.preview(**args)
        service.change_status(actor=world.admin, configuration_id=first.pk, activate=False)
        activate(world, draft(world))
        with pytest.raises(DomainError):
            service.save_proposal(**args, reviewed=reviewed, revision=0)
        assert not CTCProposal.objects.exists()


def test_audit_failure_rolls_back(world, monkeypatch):
    def fail(**kwargs):
        raise RuntimeError("audit failed")

    with tenant_context(world.tenant.pk):
        monkeypatch.setattr(service, "record_audit", fail)
        with pytest.raises(RuntimeError):
            draft(world)
        assert not CTCConfiguration.objects.exists()
