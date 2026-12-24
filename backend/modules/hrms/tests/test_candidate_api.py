import json
from io import BytesIO
from zipfile import ZipFile

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from kernel.tenancy.context import tenant_context
from modules.hrms.models import Candidate, CandidateResume, JobPosting

pytestmark = pytest.mark.django_db
BASE = "/api/v1/hrms/candidates/"


def upload(name):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr(
            "[Content_Types].xml", '<Types><Override ContentType="wordprocessingml.document.main+xml"/></Types>'
        )
        archive.writestr(
            "word/document.xml",
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body><w:p><w:r><w:t>Name: {name}</w:t></w:r></w:p></w:body></w:document>",
        )
    return SimpleUploadedFile("resume.docx", stream.getvalue())


def test_preview_save_and_versions(world, client_for):
    hr = client_for(world.hr.user)
    result = hr.post(BASE + "parse-resume/", {"resume": upload("Sample One")}, format="multipart")
    assert result.status_code == 200, result.content
    assert result.json()["fields"]["first_name"] == "Sample"
    with tenant_context(world.tenant.pk):
        assert not Candidate.objects.exists() and not CandidateResume.objects.exists()
        job = JobPosting.objects.create(title="Engineer", company=world.company, status="open")
    payload = {
        "first_name": "Corrected",
        "email": "corrected@example.org",
        "education": [],
        "experience": [],
        "skills": [],
        "languages": [],
        "reviewed": True,
        "submit": True,
        "draft_job": str(job.pk),
    }
    result = hr.post(BASE, {"payload": json.dumps(payload), "resume": upload("Sample One")}, format="multipart")
    assert result.status_code == 201, result.content
    saved = result.json()
    assert saved["first_name"] == "Corrected"
    url = BASE + saved["id"] + "/"
    payload.update(submit=False, draft_job=None, revision=1)
    response = hr.patch(url, {"payload": json.dumps(payload), "resume": upload("Sample Two")}, format="multipart")
    assert response.status_code == 200, response.content
    latest = response.json()
    assert [r["version"] for r in latest["resumes"]] == [2, 1]
    assert latest["applications"][0]["resume_version_id"] == saved["resumes"][0]["id"]
    assert "content" not in latest["resumes"][0]
    download = hr.get(url + "resumes/1/")
    assert download.status_code == 200 and "no-store" in download["Cache-Control"]
    assert b"Sample One" in b"".join(download.streaming_content)
    matches = hr.post(BASE + "duplicates/", {"email": "Corrected@example.org"}, format="json")
    assert matches.json()[0]["id"] == saved["id"]
    assert client_for(world.emp.user).get(url + "resumes/1/").status_code == 403


def test_manual_and_isolation(world, other_tenant, client_for):
    with tenant_context(other_tenant.pk):
        foreign = Candidate.objects.create(first_name="Other")
    hr = client_for(world.hr.user)
    assert hr.get(f"{BASE}{foreign.pk}/").status_code == 404
    assert hr.get(f"{BASE}{foreign.pk}/resumes/1/").status_code == 404
    assert hr.get(BASE + "choices/").status_code == 200
    data = dict(first_name="Manual", reviewed=True, submit=False, education=[], experience=[], skills=[], languages=[])
    response = hr.post(BASE, data, format="json")
    assert response.status_code == 201, response.content
    assert not response.json()["submitted"] and not response.json()["resumes"]
    assert hr.get(BASE, {"search": "Manual", "status": "draft"}).json()["count"] == 1
    employee = client_for(world.emp.user)
    assert employee.get(BASE).status_code == 403
    assert employee.post(BASE + "parse-resume/", {"resume": upload("Private")}, format="multipart").status_code == 403
    assert employee.post(BASE + "duplicates/", {}, format="json").status_code == 403


def test_review_and_stale_changes(world, client_for):
    hr = client_for(world.hr.user)
    payload = dict(first_name="Manual", submit=False, education=[], experience=[], skills=[], languages=[])
    result = hr.post(BASE, {"payload": json.dumps({**payload, "reviewed": False})}, format="multipart")
    assert result.status_code == 400
    payload.update(reviewed=True, phone="1234567890")
    created = hr.post(BASE, {"payload": json.dumps(payload)}, format="multipart")
    assert created.status_code == 201, created.content
    url = BASE + created.json()["id"] + "/"
    assert hr.post(BASE, payload, format="json").status_code == 400
    payload.update(revision=1, city="City")
    assert hr.patch(url, payload, format="json").status_code == 200
    payload.update(city="Changed")
    assert hr.patch(url, payload, format="json").status_code == 400
    assert hr.get(url).json()["city"] == "City"
