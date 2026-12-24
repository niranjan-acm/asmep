"""Add employee import metadata without modifying existing employee records."""

import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("hrms", "0013_employee_profile_workflow"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="EmployeeImportBatch",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("batch_number", models.CharField(max_length=40)),
                ("template_version", models.CharField(default="1.0", max_length=20)),
                (
                    "import_mode",
                    models.CharField(
                        choices=[
                            ("create", "Create only"),
                            ("update", "Update only"),
                            ("upsert", "Create and update"),
                            ("validate", "Validate only"),
                        ],
                        default="create",
                        max_length=16,
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("uploaded", "Uploaded"),
                            ("validating", "Validating"),
                            ("ready", "Ready"),
                            ("invalid", "Validation failed"),
                            ("processing", "Processing"),
                            ("completed", "Completed"),
                            ("failed", "Failed"),
                            ("cancelled", "Cancelled"),
                        ],
                        default="uploaded",
                        max_length=16,
                    ),
                ),
                ("idempotency_key", models.UUIDField()),
                ("file_digest", models.CharField(max_length=64)),
                ("total_rows", models.PositiveIntegerField(default=0)),
                ("valid_rows", models.PositiveIntegerField(default=0)),
                ("error_rows", models.PositiveIntegerField(default=0)),
                ("warning_rows", models.PositiveIntegerField(default=0)),
                ("created_count", models.PositiveIntegerField(default=0)),
                ("updated_count", models.PositiveIntegerField(default=0)),
                ("confirmed_at", models.DateTimeField(blank=True, null=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                (
                    "company",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="hrms.company",
                    ),
                ),
                (
                    "imported_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "tenant",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="tenancy.tenant",
                    ),
                ),
            ],
            options={
                "db_table": "employee_import_batch",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("tenant", "batch_number"),
                        name="hr_imp_batch_number_uniq",
                    ),
                    models.UniqueConstraint(
                        fields=("tenant", "idempotency_key"),
                        name="hr_imp_idempotency_uniq",
                    ),
                ],
                "indexes": [
                    models.Index(
                        fields=["tenant", "company", "-created_at"],
                        name="hr_imp_company_created",
                    ),
                    models.Index(
                        fields=["tenant", "status"],
                        name="hr_imp_batch_status",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="EmployeeImportRow",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("sheet_name", models.CharField(max_length=31)),
                ("row_number", models.PositiveIntegerField()),
                ("source_ref", models.CharField(blank=True, max_length=100)),
                (
                    "action",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("create", "Create"),
                            ("update", "Update"),
                            ("skip", "Skip"),
                        ],
                        max_length=16,
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending", "Pending"),
                            ("valid", "Valid"),
                            ("warning", "Warning"),
                            ("invalid", "Invalid"),
                            ("imported", "Imported"),
                            ("skipped", "Skipped"),
                            ("failed", "Failed"),
                        ],
                        default="pending",
                        max_length=16,
                    ),
                ),
                ("error_code", models.CharField(blank=True, max_length=64)),
                ("error_message", models.TextField(blank=True)),
                ("warning_message", models.TextField(blank=True)),
                (
                    "batch",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="rows",
                        to="hrms.employeeimportbatch",
                    ),
                ),
                (
                    "employee",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="hrms.employee",
                    ),
                ),
                (
                    "tenant",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="+",
                        to="tenancy.tenant",
                    ),
                ),
            ],
            options={
                "db_table": "employee_import_row",
                "constraints": [
                    models.UniqueConstraint(
                        fields=("batch", "sheet_name", "row_number"),
                        name="hr_imp_sheet_row_uniq",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(row_number__gte=1),
                        name="hr_imp_positive_row",
                    ),
                ],
                "indexes": [
                    models.Index(
                        fields=["tenant", "batch", "status"],
                        name="hr_imp_row_status",
                    ),
                ],
            },
        ),
    ]
