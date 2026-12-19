from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient

from kernel.accounts.models import User
from kernel.audit.models import AuditLog
from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.tenancy.context import tenant_context
from modules.hrms.access import allowed, can_decide_for
from modules.hrms.models import Company, Department, ScopedRole
from modules.hrms.services.access_service import assign_scope, save_role

from .conftest import PW

pytestmark = pytest.mark.django_db
B = "/api/v1/hrms"


@pytest.fixture
def reviewer(world):
    with tenant_context(world.tenant.pk):
        return save_role(actor=world.admin, name="Reviewer", permissions=["employee.view", "leave.approve"])


def test_scope_constraints_and_tenant_isolation(world, reviewer, other_tenant):
    with tenant_context(other_tenant.pk):
        foreign = Company.objects.create(name="External")
    with tenant_context(world.tenant.pk):
        args = dict(employee=world.emp, role=reviewer.pk, scope="company", company=world.company.pk)
        for override in [
            {"company": foreign.pk},
            {"scope": "branch"},
            {"scope": "project"},
            {"scope": "team"},
            {"scope": "department"},
            {"expires_at": timezone.now()},
        ]:
            with pytest.raises(DomainError):
                assign_scope(actor=world.admin, **(args | override))
        with pytest.raises(PermissionDeniedError):
            assign_scope(actor=world.hr.user, **args)
        grant = assign_scope(actor=world.admin, **args)
        with pytest.raises(DomainError):
            assign_scope(actor=world.admin, **args)
        with pytest.raises(DomainError):
            save_role(actor=world.admin, id=reviewer.id, name=reviewer.name, permissions=["payroll.generate"])
        assert can_decide_for(world.emp.user, world.emp2, right="leave.approve")
        assert not allowed(world.emp.user, "employee.view")
        assert not can_decide_for(world.emp.user, world.emp, right="leave.approve")
        assert not can_decide_for(world.emp.user, world.emp2, right="attendance.approve")
        ScopedRole.objects.filter(pk=grant.pk).update(
            valid_from=timezone.now() - timedelta(hours=2), expires_at=timezone.now() - timedelta(hours=1)
        )
        assert not can_decide_for(world.emp.user, world.emp2, right="leave.approve")
    with tenant_context(other_tenant.pk):
        assert not ScopedRole.objects.exists()


def test_department_limits_list_detail_and_write(world, client_for, reviewer, other_tenant):
    with tenant_context(world.tenant.id):
        dept = Department.objects.create(company=world.company, name="Other", code="B")
        world.outsider.department = dept
        world.outsider.save()
    admin = client_for(world.admin)
    emp = client_for(world.emp.user)
    url = f"{B}/employees/{world.emp.pk}/"
    payload = dict(role=str(reviewer.pk), scope="department", company=str(world.company.pk), department=str(dept.pk))
    assert emp.post(url + "scopes/", payload).status_code == 403
    outsider = client_for(User.objects.create_user(username="foreign", role="admin", tenant=other_tenant))
    assert outsider.get(url + "scopes/").status_code == 404
    assert outsider.post(url + "scopes/", payload).status_code == 404
    result = admin.post(url + "scopes/", payload, format="json")
    assert result.status_code == 201, result.content
    assert admin.get(url + "scopes/").json()[0]["department_name"] == "Other"
    assert emp.get(f"{B}/employees/").json()["count"] == 2
    assert emp.get(f"{B}/employees/{world.emp2.pk}/").status_code == 404
    detail = f"{B}/employees/{world.outsider.pk}/"
    assert "personal_email" not in emp.get(detail).json()
    assert emp.patch(detail, {"first_name": "Changed"}).status_code == 403
    assert emp.patch(B + "/me/", {"phone": "123"}).status_code == 200
    assert "employee.view" in emp.get(B + "/me/").json()["permissions"]["rights"]
    assert admin.post(url + "revoke-scope/", {"grant_id": result.json()["id"]}).status_code == 204
    assert emp.get(detail).status_code == 404
    assert emp.get(B + "/me/").json()["permissions"]["rights"] == []
    assert emp.get(B + "/access-dashboard/").status_code == 403
    events = admin.get(B + "/access-dashboard/").json()["events"]
    assert {"grant_scope", "revoke_scope"} <= {e["action"] for e in events}
    assert outsider.get(B + "/access-dashboard/").json()["events"] == []


def test_team_self_and_scheduled(world, reviewer, client_for):
    with tenant_context(world.tenant.pk):
        world.emp2.reports_to = world.emp
        world.emp2.save()
        for scope in ["team", "self", "company"]:
            assign_scope(
                actor=world.admin,
                employee=world.emp,
                role=reviewer.pk,
                scope=scope,
                **(
                    {"valid_from": timezone.now() + timedelta(days=1), "company": world.company.pk}
                    if scope == "company"
                    else {}
                ),
            )
        assert can_decide_for(world.emp.user, world.emp2, right="leave.approve")
        assert not can_decide_for(world.emp.user, world.outsider, right="leave.approve")
    assert client_for(world.emp.user).get(B + "/employees/").json()["count"] == 2


def test_reset_code_single_use_and_audit(world, client_for):
    url = f"{B}/employees/{world.emp.pk}/reset-login/"
    assert client_for(world.hr.user).post(url).status_code == 403
    client = APIClient()
    login = {"username": world.emp.user.username, "password": PW}
    auth = "/api/v1/auth/token/"
    old = client.post(auth, login).json()["access"]
    admin = client_for(world.admin)
    previous = admin.post(url).json()["token"]
    token = admin.post(url).json()["token"]
    assert client.get(B + "/me/", HTTP_AUTHORIZATION="Bearer " + old).status_code == 401
    assert client.post(auth, login).status_code == 401
    reset = B + "/reset-password/"
    data = dict(username=login["username"], token=token, new_password="Better-secret!2027")
    assert client.post(reset, data | {"token": previous}).status_code == 400
    assert client.post(reset, data | {"new_password": "123"}).status_code == 400
    assert client.post(reset, data).status_code == 204
    assert client.post(reset, data).status_code == 400
    assert client.post(auth, login | {"password": data["new_password"]}).status_code == 200
    events = admin.get(B + "/access-dashboard/").json()["events"]
    assert {"issue_reset", "complete_reset"} <= {e["action"] for e in events}
    assert token not in str(events)
    assert token not in str(list(AuditLog.objects.values("changes")))


def test_file_authorization_on_every_download(world, client_for, other_tenant):
    emp = client_for(world.emp.user)
    result = emp.post(
        B + "/documents/", {"title": "Test", "file": SimpleUploadedFile("document.pdf", b"example")}, format="multipart"
    )
    url = result.json()["file"]
    assert url.endswith("/download/")
    assert APIClient().get(url).status_code == 401
    assert client_for(world.mgr.user).get(url).status_code == 404
    stranger = User.objects.create_user(username="admin2", tenant=other_tenant, role="admin")
    assert client_for(stranger).get(url).status_code == 404
    for actor in [world.hr.user, world.emp.user]:
        response = client_for(actor).get(url)
        assert response.status_code == 200
        assert b"".join(response.streaming_content) == b"example"
        assert "no-store" in response["Cache-Control"]
    assert AuditLog.objects.filter(action="download_document", tenant_id=world.tenant.pk).count() == 2


def test_scoped_leave_approval_rechecks_grant(world, client_for, reviewer):
    from .test_leave import apply, future_monday

    reviewer_client = client_for(world.emp.user)
    admin = client_for(world.admin)
    url = f"{B}/employees/{world.emp.pk}/"
    decision = f"{B}/leave-requests/"
    first = apply(client_for(world.emp2.user), world, future_monday()).json()["id"]
    second = apply(client_for(world.outsider.user), world, future_monday()).json()["id"]
    assignment = admin.post(
        url + "scopes/", dict(role=str(reviewer.pk), scope="company", company=str(world.company.pk)), format="json"
    )
    assert assignment.status_code == 201, assignment.content
    assert reviewer_client.post(f"{decision}{first}/approve/").status_code == 200
    assert admin.post(url + "revoke-scope/", {"grant_id": assignment.json()["id"]}).status_code == 204
    assert reviewer_client.post(f"{decision}{second}/approve/").status_code == 404


def test_private_bank_and_photo(world, client_for):
    owner = client_for(world.emp.user)
    response = owner.post(
        B + "/me/photo/",
        {"photo": SimpleUploadedFile("profile.png", b"image", content_type="image/png")},
        format="multipart",
    )
    assert response.status_code == 200
    assert b"".join(owner.get(response.json()["profile_photo"]).streaming_content) == b"image"
    assert client_for(world.emp2.user).get(response.json()["profile_photo"]).status_code == 404
    bank = owner.post(
        B + "/bank-details/",
        dict(account_holder_name="Test", bank_name="Example", account_number="1234567890", ifsc_code="ABC"),
    ).json()
    endpoint = f"{B}/bank-details/{bank['id']}/"
    assert client_for(world.mgr.user).get(endpoint).status_code == 404
    assert client_for(world.hr.user).get(endpoint).status_code == 200
    event = AuditLog.objects.get(action="read_bank", entity_id=bank["id"])
    assert event.actor_id == world.hr.user_id and not event.changes
