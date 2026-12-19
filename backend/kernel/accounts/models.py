import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

from kernel.common.models import TenantOwnedModel
from kernel.rbac.roles import Role


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey("tenancy.Tenant", null=True, blank=True, on_delete=models.PROTECT, related_name="users")
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.EMPLOYEE)


class ModuleMaster(TenantOwnedModel):
    icon = models.CharField(max_length=100, blank=True, default="")
    module_code = models.CharField(max_length=30)
    module_name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    sort_order = models.IntegerField(default=0)

    class Meta:
        db_table = "module_master"
        constraints = [models.UniqueConstraint(fields=["tenant", "module_code"], name="rbac_tenant_module_code")]


class MenuMaster(TenantOwnedModel):
    module = models.ForeignKey("accounts.ModuleMaster", on_delete=models.PROTECT, related_name="menus")
    parent = models.ForeignKey(
        "accounts.MenuMaster", on_delete=models.PROTECT, null=True, blank=True, related_name="children"
    )
    menu_code = models.CharField(max_length=100, null=True, blank=True)
    label = models.CharField(max_length=100)
    url_name = models.CharField(max_length=150, blank=True)
    icon = models.CharField(max_length=100, blank=True)
    sort_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "menu_master"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "module", "menu_code"], name="unique_menu_code"),
            models.CheckConstraint(condition=~models.Q(parent=models.F("id")), name="rbac_menu_not_own_parent"),
        ]


class MenuPermissionMapping(TenantOwnedModel):
    menu = models.ForeignKey("accounts.MenuMaster", on_delete=models.PROTECT, related_name="permission_mappings")
    permission = models.ForeignKey("auth.Permission", on_delete=models.PROTECT, related_name="+")

    class Meta:
        db_table = "menu_permission_mapping"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "menu", "permission"], name="rbac_tenant_menu_permission")
        ]


class AccessRole(TenantOwnedModel):
    name = models.CharField(max_length=80)
    permissions = models.JSONField(default=list)
    code = models.CharField(max_length=64, null=True, blank=True)
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    is_system = models.BooleanField(default=False)

    class Meta:
        db_table = "hrms_accessrole"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "name"], name="unique_hr_access_role"),
            models.UniqueConstraint(fields=["tenant", "code"], name="unique_role_code"),
        ]


class UserRole(TenantOwnedModel):
    user = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="role_assignments")
    role = models.ForeignKey("accounts.AccessRole", on_delete=models.PROTECT, related_name="assignments")
    scope_type = models.CharField(
        max_length=16,
        choices=[
            ("self", "Self"),
            ("team", "Team"),
            ("company", "Company"),
            ("department", "Department"),
            ("branch", "Branch"),
            ("project", "Project"),
            ("tenant", "Tenant"),
        ],
    )
    scope_id = models.UUIDField(null=True, blank=True)
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    valid_from = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    assigned_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="+")

    class Meta:
        db_table = "user_role"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "user"],
                condition=models.Q(is_default=True, is_active=True, revoked_at=None),
                name="one_default_role",
            ),
            models.CheckConstraint(
                condition=models.Q(expires_at=None) | models.Q(expires_at__gt=models.F("valid_from")),
                name="assignment_dates",
            ),
            models.CheckConstraint(
                condition=models.Q(scope_type__in=["self", "team", "tenant"], scope_id=None)
                | models.Q(scope_type__in=["company", "department", "project", "branch"], scope_id__isnull=False),
                name="assignment_scope",
            ),
        ]


class RolePermission(TenantOwnedModel):
    role = models.ForeignKey("accounts.AccessRole", on_delete=models.PROTECT, related_name="rules")
    module = models.ForeignKey("accounts.ModuleMaster", on_delete=models.PROTECT, related_name="+")
    menu = models.ForeignKey("accounts.MenuMaster", on_delete=models.PROTECT, related_name="+", null=True, blank=True)
    can_view = models.BooleanField(default=False)
    can_add = models.BooleanField(default=False)
    can_edit = models.BooleanField(default=False)
    can_delete = models.BooleanField(default=False)
    can_approve = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "role_permission"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "role", "module"], condition=models.Q(menu=None), name="one_module_rule"
            ),
            models.UniqueConstraint(fields=["tenant", "role", "module", "menu"], name="one_menu_rule"),
        ]


class UserRoleSession(TenantOwnedModel):
    user = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="+")
    role_assignment = models.ForeignKey("accounts.UserRole", on_delete=models.PROTECT, related_name="+")
    session_version = models.PositiveIntegerField(default=1)
    login_at = models.DateTimeField(auto_now_add=True)
    last_switched_at = models.DateTimeField(null=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "user_role_session"
