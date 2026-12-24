import pytest

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import Applicant, Candidate, JobPosting, Skill
from modules.hrms.services import candidate_service

pytestmark = pytest.mark.django_db


def profile(**changes):
    return {
        "first_name": "Test",
        "email": "test@example.org",
        "phone": "+91 99999 88888",
        "education": [],
        "experience": [],
        "skills": [],
        "languages": [],
        "reviewed": True,
        **changes,
    }


def test_draft_review_duplicates_and_revision(world):
    with tenant_context(world.tenant.pk):
        with pytest.raises(DomainError):
            candidate_service.save(actor=world.admin, data=profile(reviewed=False))
        first = candidate_service.save(actor=world.admin, data=profile())
        assert not first.submitted and not Applicant.objects.exists()
        assert first.phone == "919999988888"
        with pytest.raises(DomainError):
            candidate_service.save(actor=world.admin, data=profile(email="other@example.org"))
        other = candidate_service.save(actor=world.admin, data=profile(duplicates_reviewed=True))
        assert other.pk != first.pk
        with pytest.raises(DomainError):
            candidate_service.save(actor=world.admin, data=profile(revision=0), candidate=first)


def test_application_identity_and_rollback(world):
    with tenant_context(world.tenant.pk):
        jobs = [JobPosting.objects.create(company=world.company, status="open", title=t) for t in ("A", "B")]
        first = candidate_service.save(actor=world.admin, data=profile(submit=True, draft_job=jobs[0]))
        with pytest.raises(DomainError):
            candidate_service.save(
                actor=world.admin,
                candidate=first,
                data=profile(submit=True, draft_job=jobs[0], revision=1, email="new@example.org"),
            )
        first.refresh_from_db()
        assert first.revision == 1 and first.email == "test@example.org"
        candidate_service.save(
            actor=world.admin, candidate=first, data=profile(submit=True, draft_job=jobs[1], revision=1)
        )
        assert Candidate.objects.count() == 1 and first.applications.count() == 2


def test_only_active_tenant_skills(world, other_tenant):
    with tenant_context(other_tenant.pk):
        foreign = Skill.objects.create(skill_code="X", skill_name="Foreign", skill_category="Test")
    with tenant_context(world.tenant.pk):
        with pytest.raises(DomainError):
            candidate_service.save(actor=world.admin, data=profile(skills=[foreign]))
        with pytest.raises(DomainError):
            candidate_service.save(actor=world.emp.user, data=profile())
        assert not Candidate.objects.exists()
