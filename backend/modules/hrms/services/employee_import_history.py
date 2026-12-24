"""Bounded import history responses. Never serialize workbook values or audit payloads."""

from datetime import date
from uuid import UUID

from django.db.models import QuerySet

from kernel.common.exceptions import DomainError
from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow
from modules.hrms.selectors.employee_import_history import history_batches, history_detail

Status = EmployeeImportBatch.Status
FAILURES = {
    "EXEC_WRITE": "Employee changes could not be applied.",
    "EXEC_COUNTS": "Import counts could not be reconciled.",
    "EXEC_FINALIZE": "The import could not be finalized.",
}


def _page(rows: QuerySet, page: int, size: int) -> tuple[int, list]:
    if type(page) is not int or type(size) is not int or page < 1 or not 1 <= size <= 100:
        raise DomainError("Use a positive page number and a page size from 1 to 100.")
    count = rows.count()
    start = (page - 1) * size
    return count, list(rows[start : start + size]) if start < count else []


def _summary(batch: EmployeeImportBatch) -> dict:
    completed = batch.status == Status.COMPLETED
    skipped = batch.total_rows - batch.created_count - batch.updated_count if completed else 0
    return {
        "id": str(batch.pk),
        "batch_number": batch.batch_number,
        "company_id": str(batch.company_id),
        "imported_by_id": str(batch.imported_by_id),
        "mode": batch.import_mode,
        "status": batch.status,
        "created_at": batch.created_at.isoformat(),
        "confirmed_at": batch.confirmed_at.isoformat() if batch.confirmed_at else None,
        "completed_at": batch.completed_at.isoformat() if batch.completed_at else None,
        "total": batch.total_rows,
        "valid": batch.valid_rows,
        "invalid": batch.error_rows,
        "warning_rows": batch.warning_rows,
        "created": batch.created_count,
        "updated": batch.updated_count,
        "skipped": skipped,
        "failed": batch.total_rows if batch.status == Status.FAILED else 0,
    }


def list_import_history(
    *,
    actor: object,
    company_id: UUID | None = None,
    search: str = "",
    mode: str | None = None,
    status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = 1,
    page_size: int = 25,
) -> dict:
    if date_from and date_to and date_to < date_from:
        raise DomainError("End date cannot precede start date.")
    if mode is not None and mode not in EmployeeImportBatch.Mode.values:
        raise DomainError("Unknown import mode.")
    if status is not None and status not in Status.values:
        raise DomainError("Unknown batch status.")
    batches = history_batches(
        actor=actor,
        company_id=company_id,
        search=search,
        mode=mode,
        status=status,
        date_from=date_from,
        date_to=date_to,
    )
    count, items = _page(batches, page, page_size)
    return {
        "count": count,
        "page": page,
        "page_size": page_size,
        "results": [_summary(batch) for batch in items],
    }


def get_import_history(*, actor: object, batch_id: UUID, page: int = 1, page_size: int = 50) -> dict:
    batch, rows, code = history_detail(actor=actor, batch_id=batch_id)
    count, items = _page(rows, page, page_size)
    failure = None
    if batch.status == Status.FAILED:
        failure = {
            "code": code if code in FAILURES else "EXEC_FAILED",
            "message": FAILURES.get(code, "Import failed. No employee changes were committed."),
        }
    for item in items:
        if item["action"] not in EmployeeImportRow.Action.values:
            item["action"] = None
        if item["status"] not in EmployeeImportRow.Status.values:
            item["status"] = "unknown"
        if batch.status == Status.FAILED:
            item["status"] = "rolled_back"
        elif batch.status == Status.CANCELLED:
            item["status"] = "cancelled"
    return {
        "batch": _summary(batch),
        "failure": failure,
        "rows": {"count": count, "page": page, "page_size": page_size, "results": items},
    }
