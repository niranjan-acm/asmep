"""Resolve validated employee rows against one authorized batch of master records."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from uuid import UUID

from django.db.models import Model

from modules.hrms.selectors.employee_import_selectors import employee_import_references
from modules.hrms.services.employee_import_structure import EmployeeImportRowData
from modules.hrms.services.employee_import_validation import EmployeeFieldError

FIELDS = {
    "Company": "company",
    "Branch": "branch",
    "Department": "department",
    "Designation": "designation",
    "Location": "location",
    "Grade": "grade",
    "Employment Type": "employment_type_master",
    "Employee Status": "employee_status",
    "Shift": "shift",
}
CODED = {"Branch", "Department", "Grade", "Employment Type", "Employee Status"}
MESSAGES = {
    "MST_001": "Select an active reference from the current template.",
    "MST_002": "This label matches multiple records. Ask HR to resolve it.",
    "MST_003": "Company must match the selected import company.",
    "MST_004": "Location does not belong to the selected branch.",
    "MST_005": "Use the full dropdown label including the code in brackets.",
}


@dataclass(frozen=True)
class MappedEmployeeRow:
    source: EmployeeImportRowData = field(repr=False)
    references: dict[str, Model] = field(repr=False)


@dataclass
class EmployeeMappingResult:
    valid_rows: list[MappedEmployeeRow] = field(default_factory=list, repr=False)
    errors: list[EmployeeFieldError] = field(default_factory=list)


def _has_code(label: str) -> bool:
    name, _, suffix = label.rpartition(" [")
    return bool(name.strip() and suffix.endswith("]") and suffix[:-1].strip())


def map_employee_masters(
    *, actor: object, company_id: UUID, rows: Iterable[EmployeeImportRowData]
) -> EmployeeMappingResult:
    """Resolve field-validated rows. Omit blank links so updates preserve existing values."""
    references = employee_import_references(actor=actor, company_id=company_id)
    index: dict[tuple[str, str], list[Model]] = {}
    for key, records in references.items():
        for label, record in records:
            index.setdefault((key, label.strip()), []).append(record)

    result = EmployeeMappingResult()
    for row in rows:
        before = len(result.errors)
        resolved: dict[str, Model] = {}
        for key, attr in FIELDS.items():
            value = row.values.get(key)
            if key != "Company" and (value is None or value == ""):
                continue
            label = value.strip() if isinstance(value, str) else ""
            matches = index.get((key, label), [])
            if len(matches) > 1:
                code = "MST_002"
            elif matches and label:
                resolved[attr] = matches[0]
                continue
            elif key == "Company":
                code = "MST_003"
            elif key in CODED and not _has_code(label):
                code = "MST_005"
            else:
                code = "MST_001"
            result.errors.append(EmployeeFieldError(row.row_number, key, code, MESSAGES[code]))

        branch = resolved.get("branch")
        location = resolved.get("location")
        if branch is not None and location is not None and location.branch_id not in (None, branch.pk):
            result.errors.append(EmployeeFieldError(row.row_number, "Location", "MST_004", MESSAGES["MST_004"]))
        if len(result.errors) == before:
            result.valid_rows.append(MappedEmployeeRow(row, resolved))
    return result
