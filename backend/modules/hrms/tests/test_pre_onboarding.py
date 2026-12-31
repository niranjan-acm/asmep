from datetime import timedelta

import pytest
from django.utils import timezone

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import (
    Candidate,
    CandidateExperience,
    Employee,
    EmployeeExperience,
    OfferLetter,
    OfferLetterDocument,
    OfferVerification,
    OnboardingCase,
)
from modules.hrms.services import onboarding, recruitment_service
from modules.hrms.services import pre_onboarding as flow
from modules.hrms.tests.test_vacancy_management import draft, offered

pytestmark = pytest.mark.django_db


def ready(world):
    job = recruitment_service.open_job(actor=world.admin, job=draft(world))
    app = offered(world, job, "new")
    offer = OfferLetter.objects.get(application=app)
    return app, offer


def test_checks_are_deferred_and_signed_evidence_required(world):
    with tenant_context(world.tenant.pk):
        app, item = ready(world)
        OfferVerification.objects.filter(offer=item).update(is_deleted=True)
        doc = OfferLetterDocument.objects.get(offer=item, kind="signed")
        doc.is_deleted = True
        doc.save(update_fields=["is_deleted"])
        args = dict(actor=world.admin, application=app.pk, joining=item.joining)
        with pytest.raises(DomainError):
            flow.start(**args)
        doc.is_deleted = False
        doc.save(update_fields=["is_deleted"])
        case = flow.start(**args)
        assert case.status == "initiated"
        assert not OfferVerification.objects.filter(offer=item, is_deleted=False).exists()


def test_draft_and_prevention(world):
    with tenant_context(world.tenant.pk):
        app, item = ready(world)
        candidate = Candidate.objects.create(first_name="Test", last_name="Candidate", email=app.email, submitted=True)
        CandidateExperience.objects.create(
            candidate=candidate,
            employer="Previous",
            position="Engineer",
            started_on=timezone.localdate() - timedelta(days=300),
        )
        app.candidate = candidate
        app.save(update_fields=["candidate"])
        args = dict(actor=world.admin, application=app.pk, joining=item.joining, offer=item.pk)
        case = flow.start(**args)
        emp = case.employee
        assert emp.status == "pre_onboarding" and emp.profile_status == "draft"
        assert not emp.user_id and emp.personal_email == app.email and not emp.work_email
        assert EmployeeExperience.objects.get(employee=emp).organization_name == "Previous"
        assert case.proposal_id == item.proposal_id and case.offer_id == item.pk
        assert not onboarding.transitions(world.admin, emp)
        with pytest.raises(DomainError):
            onboarding.transition(actor=world.admin, employee_id=emp.pk, command="submit")
        with pytest.raises(DomainError):
            flow.start(**args)
        assert OnboardingCase.objects.count() == 1
        assert recruitment_service._reserved(app.job) == 1


@pytest.mark.parametrize("status", ["cancelled", "no_show"])
def test_release_preserves_history(world, status):
    with tenant_context(world.tenant.pk):
        app, item = ready(world)
        case = flow.start(actor=world.admin, application=app.pk, joining=item.joining)
        args = dict(actor=world.admin, pk=case.pk, status=status)
        with pytest.raises(DomainError):
            flow.end(**args, reason="  ")
        flow.end(**args, reason="Recorded by HR")
        with pytest.raises(DomainError):
            flow.end(**args, reason="Duplicate")
        case.refresh_from_db()
        assert case.employee.status == "not_joined" and case.events.count() == 2
        assert not recruitment_service._reserved(app.job)
        assert OfferLetterDocument.objects.filter(offer=item, kind="signed").exists()
        other = offered(world, app.job, "newer")
        with pytest.raises(DomainError):
            flow.start(
                actor=world.admin, application=other.pk, joining=item.joining, employee_code=case.employee.employee_code
            )


def test_future_no_show_and_wrong_offer(world):
    with tenant_context(world.tenant.pk):
        app, item = ready(world)
        item.joining += timedelta(days=3)
        item.save(update_fields=["joining"])
        args = dict(actor=world.admin, application=app.pk, joining=item.joining)
        with pytest.raises(DomainError):
            flow.start(**args, offer=app.pk)
        case = flow.start(**args)
        with pytest.raises(DomainError):
            flow.end(actor=world.admin, pk=case.pk, status="no_show", reason="Early")
        assert recruitment_service._reserved(app.job) == 1


def test_failure_rolls_back(world, monkeypatch):
    with tenant_context(world.tenant.pk):
        app, item = ready(world)

        def fail(*args, **kwargs):
            raise DomainError("Audit unavailable")

        monkeypatch.setattr(flow, "record_audit", fail)
        with pytest.raises(DomainError):
            flow.start(actor=world.admin, application=app.pk, joining=item.joining, employee_code="ROLLBACK")
        assert not Employee.objects.filter(employee_code="ROLLBACK").exists()
        assert not OnboardingCase.objects.exists()
        assert not recruitment_service._reserved(app.job)
