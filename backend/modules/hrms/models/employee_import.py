"""Tenant-scoped employee import batches and sanitized row outcomes."""

from django.conf import settings
from django.db import models

from kernel.common.models import TenantOwnedModel


class EmployeeImportBatch(TenantOwnedModel):
    class Mode(models.TextChoices):
        CREATE = "create", "Create only"
        UPDATE = "update", "Update only"
        UPSERT = "upsert", "Create and update"
        VALIDATE = "validate", "Validate only"

    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        VALIDATING = "validating", "Validating"
        READY = "ready", "Ready"
        INVALID = "invalid", "Validation failed"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"

    company = models.ForeignKey("hrms.Company", on_delete=models.PROTECT, related_name="+")
    batch_number = models.CharField(max_length=40)
    template_version = models.CharField(max_length=20, default="1.0")
    import_mode = models.CharField(max_length=16, choices=Mode.choices, default=Mode.CREATE)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.UPLOADED)
    idempotency_key = models.UUIDField()
    file_digest = models.CharField(max_length=64)
    total_rows = models.PositiveIntegerField(default=0)
    valid_rows = models.PositiveIntegerField(default=0)
    error_rows = models.PositiveIntegerField(default=0)
    warning_rows = models.PositiveIntegerField(default=0)
    created_count = models.PositiveIntegerField(default=0)
    updated_count = models.PositiveIntegerField(default=0)
    imported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    confirmed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "employee_import_batch"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "batch_number"],
                name="hr_imp_batch_number_uniq",
            ),
            models.UniqueConstraint(
                fields=["tenant", "idempotency_key"],
                name="hr_imp_idempotency_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant", "company", "-created_at"],
                name="hr_imp_company_created",
            ),
            models.Index(
                fields=["tenant", "status"],
                name="hr_imp_batch_status",
            ),
        ]


class EmployeeImportRow(TenantOwnedModel):
    class Action(models.TextChoices):
        CREATE = "create", "Create"
        UPDATE = "update", "Update"
        SKIP = "skip", "Skip"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        VALID = "valid", "Valid"
        WARNING = "warning", "Warning"
        INVALID = "invalid", "Invalid"
        IMPORTED = "imported", "Imported"
        SKIPPED = "skipped", "Skipped"
        FAILED = "failed", "Failed"

    batch = models.ForeignKey(
        EmployeeImportBatch,
        on_delete=models.PROTECT,
        related_name="rows",
    )
    sheet_name = models.CharField(max_length=31)
    row_number = models.PositiveIntegerField()
    source_ref = models.CharField(max_length=100, blank=True)
    employee = models.ForeignKey(
        "hrms.Employee",
        on_delete=models.PROTECT,
        related_name="+",
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=16, choices=Action.choices, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    error_code = models.CharField(max_length=64, blank=True)
    error_message = models.TextField(blank=True)
    warning_message = models.TextField(blank=True)

    class Meta:
        db_table = "employee_import_row"
        constraints = [
            models.UniqueConstraint(
                fields=["batch", "sheet_name", "row_number"],
                name="hr_imp_sheet_row_uniq",
            ),
            models.CheckConstraint(
                condition=models.Q(row_number__gte=1),
                name="hr_imp_positive_row",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant", "batch", "status"],
                name="hr_imp_row_status",
            ),
        ]
