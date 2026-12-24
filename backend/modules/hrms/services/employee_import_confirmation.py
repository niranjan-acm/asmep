"""Claim a previously reviewed batch. Employee execution belongs in the caller's transaction."""

from uuid import UUID

from django.db import transaction
from django.utils import timezone

from kernel.common.exceptions import DomainError
from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow
from modules.hrms.selectors.employee_import_selectors import locked_preview_rows, owned_import_batch
from modules.hrms.services.employee_import_batch import _audit, _check_mode, _digest, _snapshot
from modules.hrms.services.employee_import_preview import preview_employee_import
from modules.hrms.services.employee_import_template import TEMPLATE_VERSION


@transaction.atomic
def confirm_import_batch(
    *,
    actor: object,
    company_id: UUID,
    batch_id: UUID,
    mode: str,
    confirmed: bool,
    filename: str,
    content: bytes,
) -> EmployeeImportBatch:
    """Only the first successful caller can transition READY to PROCESSING."""
    if confirmed is not True:
        raise DomainError("Explicit confirmation is required.")
    batch = owned_import_batch(actor=actor, company_id=company_id, batch_id=batch_id, for_update=True)
    _check_mode(actor, batch.import_mode)
    if (
        batch.status != EmployeeImportBatch.Status.READY
        or batch.confirmed_at is not None
        or batch.import_mode == EmployeeImportBatch.Mode.VALIDATE
        or mode != batch.import_mode
    ):
        raise DomainError("Batch is not eligible for confirmation.")
    if batch.template_version != TEMPLATE_VERSION or _digest(content) != batch.file_digest:
        raise DomainError("Workbook or template changed. Start a new batch.")

    saved = locked_preview_rows(batch=batch)
    if (
        not saved
        or len(saved) != batch.total_rows
        or any(row.status != EmployeeImportRow.Status.VALID for row in saved)
    ):
        raise DomainError("Missing or invalid preview rows. Start a new batch.")
    try:
        preview = preview_employee_import(
            actor=actor, company_id=company_id, mode=mode, filename=filename, content=content
        )
        if not preview["can_confirm"] or preview["errors"]:
            raise DomainError("Validation failed. Start a new batch.")
        fresh = _snapshot(batch=batch, filename=filename, content=content, preview=preview)
    except ValueError:
        raise DomainError("Workbook validation changed. Start a new batch.") from None

    def identity(row: EmployeeImportRow) -> tuple:
        return row.sheet_name, row.row_number, row.action, row.employee_id

    if list(map(identity, saved)) != list(map(identity, fresh)):
        raise DomainError("Employee actions or targets changed. Start a new batch.")

    batch.confirmed_at = timezone.now()
    batch.status = EmployeeImportBatch.Status.PROCESSING
    batch.save(update_fields=["confirmed_at", "status", "updated_at"])
    _audit(batch, actor)
    return batch
