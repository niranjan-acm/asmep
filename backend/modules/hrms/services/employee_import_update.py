"""Apply the update portion of a locked, freshly confirmed employee import plan."""

from django.db import IntegrityError

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow
from modules.hrms.selectors.employee_import_selectors import locked_import_targets
from modules.hrms.services.employee_import_duplicates import ImportDecision
from modules.hrms.services.employee_service import update_employee


def _apply_updates(
    *,
    actor: object,
    batch: EmployeeImportBatch,
    updates: list[tuple[EmployeeImportRow, ImportDecision]],
) -> None:
    """Internal stage of confirm_and_apply_employees, sharing its locks and rollback."""
    codes = {str(item.row.source.values["Employee Code"]) for _, item in updates}
    targets = locked_import_targets(batch=batch, codes=codes)
    if len(targets) != len(updates):
        raise DomainError("Employee targets changed. Repeat validation.")

    changed = 0
    for row, decision in updates:
        target = targets[str(decision.row.source.values["Employee Code"])]
        references = decision.row.references
        if (
            target.pk != row.employee_id
            or target.company_id != batch.company_id
            or references["company"].pk != batch.company_id
            or target.updated_at > batch.confirmed_at
        ):
            raise DomainError("Employee changed. Repeat validation.")
        if target.profile_status in ("submitted", "approved"):
            raise DomainError("Return the profile for correction before editing.")

        values = decision.employee_values()
        if target.date_of_leaving and values["date_of_joining"] > target.date_of_leaving:
            raise DomainError("Joining date cannot follow the leaving date.")
        changes = {key: value for key, value in values.items() if getattr(target, key) != value}
        for key, reference in references.items():
            if key != "company" and getattr(target, f"{key}_id") != reference.pk:
                changes[key] = reference

        if changes:
            try:
                update_employee(actor=actor, employee=target, import_batch_id=batch.pk, **changes)
            except IntegrityError:
                raise DomainError("Employee update conflict. Repeat validation.") from None
            row.status = EmployeeImportRow.Status.IMPORTED
            changed += 1
        else:
            if decision.row.source.values.get("Reporting Manager Code"):
                # Defer the outcome until the manager-only change has been checked.
                continue
            row.status = EmployeeImportRow.Status.SKIPPED

        row.save(update_fields=["status", "updated_at"])
        record_audit(
            actor=actor,
            action="import_row_updated" if changes else "import_row_skipped",
            entity_type="hrms.EmployeeImportRow",
            entity_id=row.pk,
            changes={"batch_id": str(batch.pk), "row_number": row.row_number},
        )

    if changed:
        batch.updated_count = changed
        batch.save(update_fields=["updated_count", "updated_at"])
        record_audit(
            actor=actor,
            action="import_updated",
            entity_type="hrms.EmployeeImportBatch",
            entity_id=batch.pk,
            changes={"updated_count": changed},
        )
