"""Resolve proposed reporting links after duplicate and mode checks, without writes."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from uuid import UUID

from modules.hrms.selectors.employee_import_selectors import employee_reporting_records
from modules.hrms.services.employee_import_duplicates import ImportDecision
from modules.hrms.services.employee_import_structure import EmployeeImportRowData
from modules.hrms.services.employee_import_validation import EmployeeFieldError

MANAGER = "Reporting Manager Code"
MESSAGES = {
    "MGR_001": "Manager is unavailable for this company.",
    "MGR_002": "An employee cannot report to themselves.",
    "MGR_003": "This reporting line contains a cycle.",
    "MGR_004": "The selected manager is inactive.",
    "MGR_005": "Resolve the manager's import row first.",
}


@dataclass(frozen=True)
class ManagerResolution:
    decision: ImportDecision = field(repr=False)
    # Neither identifier means leave the reporting field untouched.
    manager_id: UUID | None = field(default=None, repr=False)
    manager_row: int | None = None


@dataclass
class ManagerResult:
    valid_rows: list[ManagerResolution] = field(default_factory=list)
    errors: list[EmployeeFieldError] = field(default_factory=list)


def _check_paths(links: dict[str, str], errors: dict[str, str], imported: dict[str, ImportDecision]) -> None:
    """Walk each chain iteratively, including unchanged links and forward references."""
    done: set[str] = set()
    for start in imported:
        path: dict[str, int] = {}
        node = start
        while node not in done and node not in errors and node not in path:
            path[node] = len(path)
            if node not in links:
                break
            node = links[node]
        else:
            if node in path:
                for member in list(path)[path[node] :]:
                    errors[member] = "MGR_003"
            if node in errors:
                for member in path:
                    errors.setdefault(member, "MGR_005")
        done.update(path)


def resolve_employee_managers(
    *,
    actor: object,
    company_id: UUID,
    source_rows: Iterable[EmployeeImportRowData],
    decisions: Iterable[ImportDecision],
) -> ManagerResult:
    """Use all source codes to distinguish rejected rows from absent managers."""
    records = employee_reporting_records(actor=actor, company_id=company_id)
    by_id = {record.employee_id: code for code, record in records.items()}
    links = {
        code: by_id[record.manager_id]
        for code, record in records.items()
        if record.manager_id is not None and record.manager_id in by_id
    }
    submitted = {value.strip() for row in source_rows if isinstance(value := row.values.get("Employee Code"), str)}
    imported: dict[str, ImportDecision] = {}
    inactive = {code for code, record in records.items() if not record.eligible}
    for decision in decisions:
        row = decision.row
        code = row.source.values["Employee Code"]
        if (
            not isinstance(code, str)
            or code not in submitted
            or code in imported
            or row.references["company"].pk != company_id
            or decision.employee_id != (records[code].employee_id if code in records else None)
        ):
            raise ValueError("Employee batch has changed. Repeat validation.")
        imported[code] = decision
        status = row.references.get("employee_status")
        if status is not None and status.is_terminal:
            inactive.add(code)

    errors: dict[str, str] = {}
    resolved: dict[str, ManagerResolution] = {}
    for code, decision in imported.items():
        target = decision.row.source.values.get(MANAGER)
        if target is None or target == "":
            resolved[code] = ManagerResolution(decision)
        elif target == code:
            errors[code] = "MGR_002"
        elif not isinstance(target, str):
            errors[code] = "MGR_001"
        elif target in submitted and target not in imported:
            errors[code] = "MGR_005"
        elif target in inactive:
            errors[code] = "MGR_004"
        elif target in records:
            links[code] = target
            resolved[code] = ManagerResolution(decision, manager_id=records[target].employee_id)
        elif target in imported:
            links[code] = target
            number = imported[target].row.source.row_number
            resolved[code] = ManagerResolution(decision, manager_row=number)
        else:
            errors[code] = "MGR_001"

    _check_paths(links, errors, imported)
    result = ManagerResult()
    for code, decision in imported.items():
        if code in errors:
            reason = errors[code]
            number = decision.row.source.row_number
            result.errors.append(EmployeeFieldError(number, MANAGER, reason, MESSAGES[reason]))
        else:
            result.valid_rows.append(resolved[code])
    return result
