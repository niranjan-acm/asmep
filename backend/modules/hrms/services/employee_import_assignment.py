"""Apply confirmed reporting links after all employee IDs exist."""

from graphlib import CycleError, TopologicalSorter
from uuid import UUID

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow
from modules.hrms.selectors.employee_import_selectors import (
    employee_reporting_records,
    locked_reporting_employees,
)
from modules.hrms.services.employee_import_managers import MANAGER, ManagerResolution
from modules.hrms.services.employee_service import update_employee


def _assignment_order(*, current: dict[UUID, UUID | None], proposed: dict[UUID, UUID]) -> list[UUID]:
    """Visit managers before reports, including unchanged intermediate links."""
    graph = TopologicalSorter()
    seen: set[UUID] = set()
    for employee_id in proposed:
        node = employee_id
        while node is not None and node not in seen:
            if node not in current:
                raise DomainError("Reporting chain is unavailable for this company.")
            seen.add(node)
            parent = proposed.get(node, current[node])
            if parent is None:
                graph.add(node)
            else:
                graph.add(node, parent)
            node = parent
    try:
        return list(graph.static_order())
    except CycleError:
        raise DomainError("Reporting hierarchy contains a cycle.") from None


def _assign_managers(
    *,
    actor: object,
    batch: EmployeeImportBatch,
    plan: list[tuple[EmployeeImportRow, ManagerResolution]],
) -> None:
    """Run inside the confirmation transaction. Blank cells preserve existing links."""
    if not any(item.decision.row.source.values.get(MANAGER) for _, item in plan):
        return
    records = employee_reporting_records(actor=actor, company_id=batch.company_id)
    current = {record.employee_id: record.manager_id for record in records.values()}
    row_ids = {row.row_number: row.employee_id for row, _ in plan}
    proposed: dict[UUID, UUID] = {}
    rows: dict[UUID, EmployeeImportRow] = {}
    for row, item in plan:
        values = item.decision.row.source.values
        code = values.get(MANAGER)
        if not code:
            continue
        target = records.get(code)
        employee = records.get(values["Employee Code"])
        expected = item.manager_id
        if item.manager_row is not None:
            expected = row_ids.get(item.manager_row)
        if (
            not employee
            or employee.employee_id != row.employee_id
            or not target
            or target.employee_id != expected
            or not target.eligible
            or row.employee_id == expected
        ):
            raise DomainError("Reporting manager changed. Repeat validation.")
        proposed[row.employee_id] = target.employee_id
        rows[row.employee_id] = row

    order = _assignment_order(current=current, proposed=proposed)
    locked = locked_reporting_employees(batch=batch, ids=set(order))
    expected_codes = {record.employee_id: code for code, record in records.items()}
    if any(
        key not in locked
        or locked[key].reports_to_id != current[key]
        or locked[key].employee_code != expected_codes[key]
        for key in order
    ):
        raise DomainError("Reporting hierarchy changed. Repeat validation.")

    additional = 0
    for key in order:
        if key not in proposed:
            continue
        row = rows[key]
        employee = locked[key]
        manager = locked[proposed[key]]
        if manager.status in ("resigned", "terminated") or (
            manager.employee_status_id and manager.employee_status.is_terminal
        ):
            raise DomainError("Reporting manager is no longer eligible.")
        changed = employee.reports_to_id != manager.pk
        if changed:
            update_employee(actor=actor, employee=employee, reports_to=manager, import_batch_id=batch.pk)
        # Rows already imported in the first pass have already been counted and audited.
        if row.status == EmployeeImportRow.Status.VALID:
            row.status = EmployeeImportRow.Status.IMPORTED if changed else EmployeeImportRow.Status.SKIPPED
            additional += int(changed)
            row.save(update_fields=["status", "updated_at"])
            record_audit(
                actor=actor,
                action="import_row_updated" if changed else "import_row_skipped",
                entity_type="hrms.EmployeeImportRow",
                entity_id=row.pk,
                changes={"batch_id": str(batch.pk), "row_number": row.row_number},
            )
    if additional:
        batch.updated_count += additional
        batch.save(update_fields=["updated_count", "updated_at"])
        record_audit(
            actor=actor,
            action="import_updated",
            entity_type="hrms.EmployeeImportBatch",
            entity_id=batch.pk,
            changes={"updated_count": batch.updated_count},
        )
