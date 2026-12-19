import uuid

from django.db import migrations, models
from django.utils import timezone


class Migration(migrations.Migration):
    dependencies = [("accounts", "0004_navigation_masters"), ("hrms", "0005_scopedrole_references")]
    operations = [
        migrations.AddField("modulemaster", "icon", models.CharField(max_length=100, blank=True, default="")),
        migrations.AddField("menumaster", "menu_code", models.CharField(max_length=100, null=True, blank=True)),
        migrations.AddConstraint(
            "menumaster", models.UniqueConstraint(fields=["tenant", "module", "menu_code"], name="unique_menu_code")
        ),
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.CreateModel(
                    name="AccessRole",
                    fields=[
                        ("id", models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False, serialize=False)),
                        ("created_at", models.DateTimeField(auto_now_add=True)),
                        ("updated_at", models.DateTimeField(auto_now=True)),
                        ("tenant", models.ForeignKey("tenancy.Tenant", on_delete=models.PROTECT, related_name="+")),
                        ("name", models.CharField(max_length=80)),
                        ("permissions", models.JSONField(default=list)),
                    ],
                    options=dict(
                        db_table="hrms_accessrole",
                        constraints=[models.UniqueConstraint(fields=["tenant", "name"], name="unique_hr_access_role")],
                    ),
                )
            ]
        ),
        migrations.AddField("accessrole", "code", models.CharField(max_length=64, null=True, blank=True)),
        migrations.AddField("accessrole", "description", models.TextField(blank=True, default="")),
        migrations.AddField("accessrole", "is_active", models.BooleanField(default=True)),
        migrations.AddField("accessrole", "is_system", models.BooleanField(default=False)),
        migrations.AddConstraint(
            "accessrole", models.UniqueConstraint(fields=["tenant", "code"], name="unique_role_code")
        ),
        migrations.CreateModel(
            name="UserRole",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", on_delete=models.PROTECT, related_name="+")),
                ("user", models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="role_assignments")),
                (
                    "role",
                    models.ForeignKey("accounts.AccessRole", on_delete=models.PROTECT, related_name="assignments"),
                ),
                (
                    "scope_type",
                    models.CharField(
                        max_length=16,
                        choices=[
                            ("self", "Self"),
                            ("team", "Team"),
                            ("company", "Company"),
                            ("department", "Department"),
                            ("project", "Project"),
                            ("tenant", "Tenant"),
                        ],
                    ),
                ),
                ("scope_id", models.UUIDField(null=True, blank=True)),
                ("is_default", models.BooleanField(default=False)),
                ("is_active", models.BooleanField(default=True)),
                ("valid_from", models.DateTimeField(default=timezone.now)),
                ("expires_at", models.DateTimeField(null=True, blank=True)),
                ("revoked_at", models.DateTimeField(null=True, blank=True)),
                ("assigned_by", models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="+")),
            ],
            options=dict(
                db_table="user_role",
                constraints=[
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
                        | models.Q(scope_type__in=["company", "department", "project"], scope_id__isnull=False),
                        name="assignment_scope",
                    ),
                ],
            ),
        ),
        migrations.CreateModel(
            name="RolePermission",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", on_delete=models.PROTECT, related_name="+")),
                ("role", models.ForeignKey("accounts.AccessRole", on_delete=models.PROTECT, related_name="rules")),
                ("module", models.ForeignKey("accounts.ModuleMaster", on_delete=models.PROTECT, related_name="+")),
                (
                    "menu",
                    models.ForeignKey(
                        "accounts.MenuMaster", on_delete=models.PROTECT, related_name="+", null=True, blank=True
                    ),
                ),
                ("can_view", models.BooleanField(default=False)),
                ("can_add", models.BooleanField(default=False)),
                ("can_edit", models.BooleanField(default=False)),
                ("can_delete", models.BooleanField(default=False)),
                ("can_approve", models.BooleanField(default=False)),
                ("is_active", models.BooleanField(default=True)),
            ],
            options=dict(
                db_table="role_permission",
                constraints=[
                    models.UniqueConstraint(
                        fields=["tenant", "role", "module"], condition=models.Q(menu=None), name="one_module_rule"
                    ),
                    models.UniqueConstraint(fields=["tenant", "role", "module", "menu"], name="one_menu_rule"),
                ],
            ),
        ),
        migrations.CreateModel(
            name="UserRoleSession",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", on_delete=models.PROTECT, related_name="+")),
                ("user", models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="+")),
                ("role_assignment", models.ForeignKey("accounts.UserRole", on_delete=models.PROTECT, related_name="+")),
                ("session_version", models.PositiveIntegerField(default=1)),
                ("login_at", models.DateTimeField(auto_now_add=True)),
                ("last_switched_at", models.DateTimeField(null=True)),
                ("expires_at", models.DateTimeField()),
                ("revoked_at", models.DateTimeField(null=True)),
                ("is_active", models.BooleanField(default=True)),
            ],
            options=dict(db_table="user_role_session", constraints=[]),
        ),
    ]
