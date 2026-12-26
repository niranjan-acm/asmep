from datetime import timedelta

import pytest
from django.utils import timezone

from kernel.tenancy.context import tenant_context
from modules.hrms.models import Applicant, InterviewType, JobPosting
from modules.hrms.services.interview_service import schedule_interview

pytestmark = pytest.mark.django_db
BASE = "/api/v1/hrms/"


def test_assigned_feedback_is_private(world, client_for, monkeypatch):
    with tenant_context(world.tenant.pk):
        job = JobPosting.objects.create(company=world.company, status="open", title="Technical")
        app = Applicant.objects.create(job=job, status="shortlisted", full_name="Test", email="test@example.org")
        kind = InterviewType.objects.create(type_code="PRIV", type_name="Panel")
        start = timezone.now() + timedelta(days=1)
        data = dict(kind=kind, starts_at=start, duration=30, mode="offline", venue="Office")
        data.update(coordinator=world.hr, panel=[world.emp, world.mgr])
        slot = schedule_interview(actor=world.admin, application=app, data=data)
    mine = BASE + "my-interviews/"
    staff = client_for(world.emp.user)
    other = client_for(world.outsider.user)
    assert staff.get(BASE + "interviews/").status_code == 403
    assert staff.get(BASE + "job-applications/").status_code == 403
    assert staff.get(BASE + "selected-candidates/").status_code == 403
    assert other.get(mine).json()["count"] == 0
    row = staff.get(mine).json()["results"][0]
    assert len(row["panel"]) == 1 and row["panel"][0]["id"] == str(world.emp.pk)
    assert not {"email", "invitations", "phone", "notes", "expected_salary", "resume"}.intersection(row)
    feedback = mine + str(slot.pk) + "/feedback/"
    monkeypatch.setattr(timezone, "now", lambda: start)
    values = dict(technical=4, communication=3, experience=4, overall=4, problem_solving=4)
    values.update(remarks="Private feedback", recommendation="hold")
    assert other.post(feedback, values, format="json").status_code == 404
    assert staff.post(feedback, values, format="json").status_code == 200
    assert staff.post(feedback, values, format="json").status_code == 400
    assert b"Private feedback" not in client_for(world.mgr.user).get(mine).content
    assert b"Private feedback" in client_for(world.hr.user).get(BASE + "interviews/").content


def test_foreign_timeline_hidden(world, other_tenant, client_for):
    with tenant_context(other_tenant.pk):
        job = JobPosting.objects.create(title="Foreign")
        app = Applicant.objects.create(job=job, full_name="Test", email="test@example.org")
    hr = client_for(world.hr.user)
    assert hr.get(f"{BASE}job-applications/{app.pk}/timeline/").status_code == 404
