"""Confirm and apply employee changes in a single transaction."""

from uuid import UUID

from django.db import IntegrityError, transaction

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models.employee import Employee
from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow
from modules.hrms.selectors.employee_import_selectors import locked_preview_rows
from modules.hrms.services.employee_import_assignment import _assign_managers
from modules.hrms.services.employee_import_confirmation import confirm_import_batch
from modules.hrms.services.employee_import_duplicates import plan_employee_import
from modules.hrms.services.employee_import_managers import (
    ManagerResolution,
    resolve_employee_managers,
)
from modules.hrms.services.employee_import_mapping import map_employee_masters
from modules.hrms.services.employee_import_structure import validate_employee_import_structure
from modules.hrms.services.employee_import_update import _apply_updates
from modules.hrms.services.employee_import_validation import validate_employee_fields
from modules.hrms.services.employee_service import create_employee


def _employee_plan(
    *, actor: object, batch: EmployeeImportBatch, filename: str, content: bytes
) -> list[tuple[EmployeeImportRow, ManagerResolution]]:
    """Rebuild trusted field values and links from the confirmed bytes, never from client JSON."""
    source = validate_employee_import_structure(filename=filename, content=content)
    fields = validate_employee_fields(source)
    mapped = map_employee_masters(actor=actor, company_id=batch.company_id, rows=fields.valid_rows)
    planned = plan_employee_import(
        actor=actor,
        company_id=batch.company_id,
        mode=batch.import_mode,
        source_rows=source,
        mapped_rows=mapped.valid_rows,
    )
    managers = resolve_employee_managers(
        actor=actor, company_id=batch.company_id, source_rows=source, decisions=planned.decisions
    )
    if fields.errors or mapped.errors or planned.errors or managers.errors:
        raise DomainError("Employee data changed. Repeat import validation.")

    decisions = {item.decision.row.source.row_number: item for item in managers.valid_rows}
    saved = locked_preview_rows(batch=batch)
    if not saved or len(saved) != batch.total_rows or len(decisions) != len(saved):
        raise DomainError("Incomplete import plan.")
    plan = []
    for row in saved:
        resolution = decisions.get(row.row_number)
        if (
            resolution is None
            or row.sheet_name != "Employee Master"
            or row.status != EmployeeImportRow.Status.VALID
            or row.action != resolution.decision.action
            or row.employee_id != resolution.decision.employee_id
        ):
            raise DomainError("Import row changed. Repeat validation.")
        plan.append((row, resolution))
    return plan


@transaction.atomic
def confirm_and_create_employees(
    *,
    actor: object,
    company_id: UUID,
    batch_id: UUID,
    mode: str,
    confirmed: bool,
    filename: str,
    content: bytes,
) -> EmployeeImportBatch:
    """Retain the create and upsert entry point."""
    if mode not in (EmployeeImportBatch.Mode.CREATE, EmployeeImportBatch.Mode.UPSERT):
        raise DomainError("Employee creation requires create or upsert mode.")
    return confirm_and_apply_employees(
        actor=actor,
        company_id=company_id,
        batch_id=batch_id,
        mode=mode,
        confirmed=confirmed,
        filename=filename,
        content=content,
    )


@transaction.atomic
def confirm_and_apply_employees(
    *,
    actor: object,
    company_id: UUID,
    batch_id: UUID,
    mode: str,
    confirmed: bool,
    filename: str,
    content: bytes,
) -> EmployeeImportBatch:
    """Apply both passes atomically, leaving final completion to the batch coordinator."""
    if mode not in ("create", "update", "upsert"):
        raise DomainError("Select a writable import mode.")
    batch = confirm_import_batch(
        actor=actor,
        company_id=company_id,
        batch_id=batch_id,
        mode=mode,
        confirmed=confirmed,
        filename=filename,
        content=content,
    )
    return _apply_confirmed_employees(actor=actor, batch=batch, filename=filename, content=content)


def _apply_confirmed_employees(
    *, actor: object, batch: EmployeeImportBatch, filename: str, content: bytes
) -> EmployeeImportBatch:
    """Internal write stage. The caller owns the confirmed batch lock and transaction."""
    mode = batch.import_mode
    if (
        mode not in ("create", "update", "upsert")
        or batch.status != EmployeeImportBatch.Status.PROCESSING
        or batch.confirmed_at is None
        or batch.created_count
        or batch.updated_count
    ):
        raise DomainError("Batch is not eligible for employee changes.")
    try:
        plan = _employee_plan(actor=actor, batch=batch, filename=filename, content=content)
    except ValueError:
        raise DomainError("Import data changed. Repeat validation.") from None

    creates = [(row, item.decision) for row, item in plan if row.action == "create"]
    updates = [(row, item.decision) for row, item in plan if row.action == "update"]
    if len(creates) + len(updates) != len(plan) or (creates and mode == "update") or (updates and mode == "create"):
        raise DomainError("Import actions do not match the selected mode.")
    for row, decision in creates:
        try:
            employee = create_employee(
                actor=actor,
                import_batch_id=batch.pk,
                employee_code=decision.row.source.values["Employee Code"],
                profile_status=Employee.ProfileState.DRAFT,
                **decision.employee_values(),
                **decision.row.references,
            )
        except IntegrityError:
            raise DomainError("Employee creation conflict. Repeat validation.") from None
        row.employee = employee
        row.status = EmployeeImportRow.Status.IMPORTED
        row.save(update_fields=["employee", "status", "updated_at"])
        record_audit(
            actor=actor,
            action="import_row_created",
            entity_type="hrms.EmployeeImportRow",
            entity_id=row.pk,
            changes={"batch_id": str(batch.pk), "row_number": row.row_number},
        )

    if creates:
        batch.created_count = len(creates)
        batch.save(update_fields=["created_count", "updated_at"])
        record_audit(
            actor=actor,
            action="import_created",
            entity_type="hrms.EmployeeImportBatch",
            entity_id=batch.pk,
            changes={"created_count": batch.created_count},
        )
    if updates:
        _apply_updates(actor=actor, batch=batch, updates=updates)
    _assign_managers(actor=actor, batch=batch, plan=plan)
    return batch
