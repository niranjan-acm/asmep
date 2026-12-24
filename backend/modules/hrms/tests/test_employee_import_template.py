"""Workbook checks using synthetic labels and no database fixtures."""

from io import BytesIO
from unittest.mock import patch
from uuid import uuid4

import pytest
from openpyxl import load_workbook

from modules.hrms.services.employee_import_template import (
    MASTERS,
    build_company_employee_import_template,
    build_employee_import_template,
)


def test_blank_template_layout_and_formats() -> None:
    book = load_workbook(BytesIO(build_employee_import_template({})))
    assert book.sheetnames == ["Instructions", "Employee Master", "Master Data"]
    assert book["Instructions"]["B2"].value == "1.0"
    sheet = book["Employee Master"]
    assert sheet.freeze_panes == "A2"
    assert sheet.auto_filter.ref == "A1:O1001"
    assert sheet["A1"].value == "Employee Code *"
    assert sheet["A1"].fill.fgColor.rgb == "FF010073"
    assert sheet["A2"].number_format == sheet["O1001"].number_format == "@"
    assert sheet["E2"].number_format == "DD-MM-YYYY"
    assert not sheet.data_validations.dataValidation
    assert all(value is None for row in sheet.iter_rows(min_row=2, values_only=True) for value in row)


def test_dropdowns_reference_only_supplied_labels() -> None:
    data = {"Company": ["001", "002"], "Department": ["=Example"]}
    book = load_workbook(BytesIO(build_employee_import_template(data)))
    master = book["Master Data"]
    assert master["A2"].value == "001"
    assert master["C2"].value == "=Example"
    assert master["C2"].data_type == "s"
    assert book.defined_names["List_Company"].attr_text == "'Master Data'!$A$2:$A$3"
    rules = book["Employee Master"].data_validations.dataValidation
    assert {str(rule.sqref): rule.formula1 for rule in rules} == {
        "F2:F1001": "=List_Company",
        "H2:H1001": "=List_Department",
    }
    assert all(rule.showErrorMessage for rule in rules)


@pytest.mark.parametrize("data", [{"Unknown": ["Example"]}, {"Company": [" "]}])
def test_invalid_master_labels(data: dict[str, list[str]]) -> None:
    with pytest.raises(ValueError):
        build_employee_import_template(data)


def test_company_template_uses_authorized_lists() -> None:
    actor, company_id = object(), uuid4()
    data = {label: [f"Example {label}"] for label in MASTERS}
    with patch(
        "modules.hrms.selectors.employee_import_selectors.employee_import_masters",
        return_value=data,
    ) as lookup:
        content = build_company_employee_import_template(actor=actor, company_id=company_id)
    lookup.assert_called_once_with(actor=actor, company_id=company_id)
    book = load_workbook(BytesIO(content))
    assert [cell.value for cell in book["Master Data"][2]] == [data[key][0] for key in MASTERS]
    assert len(book["Employee Master"].data_validations.dataValidation) == 9
