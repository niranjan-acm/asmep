"""Synthetic employee field checks without database fixtures."""

from datetime import date, datetime

import pytest

from modules.hrms.services.employee_import_structure import EmployeeImportRowData
from modules.hrms.services.employee_import_template import HEADERS, MASTERS, REQUIRED
from modules.hrms.services.employee_import_validation import validate_employee_fields


def _row(number: int = 7) -> EmployeeImportRowData:
    return EmployeeImportRowData(
        number,
        {
            "Employee Code": " 0007 ",
            "First Name": " Sample ",
            "Last Name": " Example ",
            "Company": " Demo ",
            "Joining Date": " 29-02-2024 ",
            "Reporting Manager Code": " 0010 ",
        },
    )


def test_normalizes_without_mutating_source() -> None:
    row = _row()
    row.values["Branch"] = " Office [001] "
    row.values["Middle Name"] = "  "
    result = validate_employee_fields([row])
    assert not result.errors
    (normalized,) = result.valid_rows
    assert normalized.row_number == 7
    assert tuple(normalized.values) == HEADERS
    assert normalized.values["Employee Code"] == "0007"
    assert normalized.values["Reporting Manager Code"] == "0010"
    assert normalized.values["First Name"] == "Sample"
    assert normalized.values["Middle Name"] is None
    assert normalized.values["Branch"] == "Office [001]"
    assert normalized.values["Joining Date"] == date(2024, 2, 29)
    assert row.values["Employee Code"] == " 0007 "


@pytest.mark.parametrize("key", sorted(REQUIRED))
@pytest.mark.parametrize("blank", [None, "  "])
def test_required_fields(key: str, blank: object) -> None:
    row = _row()
    row.values[key] = blank
    result = validate_employee_fields([row])
    assert not result.valid_rows
    assert [(e.field, e.code) for e in result.errors] == [(key, "ROW_001")]


@pytest.mark.parametrize(
    ("key", "limit"),
    [
        ("Employee Code", 32),
        ("Reporting Manager Code", 32),
        ("First Name", 100),
        ("Middle Name", 100),
        ("Last Name", 100),
    ],
)
def test_text_limits_after_trimming(key: str, limit: int) -> None:
    row = _row()
    row.values[key] = " " + "A" * limit + " "
    assert not validate_employee_fields([row]).errors
    row.values[key] = "A" * (limit + 1)
    result = validate_employee_fields([row])
    assert [(e.field, e.code) for e in result.errors] == [(key, "ROW_003")]


@pytest.mark.parametrize("key", [*MASTERS, "Employee Code", "Reporting Manager Code", "First Name"])
def test_numeric_values_are_not_stringified(key: str) -> None:
    row = _row()
    row.values[key] = 0
    result = validate_employee_fields([row])
    assert [(e.field, e.code) for e in result.errors] == [(key, "ROW_002")]


@pytest.mark.parametrize("value", [date(2024, 2, 29), datetime(2024, 2, 29)])
def test_native_excel_dates(value: date) -> None:
    row = _row()
    row.values["Joining Date"] = value
    result = validate_employee_fields([row])
    assert result.valid_rows[0].values["Joining Date"] == date(2024, 2, 29)


@pytest.mark.parametrize("value", ["29-02-2023", "1-02-2024", "2024-02-29", 45000, False])
def test_invalid_dates(value: object) -> None:
    row = _row()
    row.values["Joining Date"] = value
    result = validate_employee_fields([row])
    assert [(e.field, e.code) for e in result.errors] == [("Joining Date", "ROW_002")]


def test_collects_errors_without_disclosing_values() -> None:
    bad = _row(12)
    bad.values["Employee Code"] = "PRIVATE_MARKER" * 4
    bad.values["Joining Date"] = "PRIVATE_MARKER"
    bad.values["Company"] = None
    result = validate_employee_fields([_row(5), bad, _row(18)])
    assert [row.row_number for row in result.valid_rows] == [5, 18]
    assert [(e.row_number, e.field) for e in result.errors] == [
        (12, "Employee Code"),
        (12, "Joining Date"),
        (12, "Company"),
    ]
    assert "PRIVATE_MARKER" not in repr(result)
