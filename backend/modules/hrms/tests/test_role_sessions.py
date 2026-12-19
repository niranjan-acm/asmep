from datetime import timedelta
from uuid import uuid4

import pytest
from django.core.management import call_command
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework.test import APIClient

from kernel.accounts.models import AccessRole, MenuMaster, ModuleMaster, RolePermission, User, UserRole
from kernel.rbac.policy import Policy
from kernel.rbac.sessions import switch
from kernel.tenancy.context import tenant_context

pytestmark = pytest.mark.django_db
AUTH = "/api/v1/auth/"
ACCESS = "/api/access/"


def login(user):
    client = APIClient()
    response = client.post(AUTH + "token/", {"username": user.username, "password": "test-pass-49"}, format="json")
    assert response.status_code == 200, response.content
    client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
    return client, response.data


@pytest.fixture
def setup(world):
    with tenant_context(world.tenant.pk):
        for user in (world.admin, world.emp.user):
            user.set_password("test-pass-49")
            user.save(update_fields=["password"])
        call_command("seed_navigation", tenant=world.tenant.pk, activate=True)
        role = AccessRole.objects.create(name="Reader", code="READER")
        grant = UserRole.objects.create(user=world.emp.user, role=role, scope_type="tenant", assigned_by=world.admin)
        yield world, grant


def test_role_switch_invalidates_only_one_login(setup):
    world, grant = setup
    client, first = login(world.emp.user)
    second, _ = login(world.emp.user)
    assert first["active_assignment_id"] != str(grant.pk)
    result = client.post(ACCESS + "switch-role/", {"assignment_id": str(grant.pk)}, format="json")
    assert result.status_code == 200
    assert client.get(ACCESS + "my-roles/").status_code == 401
    assert APIClient().post(AUTH + "token/refresh/", {"refresh": first["refresh"]}).status_code == 401
    assert second.get(ACCESS + "my-roles/").status_code == 200
    refreshed = APIClient().post(AUTH + "token/refresh/", {"refresh": result.data["refresh"]})
    assert refreshed.status_code == 200
    client.credentials(HTTP_AUTHORIZATION="Bearer " + refreshed.data["access"])
    assert client.get(ACCESS + "my-roles/").data["active_assignment_id"] == str(grant.pk)
    assert client.post(AUTH + "logout/").status_code == 204
    assert client.get(ACCESS + "navigation/").status_code == 401


def test_default_and_expiry_fallback(setup):
    world, grant = setup
    grant.is_default = True
    grant.save()
    client, data = login(world.emp.user)
    assert data["active_assignment_id"] == str(grant.pk)
    grant.valid_from = timezone.now() - timedelta(days=2)
    grant.expires_at = timezone.now() - timedelta(days=1)
    grant.save()
    assert client.get(ACCESS + "navigation/").status_code == 401
    assert login(world.emp.user)[1]["active_assignment_id"] != str(grant.pk)


def test_service_rejects_other_user_and_foreign_assignment(setup, other_tenant):
    world, grant = setup
    with tenant_context(other_tenant.pk):
        user = User.objects.create_user(username="outside", tenant=other_tenant)
        role = AccessRole.objects.create(name="Other")
        foreign = UserRole.objects.create(user=user, role=role, assigned_by=user, scope_type="tenant")
    client, data = login(world.admin)
    from rest_framework_simplejwt.tokens import AccessToken

    with tenant_context(world.tenant.pk):
        for target in [grant.pk, foreign.pk, uuid4()]:
            with pytest.raises(PermissionDenied):
                switch(user=world.admin, token=AccessToken(data["access"]), assignment_id=target)
    assert client.get(ACCESS + "modules/").status_code == 200


def test_navigation_and_drf_permissions(setup):
    world, grant = setup
    module = ModuleMaster.objects.get(module_code="PMG")
    menu = MenuMaster.objects.get(module=module, menu_code="project-master")
    RolePermission.objects.create(role=grant.role, module=module, menu=menu, can_view=True)
    grant.is_default = True
    grant.save()
    client, _ = login(world.emp.user)
    nav = client.get(ACCESS + "navigation/").data
    assert [m["name"] for m in nav["modules"]] == ["PMG"]
    assert nav["modules"][0]["menus"][0]["subMenus"] == ["Project Master"]
    assert nav["actions"][str(menu.pk)] == ["view"]
    assert client.get("/api/v1/pmg/projects/").status_code == 200
    assert client.post("/api/v1/pmg/projects/", {}).status_code == 403
    assert client.get(ACCESS + "roles/").status_code == 403
    assert client.get("/api/v1/hrms/employees/").status_code == 403
    with tenant_context(world.tenant.pk):
        MenuMaster.objects.filter(pk=menu.parent_id).update(is_active=False)
    assert client.get(ACCESS + "navigation/").data["modules"] == []


def test_child_denial_overrides_parent_and_module(setup):
    world, grant = setup
    module = ModuleMaster.objects.get(module_code="HRMS")
    child = MenuMaster.objects.get(module=module, menu_code="applications")
    RolePermission.objects.create(module=module, role=grant.role, can_view=True, can_edit=True)
    RolePermission.objects.create(module=module, role=grant.role, menu=child.parent, can_view=True)
    assert not Policy(grant).permits("HRMS", "applications", "edit")
    RolePermission.objects.create(module=module, role=grant.role, menu=child)
    assert not Policy(grant).permits("HRMS", "applications", "view")


def test_seed_idempotent_and_admin_without_employee(setup):
    world, _ = setup
    call_command("seed_navigation", tenant=world.tenant.pk, activate=True)
    assert ModuleMaster.objects.count() == 5
    assert MenuMaster.objects.filter(parent=None).count() == 32
    client, _ = login(world.admin)
    result = client.post(ACCESS + "roles/", {"name": "Planner", "code": "PLANNER"}, format="json")
    assert result.status_code == 201, result.content
    pk = result.data["id"]
    assert client.delete(ACCESS + f"roles/{pk}/").status_code == 204
    with tenant_context(world.tenant.pk):
        assert not AccessRole.objects.get(pk=pk).is_active


def test_downgraded_admin_loses_session(setup):
    world, _ = setup
    client, _ = login(world.admin)
    User.objects.filter(pk=world.admin.pk).update(role="employee")
    assert client.get(ACCESS + "navigation/").status_code == 401


def test_assignment_default_and_overlap(setup):
    world, grant = setup
    admin, _ = login(world.admin)
    payload = {"user": str(world.emp.user_id), "role": str(grant.role_id), "scope_type": "tenant"}
    assert admin.post(ACCESS + "user-roles/", payload, format="json").status_code == 400
    response = admin.patch(ACCESS + f"user-roles/{grant.pk}/", {"is_default": True}, format="json")
    assert response.status_code == 200, response.content
    assert login(world.emp.user)[1]["active_assignment_id"] == str(grant.pk)


def test_project_scope_filters_other_projects(setup):
    from django.apps import apps

    Project = apps.get_model("pmg", "Project")
    world, grant = setup
    project = Project.objects.create(code="ONE", name="First")
    Project.objects.create(code="TWO", name="Second")
    grant.scope_type = "project"
    grant.scope_id = project.pk
    grant.is_default = True
    grant.save()
    module = ModuleMaster.objects.get(module_code="PMG")
    RolePermission.objects.create(role=grant.role, module=module, can_view=True, can_add=True)
    client, _ = login(world.emp.user)
    roles = client.get(ACCESS + "my-roles/").data["roles"]
    display = {role["scope"]: (role["scope_code"], role["scope_label"]) for role in roles}
    assert display == {"project": ("ONE", "First"), "self": (None, "Self Service")}
    data = client.get("/api/v1/pmg/projects/").data
    rows = data["results"] if isinstance(data, dict) else data
    assert [str(row["id"]) for row in rows] == [str(project.pk)]
    assert client.post("/api/v1/pmg/projects/", {}).status_code == 403


def test_admin_directory_and_session_revocation(setup):
    world, _ = setup
    admin, _ = login(world.admin)
    emp, _ = login(world.emp.user)
    for route in ("users/", "sessions/", "audit/"):
        assert emp.get(ACCESS + route).status_code == 403
    users = admin.get(ACCESS + "users/").json()["results"]
    assert any(row["username"] == world.emp.user.username and row["signed_in"] for row in users)
    assert all("password" not in row for row in users)
    sessions = admin.get(ACCESS + "sessions/").json()["results"]
    for row in sessions:
        url = ACCESS + "sessions/" + row["id"] + "/revoke/"
        if row["current"]:
            assert admin.post(url).status_code == 400
        elif row["username"] == world.emp.user.username:
            assert emp.post(url).status_code == 403
            assert admin.post(url).status_code == 204
            assert admin.post(url).status_code == 404
    assert emp.get(ACCESS + "my-roles/").status_code == 401
    log = admin.get(ACCESS + "audit/").json()["results"][0]
    assert log["action"] == "revoke_session"
    assert "changes" not in log


def test_non_admin_cannot_revoke_session(setup):
    from kernel.accounts.access_service import revoke_session

    world, _ = setup
    with pytest.raises(PermissionDenied):
        revoke_session(actor=world.emp.user, session_id=uuid4())


def test_global_lists_exclude_foreign_tenant(setup, other_tenant):
    from kernel.accounts.models import UserRoleSession
    from kernel.audit.services import record_audit

    world, _ = setup
    with tenant_context(other_tenant.pk):
        user = User.objects.create_user(username="foreign-admin-test", tenant=other_tenant)
        role = AccessRole.objects.create(name="Foreign", code="FOREIGN")
        grant = UserRole.objects.create(user=user, role=role, assigned_by=user, scope_type="tenant")
        session = UserRoleSession.objects.create(
            user=user, role_assignment=grant, expires_at=timezone.now() + timedelta(hours=1)
        )
        log = record_audit(actor=user, action="create", entity_type="accounts.UserRole", entity_id=grant.pk)
    admin, _ = login(world.admin)
    for route, item in [("users", user), ("sessions", session), ("audit", log)]:
        rows = admin.get(f"{ACCESS}{route}/").json()["results"]
        assert str(item.pk) not in [row["id"] for row in rows]
    assert admin.post(f"{ACCESS}sessions/{session.pk}/revoke/").status_code == 404


def test_account_admin_api(setup, other_tenant):
    world, _ = setup
    admin, _ = login(world.admin)
    employee, _ = login(world.emp.user)
    url = ACCESS + "users/"
    payload = {"username": "demo-consultant", "password": "New-fixture-43!", "role": "admin", "is_superuser": True}
    assert employee.post(url, payload, format="json").status_code == 403
    created = admin.post(url, payload, format="json")
    assert created.status_code == 201, created.content
    assert "password" not in created.data
    user = User.objects.get(pk=created.data["id"])
    assert user.tenant_id == world.tenant.pk and not user.is_superuser and user.role == "employee"
    assert user.check_password(payload["password"])
    assert admin.post(url, payload, format="json").status_code == 400
    assert admin.patch(url + str(world.admin.pk) + "/", {"is_active": False}, format="json").status_code == 403
    foreign = User.objects.create_user(username="outside-directory", tenant=other_tenant)
    assert admin.patch(url + str(foreign.pk) + "/", {"is_active": False}, format="json").status_code == 404
    detail = url + str(world.emp.user_id) + "/"
    assert admin.patch(detail, {"password": "Second-fixture-78!"}, format="json").status_code == 200
    assert employee.get(ACCESS + "my-roles/").status_code == 401
    assert admin.patch(detail, {"is_active": False}, format="json").status_code == 200
    assert (
        admin.patch(detail, {"is_active": True, "first_name": "Updated"}, format="json").data["first_name"] == "Updated"
    )
    audit = admin.get(ACCESS + "audit/", {"user": str(world.emp.user_id)}).json()["results"]
    assert any(r["action"] == "reset_password" for r in audit)
    assert all(r["actor"] == world.emp.user.username or r["target_user_id"] == str(world.emp.user_id) for r in audit)


def test_account_service_requires_admin(setup):
    from kernel.accounts.account_service import save_account

    world, _ = setup
    with pytest.raises(PermissionDenied):
        save_account(actor=world.emp.user, values={"username": "test"})


def test_three_role_switch_replaces_rights_and_audits(setup):
    from django.apps import apps

    from kernel.audit.models import AuditLog

    world, site = setup
    project = apps.get_model("pmg", "Project").objects.create(code="TEST", name="Test Project")
    site.role.name = "Site Engineer"
    site.role.save()
    site.scope_type = "project"
    site.scope_id = project.pk
    site.save()
    manager = UserRole.objects.create(
        user=world.emp.user,
        role=AccessRole.objects.create(name="Project Manager", code="PROJECT_MANAGER"),
        scope_type="project",
        scope_id=project.pk,
        assigned_by=world.admin,
    )
    module = ModuleMaster.objects.get(module_code="PMG")
    menu = MenuMaster.objects.get(module=module, menu_code="project-master")
    RolePermission.objects.create(role=site.role, module=module, menu=menu, can_view=True, can_edit=True)
    RolePermission.objects.create(role=manager.role, module=module, can_view=True, can_add=True, can_approve=True)
    client, tokens = login(world.emp.user)
    result = client.get(ACCESS + "my-roles/").json()
    ids = {r["name"]: r["assignment_id"] for r in result["roles"]}
    assert ids["Employee"] == tokens["active_assignment_id"]
    assert {ids["Site Engineer"], ids["Project Manager"]} == {str(site.pk), str(manager.pk)}
    for name, actions in [
        ("Site Engineer", ["view", "edit"]),
        ("Project Manager", ["view", "add", "approve"]),
        ("Employee", []),
    ]:
        response = client.post(ACCESS + "switch-role/", {"assignment_id": ids[name]}, format="json")
        assert response.status_code == 200, response.content
        assert client.get(ACCESS + "my-roles/").status_code == 401
        client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
        nav = client.get(ACCESS + "navigation/").json()
        assert nav["actions"].get(str(menu.pk), []) == actions
        assert client.get(ACCESS + "users/").status_code == 403
        if actions:
            assert [m["name"] for m in nav["modules"]] == ["PMG"]
    assert (
        AuditLog.objects.filter(tenant_id=world.tenant.pk, actor_id=world.emp.user_id, action="role_switch").count()
        == 3
    )


def test_matrix_round_trip_all_actions(setup):
    world, grant = setup
    module = ModuleMaster.objects.get(module_code="PMG")
    menu = MenuMaster.objects.get(module=module, menu_code="project-master")
    grant.is_default = True
    grant.save()
    admin, _ = login(world.admin)
    user, _ = login(world.emp.user)
    url = ACCESS + "role-permissions/"
    actions = ["view", "add", "edit", "delete", "approve"]
    rule = {
        "module": str(module.pk),
        "role": str(grant.role_id),
        "menu": str(menu.pk),
        **{"can_" + a: True for a in actions},
    }
    assert user.post(url, rule, format="json").status_code == 403
    saved = admin.post(url, rule, format="json")
    assert saved.status_code == 201, saved.content
    detail = url + str(saved.data["id"]) + "/"

    def rights():
        return user.get(ACCESS + "navigation/").json()["actions"].get(str(menu.pk), [])

    assert rights() == actions
    for action in reversed(actions):
        assert admin.patch(detail, {"can_" + action: False}, format="json").status_code == 200
        assert rights() == actions[: actions.index(action)]
    assert admin.patch(detail, {"can_approve": True}, format="json").status_code == 200
    assert rights() == []
    log = admin.get(ACCESS + "audit/").json()["results"]
    assert any(row["entity_id"] == str(saved.data["id"]) and row["action"] == "update" for row in log)


def test_session_expiry_and_deactivation(setup):
    from kernel.accounts.models import UserRoleSession

    world, _ = setup
    client, data = login(world.emp.user)
    with tenant_context(world.tenant.pk):
        UserRoleSession.objects.filter(user=world.emp.user).update(expires_at=timezone.now() - timedelta(minutes=1))
    assert client.get(ACCESS + "my-roles/").status_code == 401
    assert APIClient().post(AUTH + "token/refresh/", {"refresh": data["refresh"]}).status_code == 401
    client, data = login(world.emp.user)
    admin, _ = login(world.admin)
    url = ACCESS + f"users/{world.emp.user_id}/"
    for state in (False, True):
        assert admin.patch(url, {"is_active": state}, format="json").status_code == 200
    assert client.get(ACCESS + "my-roles/").status_code == 401
    assert APIClient().post(AUTH + "token/refresh/", {"refresh": data["refresh"]}).status_code == 401
    assert login(world.emp.user)[0].get(ACCESS + "my-roles/").status_code == 200


def test_standalone_account_requires_default_and_loses_access_on_revocation(setup):
    world, grant = setup
    admin, _ = login(world.admin)
    credentials = {"username": "external-reviewer", "password": "test-pass-49"}
    created = admin.post(ACCESS + "users/", credentials, format="json")
    assert created.status_code == 201, created.content
    assert created.data["employee_code"] is None
    assert APIClient().post(AUTH + "token/", credentials, format="json").status_code == 401
    target = User.objects.get(pk=created.data["id"])
    payload = {"user": str(target.pk), "role": str(grant.role_id), "scope_type": "tenant", "is_default": True}
    assigned = admin.post(ACCESS + "user-roles/", payload, format="json")
    assert assigned.status_code == 201, assigned.content
    client, tokens = login(target)
    assert str(assigned.data["id"]) == tokens["active_assignment_id"]
    assert client.get(ACCESS + "navigation/").json()["modules"] == []
    assert client.get(ACCESS + "users/").status_code == 403
    url = ACCESS + "user-roles/" + str(assigned.data["id"]) + "/"
    assert admin.patch(url, {"is_active": False}, format="json").status_code == 200
    assert client.get(ACCESS + "my-roles/").status_code == 401
    assert APIClient().post(AUTH + "token/refresh/", {"refresh": tokens["refresh"]}).status_code == 401


def test_hrms_menu_move_keeps_ids_and_uses_new_parent(setup):
    from io import StringIO

    from kernel.audit.models import AuditLog

    world, grant = setup
    module = ModuleMaster.objects.get(module_code="HRMS")
    menus = MenuMaster.objects.filter(module=module)
    core = menus.get(menu_code="core-master-setup")
    attendance = menus.get(menu_code="attendance-shift-management")
    performance = menus.get(menu_code="performance-management")
    targets = {"shifts": attendance, "geo-fencing": attendance, "kra": performance, "kpi": performance}
    before = {code: menus.get(menu_code=code).pk for code in targets}
    menus.filter(pk__in=before.values()).update(parent=core)
    menus.filter(pk=before["kpi"]).update(menu_code=None)
    RolePermission.objects.create(role=grant.role, module=module, menu=attendance, can_view=True)
    direct = RolePermission.objects.create(
        role=grant.role, module=module, menu_id=before["kra"], can_view=True, can_edit=True
    )
    preview = StringIO()
    call_command("seed_navigation", tenant=world.tenant.pk, dry_run=True, stdout=preview)
    assert "Shifts -> attendance-shift-management | roles with changed actions: 1" in preview.getvalue()
    assert menus.filter(pk__in=before.values(), parent=core).count() == 4
    for _ in range(2):
        call_command("seed_navigation", tenant=world.tenant.pk)
    for code, target in targets.items():
        assert menus.get(menu_code=code, parent=target).pk == before[code]
    assert menus.get(menu_code="departments").parent_id == core.pk
    assert AuditLog.objects.filter(tenant_id=world.tenant.pk, action="move_menu").count() == 4
    assert RolePermission.objects.get(pk=direct.pk).menu_id == before["kra"]
    policy = Policy(grant)
    assert policy.permits("HRMS", "shifts", "view")
    assert policy.permits("HRMS", "kra", "edit")
    assert not policy.permits("HRMS", "kpi", "view")
