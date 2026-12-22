from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.tenancy.context import tenant_context
from modules.hrms.access import can_decide_for, effective_rights
from modules.hrms.models import AccessRole, EmployeeAccess
from modules.hrms.services.access_service import save_role, set_access
from modules.hrms.services.employee_service import set_role

from .conftest import PW

pytestmark = pytest.mark.django_db
B = "/api/v1/hrms"


def test_grant_expiry_and_isolation(world, other_tenant):
    with tenant_context(world.tenant.pk):
        with pytest.raises(PermissionDeniedError):
            save_role(actor=world.hr.user, name="Test", permissions=[])
        with pytest.raises(DomainError):
            save_role(actor=world.admin, name="Test", permissions=["role.manage"])
        r = save_role(actor=world.admin, name="Reviewer", permissions=["leave.approve"])
        grant = set_access(actor=world.admin, employee=world.emp, roles=[r.pk], permissions=["employee.view"])
        assert can_decide_for(world.emp.user, world.emp2, right="leave.approve")
        assert not can_decide_for(world.emp.user, world.emp, right="leave.approve")
        assert not can_decide_for(world.emp.user, world.emp2, right="attendance.approve")
        EmployeeAccess.objects.filter(pk=grant.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
        assert not effective_rights(world.emp.user)
    with tenant_context(other_tenant.pk):
        assert not AccessRole.objects.exists()
        assert not EmployeeAccess.objects.exists()
        foreign = AccessRole.objects.create(name="External")
    with tenant_context(world.tenant.pk), pytest.raises(DomainError):
        set_access(actor=world.admin, employee=world.emp, roles=[foreign.pk], permissions=[])


def test_admin_delegates_and_revokes(world, client_for):
    admin = client_for(world.admin)
    emp = client_for(world.emp.user)
    base = f"{B}/employees/{world.emp.id}/"
    assert admin.post(base + "set-role/", {"role": "junior_hr"}).status_code == 200
    world.emp.user.refresh_from_db()
    assert emp.get(f"{B}/roles/").status_code == 403
    assert emp.post(base + "access/", {}, format="json").status_code == 403
    assert emp.get(f"{B}/applicants/").status_code == 403
    roles = []
    for permission in ["recruitment.manage", "payroll.generate"]:
        res = admin.post(f"{B}/roles/", {"name": permission, "permissions": [permission]}, format="json")
        assert res.status_code == 200, res.content
        roles.append(res.json()["id"])
    res = admin.post(base + "access/", {"roles": roles, "permissions": ["employee.create"]}, format="json")
    assert res.status_code == 200, res.content
    assert set(admin.get(base + "access/").json()["roles"]) == set(roles)
    assert emp.get(f"{B}/applicants/").status_code == 200
    assert emp.post(f"{B}/payslips/publish/", {}).status_code == 403
    assert emp.post(f"{B}/employees/", {}).status_code == 400
    assert emp.get(f"{B}/employees/").json()["count"] == 1
    assert emp.get(f"{B}/salary-structures/").json()["count"] == 1
    assert admin.post(base + "access/", {"roles": [], "permissions": []}, format="json").status_code == 200
    assert emp.get(f"{B}/applicants/").status_code == 403
    assert emp.post(f"{B}/employees/", {}).status_code == 403


def test_department_and_account_controls(world, client_for):
    with tenant_context(world.tenant.pk):
        with pytest.raises(PermissionDeniedError):
            set_role(actor=world.hr.user, employee=world.emp, role="hr")
        world.dept.head = world.emp
        world.dept.save()
        set_role(actor=world.admin, employee=world.emp, role="department_head")
        world.emp.user.refresh_from_db()
        assert can_decide_for(world.emp.user, world.emp2)
        assert not can_decide_for(world.emp.user, world.emp)
    assert client_for(world.emp.user).get(f"{B}/employees/").json()["count"] == 6


def test_change_password_invalidates_access(world):
    client = APIClient()
    url = "/api/v1/auth/token/"
    login = {"username": world.emp.user.username, "password": PW}
    token = client.post(url, login).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    new = "Changed-test-only!2019"
    endpoint = f"{B}/me/password/"
    assert client.post(endpoint, {"current_password": "incorrect", "new_password": new}).status_code == 400
    assert client.post(endpoint, {"current_password": PW, "new_password": new}).status_code == 204
    assert client.get(f"{B}/me/").status_code == 401
    client.credentials()
    assert client.post(url, login).status_code == 401
    assert client.post(url, {**login, "password": new}).status_code == 200


def test_admin_provisions_junior_hr_login(world, client_for):
    admin = client_for(world.admin)
    profile = admin.post(
        f"{B}/employees/",
        {
            "employee_code": "JHR01",
            "first_name": "Junior",
            "company": str(world.company.id),
            "date_of_joining": "2025-01-01",
        },
        format="json",
    )
    assert profile.status_code == 201, profile.content
    url = f"{B}/employees/{profile.json()['id']}/create-login/"
    credentials = {"username": "junior01", "password": PW}
    data = {**credentials, "role": "junior_hr"}
    assert client_for(world.hr.user).post(url, data).status_code == 403
    assert admin.post(url, data).status_code == 400
    from modules.hrms.models import Branch, Grade

    with tenant_context(world.tenant.pk):
        branch = Branch.objects.create(company=world.company, branch_code="B", branch_name="Branch")
        grade = Grade.objects.create(company=world.company, grade_code="G", grade_name="Grade", grade_level=1)
    overview = f"{B}/employee-profiles/{profile.json()['id']}/overview/"
    fields = dict(
        branch=str(branch.pk), department=str(world.dept.pk), grade=str(grade.pk), designation=str(world.desig.pk)
    )
    assert admin.post(overview, {"operation": "edit", "values": fields}, format="json").status_code == 200
    for op in ("submit", "approve", "activate"):
        assert admin.post(overview, {"operation": op}, format="json").status_code == 200
    assert admin.post(url, {**data, "password": "123"}).status_code == 400
    response = admin.post(url, data)
    assert response.status_code == 201 and response.json()["username"] == "junior01"
    assert "password" not in response.json()
    assert admin.post(url, data).status_code == 400
    client = APIClient()
    token = client.post("/api/v1/auth/token/", credentials).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    me = client.get(f"{B}/me/").json()
    assert me["user"]["role"] == "junior_hr"
    assert not me["permissions"]["rights"]
    assert client.get(f"{B}/roles/").status_code == 403
    assert client.get(f"{B}/applicants/").status_code == 403
    assert client.post(f"{B}/payslips/generate/", {}).status_code == 403
