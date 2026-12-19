import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0003_alter_user_role"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("tenancy", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="ModuleMaster",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", on_delete=models.PROTECT, related_name="+")),
                ("module_code", models.CharField(max_length=30)),
                ("module_name", models.CharField(max_length=100)),
                ("is_active", models.BooleanField(default=True)),
                ("sort_order", models.IntegerField(default=0)),
            ],
            options={
                "db_table": "module_master",
                "constraints": [
                    models.UniqueConstraint(fields=["tenant", "module_code"], name="rbac_tenant_module_code")
                ],
            },
        ),
        migrations.CreateModel(
            name="MenuMaster",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", on_delete=models.PROTECT, related_name="+")),
                ("module", models.ForeignKey("accounts.ModuleMaster", on_delete=models.PROTECT, related_name="menus")),
                (
                    "parent",
                    models.ForeignKey(
                        "accounts.MenuMaster", on_delete=models.PROTECT, null=True, blank=True, related_name="children"
                    ),
                ),
                ("label", models.CharField(max_length=100)),
                ("url_name", models.CharField(max_length=150, blank=True)),
                ("icon", models.CharField(max_length=100, blank=True)),
                ("sort_order", models.IntegerField(default=0)),
                ("is_active", models.BooleanField(default=True)),
            ],
            options={
                "db_table": "menu_master",
                "constraints": [
                    models.CheckConstraint(condition=~models.Q(parent=models.F("id")), name="rbac_menu_not_own_parent")
                ],
            },
        ),
        migrations.CreateModel(
            name="MenuPermissionMapping",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("tenant", models.ForeignKey("tenancy.Tenant", on_delete=models.PROTECT, related_name="+")),
                (
                    "menu",
                    models.ForeignKey(
                        "accounts.MenuMaster", on_delete=models.PROTECT, related_name="permission_mappings"
                    ),
                ),
                ("permission", models.ForeignKey("auth.Permission", on_delete=models.PROTECT, related_name="+")),
            ],
            options={
                "db_table": "menu_permission_mapping",
                "constraints": [
                    models.UniqueConstraint(fields=["tenant", "menu", "permission"], name="rbac_tenant_menu_permission")
                ],
            },
        ),
    ]
