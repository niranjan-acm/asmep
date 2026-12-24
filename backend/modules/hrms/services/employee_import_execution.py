"""Finalize a confirmed import while retaining a sanitized outcome after rollback."""

from collections import Counter
from dataclasses import dataclass
from uuid import UUID

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow
from modules.hrms.selectors.employee_import_selectors import locked_preview_rows
from modules.hrms.services.employee_import_confirmation import confirm_import_batch
from modules.hrms.services.employee_import_creation import _apply_confirmed_employees

Status = EmployeeImportBatch.Status
Action = EmployeeImportRow.Action
RowStatus = EmployeeImportRow.Status


@dataclass(frozen=True)
class ExecutionResult:
    batch_id: UUID
    status: str
    total: int
    created: int
    updated: int
    skipped: int
    failed: int
    error_code: str | None = None


def _reconcile(batch: EmployeeImportBatch) -> ExecutionResult:
    rows = locked_preview_rows(batch=batch)
    outcomes = Counter((row.action, row.status) for row in rows)
    created = outcomes[Action.CREATE, RowStatus.IMPORTED]
    updated = outcomes[Action.UPDATE, RowStatus.IMPORTED]
    skipped = outcomes[Action.UPDATE, RowStatus.SKIPPED]
    targets = {row.employee_id for row in rows}
    if (
        not rows
        or batch.status != Status.PROCESSING
        or batch.valid_rows != batch.total_rows
        or batch.error_rows
        or len(rows) != batch.total_rows
        or None in targets
        or len(targets) != len(rows)
        or created + updated + skipped != len(rows)
        or batch.created_count != created
        or batch.updated_count != updated
        or (batch.import_mode == "create" and created != len(rows))
        or (batch.import_mode == "update" and created)
    ):
        raise DomainError("Import outcomes do not match the confirmed batch.")
    return ExecutionResult(batch.pk, Status.COMPLETED, len(rows), created, updated, skipped, 0)


def _finish(*, actor: object, batch: EmployeeImportBatch, result: ExecutionResult) -> None:
    batch.status = result.status
    batch.completed_at = timezone.now()
    batch.save(update_fields=["status", "completed_at", "updated_at"])
    record_audit(
        actor=actor,
        action="import_completed" if result.status == Status.COMPLETED else "import_failed",
        entity_type="hrms.EmployeeImportBatch",
        entity_id=batch.pk,
        changes={
            "status": str(result.status),
            "total": result.total,
            "created": result.created,
            "updated": result.updated,
            "skipped": result.skipped,
            "failed": result.failed,
            "error_code": result.error_code,
        },
    )


@transaction.atomic
def execute_employee_import(
    *,
    actor: object,
    company_id: UUID,
    batch_id: UUID,
    mode: str,
    confirmed: bool,
    filename: str,
    content: bytes,
) -> ExecutionResult:
    """Return a failure result after rollback. Reject invalid claims before any writes."""
    batch = confirm_import_batch(
        actor=actor,
        company_id=company_id,
        batch_id=batch_id,
        mode=mode,
        confirmed=confirmed,
        filename=filename,
        content=content,
    )
    if batch.created_count or batch.updated_count or batch.completed_at is not None:
        raise DomainError("Batch already contains execution results.")

    stage = "EXEC_WRITE"
    try:
        with transaction.atomic():
            _apply_confirmed_employees(actor=actor, batch=batch, filename=filename, content=content)
            stage = "EXEC_COUNTS"
            batch.refresh_from_db()
            result = _reconcile(batch)
            stage = "EXEC_FINALIZE"
            _finish(actor=actor, batch=batch, result=result)
    except (PermissionDenied, PermissionDeniedError):
        raise
    except Exception:
        # The savepoint has rolled back employees, history, events and row outcomes.
        # Reload the still-locked claim because Django does not revert Python objects.
        batch.refresh_from_db()
        result = ExecutionResult(batch.pk, Status.FAILED, batch.total_rows, 0, 0, 0, batch.total_rows, stage)
        _finish(actor=actor, batch=batch, result=result)
    return result
