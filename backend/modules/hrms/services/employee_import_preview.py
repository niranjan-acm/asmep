"""Build a sanitized employee import preview without persisting any batch or row."""

from collections import Counter
from dataclasses import asdict
from uuid import UUID

from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow
from modules.hrms.services.employee_import_duplicates import plan_employee_import
from modules.hrms.services.employee_import_managers import resolve_employee_managers
from modules.hrms.services.employee_import_mapping import map_employee_masters
from modules.hrms.services.employee_import_structure import validate_employee_import_structure
from modules.hrms.services.employee_import_validation import validate_employee_fields


def preview_employee_import(
    *, actor: object, company_id: UUID, mode: str, filename: str, content: bytes
) -> dict[str, object]:
    """Return row numbers and proposed actions only. File and access errors propagate."""
    if mode not in EmployeeImportBatch.Mode.values:
        raise ValueError("Unsupported employee import mode.")

    source = validate_employee_import_structure(filename=filename, content=content)
    fields = validate_employee_fields(source)
    mapped = map_employee_masters(actor=actor, company_id=company_id, rows=fields.valid_rows)
    planned = plan_employee_import(
        actor=actor,
        company_id=company_id,
        mode=mode,
        source_rows=source,
        mapped_rows=mapped.valid_rows,
    )
    managers = resolve_employee_managers(
        actor=actor, company_id=company_id, source_rows=source, decisions=planned.decisions
    )

    errors = sorted(
        [*fields.errors, *mapped.errors, *planned.errors, *managers.errors],
        key=lambda error: (error.row_number, error.field, error.code),
    )
    invalid = {error.row_number for error in errors}
    actions = {item.decision.row.source.row_number: item.decision.action.value for item in managers.valid_rows}
    numbers = {row.row_number for row in source}
    if invalid.intersection(actions) or invalid.union(actions) != numbers:
        raise ValueError("Incomplete employee validation. Repeat the preview.")

    counts = Counter(actions.values())
    action = EmployeeImportRow.Action
    # Readiness is a validation result. The write endpoint must authorize and revalidate.
    can_confirm = (
        bool(actions)
        and not errors
        and mode != EmployeeImportBatch.Mode.VALIDATE
        and counts[action.CREATE] + counts[action.UPDATE] == len(source)
    )
    return {
        "mode": mode,
        "can_confirm": can_confirm,
        "summary": {
            "total_rows": len(source),
            "valid_rows": len(actions),
            "invalid_rows": len(invalid),
            "proposed_creates": counts[action.CREATE],
            "proposed_updates": counts[action.UPDATE],
            "skipped_rows": counts[action.SKIP],
            "total_errors": len(errors),
            "total_warnings": 0,
        },
        "rows": [
            {
                "row_number": row.row_number,
                "status": "invalid" if row.row_number in invalid else "valid",
                "action": actions.get(row.row_number),
            }
            for row in source
        ],
        "errors": [asdict(error) for error in errors],
        "warnings": [],
    }
