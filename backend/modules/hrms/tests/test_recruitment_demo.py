from collections import Counter
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import (
    Applicant,
    Candidate,
    Company,
    Employee,
    InterviewFeedback,
    InterviewInvitation,
    InterviewSchedule,
    InterviewType,
    JobPosting,
)
from modules.hrms.services import candidate_service

pytestmark = pytest.mark.django_db


@pytest.fixture
def demo(world, settings):
    settings.DEBUG = True
    with tenant_context(world.tenant.pk):
        InterviewType.objects.create(type_code="TECH", type_name="Technical")
        yield world


def _run(world, **options) -> str:
    return call_command("seed_recruitment_demo", tenant=world.tenant.pk, stdout=StringIO(), **options)


def test_demo_preview_and_repeat(demo):
    employees = Employee.objects.count()
    original = JobPosting.objects.create(company=demo.company, title="Existing vacancy")
    assert "No writes" in _run(demo, dry_run=True)
    assert JobPosting.objects.count() == 1
    assert not Candidate.objects.exists()
    assert not InterviewSchedule.objects.exists()

    assert "Created" in _run(demo, panel_employee="H1")
    assert JobPosting.objects.filter(status="open").count() == 10
    assert Candidate.objects.count() == 50
    assert Candidate.objects.filter(submitted=False).count() == 5
    assert Counter(Applicant.objects.values_list("status", flat=True)) == {
        "applied": 8,
        "screening": 7,
        "shortlisted": 6,
        "interview": 10,
        "selected": 5,
        "hold": 3,
        "rejected": 4,
        "withdrawn": 2,
    }
    now = timezone.now()
    interviews = InterviewSchedule.objects.filter(panel__employee=demo.hr)
    assert interviews.filter(status="completed", ends_at__lt=now).count() == 8
    assert interviews.filter(status="scheduled", starts_at__gt=now).count() == 7
    assert InterviewFeedback.objects.filter(remarks__startswith="[DEMO]").count() == 8
    assert not InterviewInvitation.objects.exclude(status="void").exists()
    slots = list(interviews.order_by("starts_at"))
    assert all(a.ends_at <= b.starts_at for a, b in zip(slots[:-1], slots[1:], strict=True))

    candidate = Candidate.objects.first()
    candidate.first_name = "Edited"
    candidate.save()
    assert "already exists" in _run(demo)
    candidate.refresh_from_db()
    original.refresh_from_db()
    assert candidate.first_name == "Edited"
    assert original.title == "Existing vacancy"
    assert Employee.objects.count() == employees
    assert JobPosting.objects.count() == 11
    assert Candidate.objects.count() == 50
    assert InterviewSchedule.objects.count() == 15


def test_demo_guards(demo, settings, other_tenant):
    settings.DEBUG = False
    with pytest.raises(CommandError, match="DEBUG"):
        _run(demo)
    settings.DEBUG = True
    with tenant_context(other_tenant.pk):
        foreign = Company.objects.create(name="Other company")
    with pytest.raises(CommandError, match="company"):
        _run(demo, company=foreign.pk)
    with pytest.raises(CommandError, match="panel"):
        _run(demo, panel_employee="UNKNOWN")
    Company.objects.create(name="Second company")
    with pytest.raises(CommandError, match="company"):
        _run(demo)
    assert "No writes" in _run(demo, company=demo.company.pk, dry_run=True)
    assert not JobPosting.objects.exists()


def test_demo_requires_interview_type(world, settings):
    settings.DEBUG = True
    with tenant_context(world.tenant.pk), pytest.raises(CommandError, match="interview type"):
        _run(world, dry_run=True)


def test_demo_conflict_preserves_profile(demo):
    email = f"rec-demo-{demo.company.pk.hex}-01@example.invalid"
    existing = Candidate.objects.create(first_name="Original", email=email)
    with pytest.raises(CommandError, match="conflicting"):
        _run(demo)
    existing.refresh_from_db()
    assert existing.first_name == "Original"
    assert not JobPosting.objects.exists()


def test_demo_failure_rolls_back(demo, monkeypatch):
    save = candidate_service.save

    def fail_after_first(**kwargs):
        if InterviewFeedback.objects.exists():
            raise DomainError("Simulated failure")
        return save(**kwargs)

    monkeypatch.setattr(candidate_service, "save", fail_after_first)
    with pytest.raises(CommandError, match="Simulated failure"):
        _run(demo)
    for model in (JobPosting, Candidate, Applicant, InterviewSchedule, InterviewFeedback):
        assert not model.objects.exists()
