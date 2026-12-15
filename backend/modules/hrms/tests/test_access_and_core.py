import pytest

from kernel.accounts.models import User

pytestmark = pytest.mark.django_db
B = "/api/v1/hrms"


def codes(res):
    return sorted(e["employee_code"] for e in res.json()["results"])


def test_employee_visibility_by_role(world, client_for):
    as_ = lambda e: client_for(e.user)  # noqa: E731
    assert codes(as_(world.hr).get(f"{B}/employees/")) == ["E1", "E2", "E3", "H1", "M1", "M2"]
    assert codes(client_for(world.admin).get(f"{B}/employees/")) == [
        "E1",
        "E2",
        "E3",
        "H1",
        "M1",
        "M2",
    ]
    assert codes(as_(world.mgr).get(f"{B}/employees/")) == ["E1", "E2", "M1"]  # self + team
    assert codes(as_(world.emp).get(f"{B}/employees/")) == ["E1"]  # only self


def test_manager_cannot_see_private_fields_of_team(world, client_for):
    res = client_for(world.mgr.user).get(f"{B}/employees/{world.emp.id}/")
    assert res.status_code == 200 and "date_of_birth" not in res.json()
    res = client_for(world.emp.user).get(f"{B}/employees/{world.emp.id}/")
    assert "date_of_birth" in res.json()


def test_only_hr_writes_masters_everyone_reads(world, client_for):
    payload = {"company": str(world.company.id), "name": "Design", "code": "DSN"}
    assert client_for(world.emp.user).post(f"{B}/departments/", payload).status_code == 403
    assert client_for(world.mgr.user).post(f"{B}/departments/", payload).status_code == 403
    assert client_for(world.hr.user).post(f"{B}/departments/", payload).status_code == 201
    assert client_for(world.emp.user).get(f"{B}/departments/").status_code == 200


def test_duplicate_master_is_400_not_500(world, client_for):
    payload = {"company": str(world.company.id), "name": "Eng2", "code": "ENG"}
    res = client_for(world.hr.user).post(f"{B}/departments/", payload)
    assert res.status_code == 400


def test_employee_cannot_create_employee_or_change_roles(world, client_for):
    assert client_for(world.emp.user).post(f"{B}/employees/", {}).status_code == 403
    res = client_for(world.emp.user).post(f"{B}/employees/{world.emp2.id}/set-role/", {"role": "hr"})
    assert res.status_code == 403


def test_hr_cannot_grant_admin_but_admin_can(world, client_for):
    res = client_for(world.hr.user).post(f"{B}/employees/{world.emp.id}/set-role/", {"role": "admin"})
    assert res.status_code == 403
    res = client_for(world.admin).post(f"{B}/employees/{world.emp.id}/set-role/", {"role": "manager"})
    assert res.status_code == 200 and User.objects.get(username="emp1").role == "manager"


def test_tenant_isolation_over_api(world, other_tenant, client_for):
    stranger = User.objects.create_user(username="x", password="pw", tenant=other_tenant, role="admin")
    res = client_for(stranger).get(f"{B}/employees/")
    assert res.json()["count"] == 0
    assert client_for(stranger).get(f"{B}/employees/{world.emp.id}/").status_code == 404


def test_me_endpoint(world, client_for):
    me = client_for(world.mgr.user).get(f"{B}/me/").json()
    assert me["user"]["role"] == "manager" and me["permissions"]["approve_team_requests"] is True


def test_offboard_blocks_when_reports_exist_and_deactivates_login(world, client_for):
    hr = client_for(world.hr.user)
    assert (
        hr.post(
            f"{B}/employees/{world.mgr.id}/offboard/",
            {"date_of_leaving": "2026-01-31", "status": "resigned"},
        ).status_code
        == 400
    )
    res = hr.post(
        f"{B}/employees/{world.emp.id}/offboard/",
        {"date_of_leaving": "2026-01-31", "status": "resigned"},
    )
    assert res.status_code == 200
    assert User.objects.get(username="emp1").is_active is False


def test_circular_reporting_line_rejected(world, client_for):
    res = client_for(world.hr.user).patch(f"{B}/employees/{world.mgr.id}/", {"reports_to": str(world.emp.id)})
    assert res.status_code == 400


def test_bank_details_privacy(world, client_for):
    body = {
        "account_holder_name": "E1",
        "bank_name": "SBI",
        "account_number": "1234567890",
        "ifsc_code": "SBIN0001",
    }
    emp = client_for(world.emp.user)
    assert emp.post(f"{B}/bank-details/", body).status_code == 201
    assert emp.post(f"{B}/bank-details/", {**body, "bank_name": "HDFC"}).status_code == 201  # upsert
    assert emp.get(f"{B}/bank-details/").json()["results"][0]["account_number"] == "******7890"
    assert client_for(world.hr.user).get(f"{B}/bank-details/").json()["results"][0]["account_number"] == "1234567890"
    assert client_for(world.mgr.user).get(f"{B}/bank-details/").json()["count"] == 0
    other = {**body, "employee": str(world.emp2.id)}
    assert emp.post(f"{B}/bank-details/", other).status_code == 403


def test_documents_scoped_and_hr_verifies(world, client_for):
    from django.core.files.uploadedfile import SimpleUploadedFile

    f = SimpleUploadedFile("id.pdf", b"%PDF-1.4 test", content_type="application/pdf")
    res = client_for(world.emp.user).post(
        f"{B}/documents/",
        {"title": "Aadhaar", "doc_type": "id_proof", "file": f},
        format="multipart",
    )
    assert res.status_code == 201, res.content
    doc_id = res.json()["id"]
    assert client_for(world.mgr.user).get(f"{B}/documents/").json()["count"] == 0
    assert client_for(world.emp.user).post(f"{B}/documents/{doc_id}/verify/").status_code == 403
    assert client_for(world.hr.user).post(f"{B}/documents/{doc_id}/verify/").json()["is_verified"] is True


def test_profile_photo_upload_and_remove(world, client_for):
    from django.core.files.uploadedfile import SimpleUploadedFile

    emp = client_for(world.emp.user)
    photo = SimpleUploadedFile("profile.png", b"png-content", content_type="image/png")
    uploaded = emp.post(f"{B}/me/photo/", {"photo": photo}, format="multipart")
    assert uploaded.status_code == 200
    assert "profile.png" in uploaded.json()["profile_photo"]

    me = emp.get(f"{B}/me/").json()
    assert me["employee"]["profile_photo"]

    removed = emp.delete(f"{B}/me/photo/")
    assert removed.status_code == 200
    assert removed.json()["profile_photo"] is None
