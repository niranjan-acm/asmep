"""Validate template fields without database access or master resolution."""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime

from django.utils import timezone

from modules.hrms.services.employee_import_structure import EmployeeImportRowData
from modules.hrms.services.employee_import_template import HEADERS, REQUIRED

LIMITS = {
    "Employee Code": 32,
    "Reporting Manager Code": 32,
    "First Name": 100,
    "Middle Name": 100,
    "Last Name": 100,
}


@dataclass(frozen=True)
class EmployeeFieldError:
    row_number: int
    field: str
    code: str
    message: str


@dataclass
class EmployeeFieldResult:
    valid_rows: list[EmployeeImportRowData] = field(default_factory=list, repr=False)
    errors: list[EmployeeFieldError] = field(default_factory=list)


def _joining_date(value: object) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{2}-[0-9]{2}-[0-9]{4}", value):
        try:
            return datetime.strptime(value, "%d-%m-%Y").date()
        except ValueError:
            return None
    return None


def validate_employee_fields(rows: Iterable[EmployeeImportRowData]) -> EmployeeFieldResult:
    """Collect all field errors and return complete normalized rows for master lookup."""
    today = timezone.localdate()
    result = EmployeeFieldResult()
    for row in rows:
        values: dict[str, object] = {}
        before = len(result.errors)
        for key in HEADERS:
            value = row.values.get(key)
            if isinstance(value, str):
                value = value.strip()
            if value is None or value == "":
                if key in REQUIRED:
                    result.errors.append(EmployeeFieldError(row.row_number, key, "ROW_001", f"{key} is required."))
                values[key] = None
                continue

            if key == "Joining Date":
                value = _joining_date(value)
                if value is None:
                    result.errors.append(
                        EmployeeFieldError(row.row_number, key, "ROW_002", "Use an Excel date or DD-MM-YYYY.")
                    )
                elif value > today:
                    result.errors.append(
                        EmployeeFieldError(row.row_number, key, "ROW_002", "Joining date cannot be in the future.")
                    )
            elif not isinstance(value, str):
                result.errors.append(EmployeeFieldError(row.row_number, key, "ROW_002", "Enter a text value."))
            elif key in LIMITS and len(value) > LIMITS[key]:
                result.errors.append(
                    EmployeeFieldError(
                        row.row_number,
                        key,
                        "ROW_003",
                        f"Maximum {LIMITS[key]} characters allowed.",
                    )
                )
            values[key] = value
        if len(result.errors) == before:
            result.valid_rows.append(EmployeeImportRowData(row.row_number, values))
    return result
