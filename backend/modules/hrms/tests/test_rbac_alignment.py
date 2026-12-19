from uuid import uuid4

import pytest
from django.contrib.auth.models import Permission
from django.db import IntegrityError, transaction

from kernel.accounts.models import MenuMaster, MenuPermissionMapping, ModuleMaster
from kernel.audit.models import AuditLog
from kernel.tenancy.context import tenant_context
from modules.hrms.access import active_assignments
from modules.hrms.models import ScopedRole
from modules.hrms.services.access_service import assign_scope, save_role

pytestmark = pytest.mark.django_db


def test_navigation_mapping_is_unique_and_tenant_scoped(tenant, other_tenant):
    permission = Permission.objects.get(content_type__app_label="auth", codename="view_group")
    with tenant_context(tenant.pk):
        module = ModuleMaster.objects.create(module_code="HRMS", module_name="HR")
        menu = MenuMaster.objects.create(module=module, label="Directory")
        MenuPermissionMapping.objects.create(menu=menu, permission=permission)
        with pytest.raises(IntegrityError), transaction.atomic():
            MenuPermissionMapping.objects.create(menu=menu, permission=permission)
    with tenant_context(other_tenant.pk):
        assert not ModuleMaster.objects.filter(pk=module.pk).exists()
        assert not MenuMaster.objects.filter(pk=menu.pk).exists()
        assert not MenuPermissionMapping.objects.filter(menu=menu).exists()
        ModuleMaster.objects.create(module_code="HRMS", module_name="HR")


@pytest.fixture
def reader(world):
    with tenant_context(world.tenant.pk):
        return save_role(actor=world.admin, name="Directory reader", permissions=["employee.view"])


def test_grant_login_fallback_and_restrictions(world, reader):
    with tenant_context(world.tenant.pk):
        grant = assign_scope(actor=world.admin, employee=world.emp, role=reader.pk, scope="self")
        assert grant.user_id == world.emp.user_id
        assert grant.group_id is None
        rows = ScopedRole.objects.filter(pk=grant.pk)
        rows.update(user_id=None)
        assert active_assignments(world.emp.user).filter(pk=grant.pk).exists()
        for change in (
            {"user_id": world.emp2.user_id},
            {"is_active": False},
            {"branch_id": uuid4()},
            {"project_id": uuid4()},
        ):
            rows.update(
                **({"user_id": grant.user_id, "is_active": True, "branch_id": None, "project_id": None} | change)
            )
            assert not active_assignments(world.emp.user).filter(pk=grant.pk).exists()


def test_api_grant_and_revoke_track_target(world, reader, client_for):
    admin = client_for(world.admin)
    url = f"/api/v1/hrms/employees/{world.emp.pk}/"
    result = admin.post(url + "scopes/", {"role": str(reader.pk), "scope": "self"}, format="json")
    assert result.status_code == 201, result.content
    grant_id = result.json()["id"]
    assert admin.post(url + "revoke-scope/", {"grant_id": grant_id}).status_code == 204
    with tenant_context(world.tenant.pk):
        grant = ScopedRole.objects.get(pk=grant_id)
        assert not grant.is_active and grant.revoked_at is not None
        actions = AuditLog.objects.filter(
            tenant_id=world.tenant.pk, actor_id=world.admin.pk, target_user_id=world.emp.user_id
        ).values_list("action", flat=True)
        assert {"grant_scope", "revoke_scope"} <= set(actions)
