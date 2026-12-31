from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import (
    Applicant,
    CTCConfiguration,
    CTCProposal,
    JobPosting,
    OfferLetter,
    OfferLetterDocument,
    OfferVerification,
)
from modules.hrms.selectors.offer import require_verified
from modules.hrms.services import offer_document, offer_service
from modules.hrms.services.ctc_calculator import Mode, calculate
from modules.hrms.services.ctc_service import _breakdown

pytestmark = pytest.mark.django_db


def final_salary(world, app):
    actor = world.admin
    config, _ = CTCConfiguration.objects.get_or_create(
        company=world.company,
        version=1,
        defaults=dict(name="Test", effective_from=timezone.localdate(), created_by=actor, updated_by=actor),
    )
    estimate = calculate(
        mode=Mode.MONTHLY_GROSS,
        amount=Decimal("20000"),
        monthly_reimbursement=Decimal("1000"),
        annual_variable_pay=Decimal("24000"),
    )
    return CTCProposal.objects.create(
        application=app,
        configuration=config,
        created_by=actor,
        updated_by=actor,
        revision=1,
        finalized_at=timezone.now(),
        snapshot={
            "monthly": _breakdown(estimate.monthly),
            "annual": _breakdown(estimate.annual),
            "inputs": {"mode": "monthly_gross", "amount": "20000"},
        },
    )


def accepted_fixture(world, app):
    actors = dict(created_by=world.admin, updated_by=world.admin)
    day = timezone.localdate()
    item = OfferLetter.objects.create(
        application=app,
        proposal=final_salary(world, app),
        company=world.company,
        reference=str(app.pk),
        revision=1,
        status="accepted",
        snapshot={},
        offer_date=day,
        deadline=day,
        joining=day,
        **actors,
    )
    OfferLetterDocument.objects.create(offer=item, kind="signed", content=b"%PDF-1.4\n%%EOF", **actors)
    OfferVerification.objects.create(offer=item, background=True, references=True, **actors)
    app.status = "offered"
    app.save(update_fields=["status"])
    return app


def candidate(world):
    job = JobPosting.objects.create(company=world.company, title="Engineer", status="open")
    app = Applicant.objects.create(job=job, status="selected", full_name="Test & Person", email="test@example.invalid")
    salary = final_salary(world, app)
    today = timezone.localdate()
    return dict(
        application=app.pk,
        proposal=salary.pk,
        previous=None,
        offer_date=today,
        deadline=today + timedelta(days=7),
        joining=today + timedelta(days=10),
        configure=True,
        prefix="TEST",
        signatory="HR",
        letterhead="Sample",
        bonus=Decimal("0"),
        validity=7,
        address="City",
        department="Design",
        designation="Engineer",
        manager="Lead",
        location="Office",
        introduction="",
    )


def test_offer_lifecycle(world, monkeypatch):
    monkeypatch.setattr(offer_document, "pdf", lambda _: b"%PDF-1.4\n%%EOF")
    with tenant_context(world.tenant.pk):
        actor = world.admin
        data = candidate(world)
        item = offer_service.draft(actor=actor, **data)
        assert item.reference.endswith("/0001")

        def decide(operation, version, **kwargs):
            return offer_service.decide(actor=actor, pk=item.pk, version=version, operation=operation, **kwargs)

        decide("issue", 1)
        with pytest.raises(DomainError):
            decide("issue", 1)
        with pytest.raises(DomainError):
            decide("accept", 2)
        accepted = decide("accept", 2, signed=SimpleUploadedFile("signed.pdf", b"%PDF-1.4\n%%EOF"))
        with pytest.raises(DomainError):
            require_verified(accepted.application, accepted.joining)
        with pytest.raises(DomainError):
            decide("verify", 3, background=True, references=True)
        assert not OfferVerification.objects.filter(offer=accepted).exists()
        decide("salary", 3, reason="New terms")
        item.proposal.refresh_from_db()
        assert item.proposal.superseded_at and item.proposal.finalized_at
        assert CTCProposal.objects.filter(application=item.application, revision=2, finalized_at=None).exists()
        assert offer_service.document(item, "signed").startswith(b"%PDF")


def test_draft_failure_rolls_back(world, monkeypatch):
    def fail(_):
        raise DomainError("Conversion unavailable")

    monkeypatch.setattr(offer_document, "pdf", fail)
    with tenant_context(world.tenant.pk):
        data = candidate(world)
        with pytest.raises(DomainError, match="Conversion unavailable"):
            offer_service.draft(actor=world.admin, **data)
        assert not OfferLetter.objects.filter(application_id=data["application"]).exists()


def test_revision_keeps_original_and_requires_reason(world, monkeypatch):
    monkeypatch.setattr(offer_document, "pdf", lambda _: b"%PDF-1.4\\n%%EOF")
    with tenant_context(world.tenant.pk):
        actor = world.admin
        data = candidate(world)
        item = offer_service.draft(actor=actor, **data)
        params = dict(actor=actor, pk=item.pk, version=1, operation="revise")
        with pytest.raises(DomainError):
            offer_service.decide(**params)
        offer_service.decide(**params, reason="Change office")
        data.update(previous=item.pk, location="New office")
        new = offer_service.draft(actor=actor, **data)
        assert new.reference == item.reference + "/R01"
        assert new.proposal_id == item.proposal_id
        item.refresh_from_db()
        assert item.status == "superseded" and item.snapshot["location"] == "Office"
        assert offer_service.document(item, "docx") != offer_service.document(new, "docx")


def test_expired_offer_blocks_acceptance(world, monkeypatch):
    monkeypatch.setattr(offer_document, "pdf", lambda _: b"%PDF-1.4")
    with tenant_context(world.tenant.pk):
        data = candidate(world)
        item = offer_service.draft(actor=world.admin, **data)
        params = dict(actor=world.admin, pk=item.pk)
        offer_service.decide(**params, version=1, operation="issue")
        monkeypatch.setattr(timezone, "localdate", lambda: item.deadline + timedelta(days=1))
        with pytest.raises(DomainError, match="deadline"):
            offer_service.decide(**params, version=2, operation="accept")
        assert offer_service.decide(**params, version=2, operation="expire").status == "expired"
