"""Plan employee import actions without writing employee or batch records."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from uuid import UUID

from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow
from modules.hrms.selectors.employee_import_selectors import employee_import_matches
from modules.hrms.services.employee_import_mapping import MappedEmployeeRow
from modules.hrms.services.employee_import_structure import EmployeeImportRowData
from modules.hrms.services.employee_import_validation import EmployeeFieldError

Mode = EmployeeImportBatch.Mode
Action = EmployeeImportRow.Action


@dataclass(frozen=True)
class ImportDecision:
    row: MappedEmployeeRow = field(repr=False)
    action: Action
    employee_id: UUID | None = field(repr=False)

    def employee_values(self) -> dict[str, object]:
        """Omit blanks. Manager and master fields are handled separately."""
        keys = {
            "First Name": "first_name",
            "Middle Name": "middle_name",
            "Last Name": "last_name",
            "Joining Date": "date_of_joining",
        }
        values = self.row.source.values
        return {attr: values[key] for key, attr in keys.items() if values.get(key) not in (None, "")}


@dataclass
class ImportDecisions:
    decisions: list[ImportDecision] = field(default_factory=list)
    errors: list[EmployeeFieldError] = field(default_factory=list)


def plan_employee_import(
    *,
    actor: object,
    company_id: UUID,
    mode: str,
    source_rows: Iterable[EmployeeImportRowData],
    mapped_rows: Iterable[MappedEmployeeRow],
) -> ImportDecisions:
    """Count the original sheet, including rows rejected by field or master validation."""
    if mode not in Mode.values:
        raise ValueError("Unsupported employee import mode.")
    codes = {}
    for source in source_rows:
        value = source.values.get("Employee Code")
        if isinstance(value, str) and value.strip():
            codes[source.row_number] = value.strip()

    counts = Counter(codes.values())
    result = ImportDecisions()
    for number, code in codes.items():
        if counts[code] > 1:
            result.errors.append(EmployeeFieldError(number, "Employee Code", "DUP_001", "Duplicate code in workbook."))

    candidates: dict[str, MappedEmployeeRow] = {}
    for row in mapped_rows:
        code = row.source.values.get("Employee Code")
        if (
            not isinstance(code, str)
            or codes.get(row.source.row_number) != code
            or row.references["company"].pk != company_id
            or code in candidates
        ):
            raise ValueError("Mapped row does not match the import batch.")
        if counts[code] == 1:
            candidates[code] = row

    matches = employee_import_matches(actor=actor, company_id=company_id, codes=set(candidates))
    for code, row in candidates.items():
        employee_id = matches.get(code)
        if code in matches and employee_id is None:
            reason = ("DUP_002", "Code is unavailable for this company.")
        elif mode == Mode.CREATE and employee_id is not None:
            reason = ("DUP_003", "Employee already exists.")
        elif mode == Mode.UPDATE and employee_id is None:
            reason = ("DUP_004", "No matching employee for update.")
        else:
            action = Action.UPDATE if employee_id is not None else Action.CREATE
            if mode == Mode.VALIDATE:
                action = Action.SKIP
            result.decisions.append(ImportDecision(row, action, employee_id))
            continue
        result.errors.append(EmployeeFieldError(row.source.row_number, "Employee Code", *reason))
    result.errors.sort(key=lambda error: error.row_number)
    return result
