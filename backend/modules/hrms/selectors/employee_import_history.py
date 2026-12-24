"""Read only the current uploader's import history in the active tenant."""

from datetime import date
from uuid import UUID

from django.core.exceptions import PermissionDenied
from django.db.models import QuerySet

from kernel.audit.models import AuditLog
from kernel.rbac.policy import hr_rights
from kernel.tenancy.context import get_current_tenant_id
from modules.hrms.access import effective_rights
from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow


def history_batches(
    *,
    actor: object,
    company_id: UUID | None = None,
    search: str = "",
    mode: str | None = None,
    status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> QuerySet:
    tenant = get_current_tenant_id()
    if not tenant or getattr(actor, "tenant_id", None) != tenant or not actor.is_active:
        raise PermissionDenied
    grant = getattr(actor, "active_assignment", None)
    if grant is not None and grant.scope_type != "tenant":
        raise PermissionDenied
    rights = hr_rights(grant) if grant is not None else effective_rights(actor)
    if not {"employee.view", "employee.create"}.issubset(rights):
        raise PermissionDenied
    batches = EmployeeImportBatch.objects.filter(
        tenant_id=tenant, imported_by=actor, company__tenant_id=tenant, company__is_active=True
    )
    if company_id is not None:
        batches = batches.filter(company_id=company_id)
    if search.strip():
        batches = batches.filter(batch_number__icontains=search.strip())
    if mode is not None:
        batches = batches.filter(import_mode=mode)
    if status is not None:
        batches = batches.filter(status=status)
    if date_from is not None:
        batches = batches.filter(created_at__date__gte=date_from)
    if date_to is not None:
        batches = batches.filter(created_at__date__lte=date_to)
    return batches.defer("file_digest", "idempotency_key").order_by("-created_at", "-pk")


def history_detail(*, actor: object, batch_id: UUID) -> tuple[EmployeeImportBatch, QuerySet, str]:
    batch = history_batches(actor=actor).filter(pk=batch_id).first()
    if batch is None:
        raise PermissionDenied
    rows = (
        EmployeeImportRow.objects.filter(tenant_id=batch.tenant_id, batch_id=batch.pk)
        .order_by("sheet_name", "row_number", "pk")
        .values("row_number", "action", "status")
    )
    code = ""
    if batch.status == EmployeeImportBatch.Status.FAILED:
        value = (
            AuditLog.objects.filter(
                tenant_id=batch.tenant_id,
                entity_type="hrms.EmployeeImportBatch",
                entity_id=str(batch.pk),
                action="import_failed",
            )
            .order_by("-created_at", "-pk")
            .values_list("changes__error_code", flat=True)
            .first()
        )
        if isinstance(value, str):
            code = value
    return batch, rows, code
