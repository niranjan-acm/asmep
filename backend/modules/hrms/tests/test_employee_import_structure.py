"""Synthetic workbooks exercised through the upload parser."""

from io import BytesIO

import pytest
from openpyxl import load_workbook
from openpyxl.workbook.workbook import Workbook

from modules.hrms.services.employee_import_parser import ImportFileError
from modules.hrms.services.employee_import_structure import (
    EmployeeImportRowData,
    validate_employee_import_structure,
)
from modules.hrms.services.employee_import_template import (
    ENTRY_ROWS,
    HEADERS,
    build_employee_import_template,
)


@pytest.fixture
def template() -> Workbook:
    data = build_employee_import_template({"Company": ["Example"]})
    book = load_workbook(BytesIO(data))
    book["Employee Master"]["A2"] = "0007"
    return book


def _validate(book: Workbook) -> list[EmployeeImportRowData]:
    output = BytesIO()
    book.save(output)
    return validate_employee_import_structure(filename="test.xlsx", content=output.getvalue())


def _reject(book: Workbook, code: str) -> None:
    with pytest.raises(ImportFileError) as error:
        _validate(book)
    assert error.value.code == code
    assert "PRIVATE_MARKER" not in str(error.value)


def test_sparse_rows_preserve_codes_and_coordinates(template: Workbook) -> None:
    sheet = template["Employee Master"]
    sheet["A3"] = "  "
    sheet["O8"] = "0007"
    sheet["B8"] = "Example"
    rows = _validate(template)
    assert [row.row_number for row in rows] == [2, 8]
    assert tuple(rows[0].values) == HEADERS
    assert rows[0].values["Employee Code"] == "0007"
    assert rows[0].values["Reporting Manager Code"] is None
    assert rows[1].values["Reporting Manager Code"] == "0007"


@pytest.mark.parametrize("version", [None, "2.0", 1])
def test_invalid_version(template: Workbook, version: object) -> None:
    template["Instructions"]["B2"] = version
    _reject(template, "TPL_001")


@pytest.mark.parametrize("name", ["Employee Master", "Instructions", "Master Data"])
def test_missing_sheet(template: Workbook, name: str) -> None:
    template[name].title = "Renamed"
    _reject(template, "TPL_002")


def test_extra_hidden_sheet(template: Workbook) -> None:
    template.create_sheet("Unexpected").sheet_state = "hidden"
    _reject(template, "TPL_002")


@pytest.mark.parametrize(
    ("sheet", "address", "value"),
    [
        ("Employee Master", "A1", None),
        ("Employee Master", "B1", "Employee Code *"),
        ("Employee Master", "P1", "Extra"),
        ("Employee Master", "P7", "PRIVATE_MARKER"),
        ("Master Data", "A1", "Unexpected"),
        ("Instructions", "B1", None),
    ],
)
def test_invalid_columns(template: Workbook, sheet: str, address: str, value: object) -> None:
    template[sheet][address] = value
    _reject(template, "TPL_003")


def test_reordered_columns(template: Workbook) -> None:
    sheet = template["Employee Master"]
    sheet["A1"], sheet["B1"] = sheet["B1"].value, sheet["A1"].value
    _reject(template, "TPL_003")


def test_empty_formatted_template(template: Workbook) -> None:
    template["Employee Master"]["A2"] = None
    _reject(template, "TPL_005")


def test_row_limit_counts_only_populated_rows(template: Workbook) -> None:
    sheet = template["Employee Master"]
    for number in range(3, ENTRY_ROWS + 2):
        sheet.cell(number, 1, f"E{number}")
    assert len(_validate(template)) == ENTRY_ROWS
    sheet.cell(ENTRY_ROWS + 2, 1, "Overflow")
    _reject(template, "TPL_004")
