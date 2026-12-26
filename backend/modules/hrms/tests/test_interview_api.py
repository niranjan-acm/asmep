from datetime import timedelta

import pytest
from django.utils import timezone

from kernel.tenancy.context import tenant_context
from modules.hrms.models import Applicant, InterviewType, JobPosting

pytestmark = pytest.mark.django_db
BASE = "/api/v1/hrms/"


def test_tracking_and_invitation_retries(world, client_for):
    hr = client_for(world.hr.user)
    with tenant_context(world.tenant.pk):
        job = JobPosting.objects.create(title="Architect", company=world.company, status="open")
        app = Applicant.objects.create(job=job, full_name="Case", email="case@example.org")
        kind = InterviewType.objects.create(type_code="INT5", type_name="Technical")
    path = f"{BASE}job-applications/{app.pk}/"
    assert hr.get(BASE + "job-applications/", {"search": "Architect"}).json()["count"] == 1
    for stage in ("screening", "shortlisted"):
        assert hr.post(path + "move/", {"status": stage}, format="json").status_code == 200
    url = BASE + "interviews/"
    assert hr.get(url + "choices/").status_code == 200
    data = {
        "application": str(app.pk),
        "kind": str(kind.pk),
        "panel": [str(world.emp.pk)],
        "coordinator": str(world.hr.pk),
        "starts_at": (timezone.now() + timedelta(days=1)).isoformat(),
        "duration": 30,
        "mode": "online",
        "venue": "https://example.org/meeting",
    }
    result = hr.post(url, data, format="json")
    assert result.status_code == 201, result.content
    slot = result.json()
    assert "Case" in slot["invitations"][0]["message"]
    detail = url + slot["id"] + "/"
    for status, code in (("failed", 204), ("retry", 204), ("retry", 400)):
        assert hr.post(detail + "delivery/", {"status": status, "attempt": 1}, format="json").status_code == code
    assert len(hr.get(url).json()["results"][0]["invitations"]) == 2
    data["reason"] = "Move to tomorrow"
    data["starts_at"] = (timezone.now() + timedelta(days=2)).isoformat()
    revised = hr.post(detail + "reschedule/", data, format="json")
    assert revised.status_code == 200 and revised.json()["revision"] == 2
    cancel = url + revised.json()["id"] + "/cancel/"
    assert hr.post(cancel, {"reason": "Waived"}, format="json").status_code == 204
    assert hr.post(path + "move/", {"status": "selected"}, format="json").status_code == 400
    assert hr.post(path + "move/", {"status": "selected", "reason": "Waived"}, format="json").status_code == 200
    assert hr.get(BASE + "selected-candidates/").json()["count"] == 1
    assert hr.get(path + "timeline/").json()[-1]["reason"] == "Waived"
