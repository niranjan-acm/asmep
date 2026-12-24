"""Exercise the full workbook pipeline with synthetic company and employee lookups."""

import json
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.core.exceptions import PermissionDenied
from openpyxl import load_workbook

from modules.hrms.selectors.employee_import_selectors import ReportingRecord
from modules.hrms.services import (
    employee_import_duplicates,
    employee_import_managers,
    employee_import_mapping,
)
from modules.hrms.services.employee_import_parser import ImportFileError
from modules.hrms.services.employee_import_preview import preview_employee_import
from modules.hrms.services.employee_import_template import HEADERS, build_employee_import_template


def _workbook(rows: dict[int, dict[str, object]]) -> bytes:
    template = build_employee_import_template({"Company": ["Demo"]})
    book = load_workbook(BytesIO(template))
    sheet = book["Employee Master"]
    for number, changes in rows.items():
        values = {
            "Employee Code": f"E{number}",
            "First Name": "PRIVATE_MARKER",
            "Last Name": "Example",
            "Joining Date": "29-02-2024",
            "Company": "Demo",
            **changes,
        }
        for key, value in values.items():
            sheet.cell(number, HEADERS.index(key) + 1).value = value
    output = BytesIO()
    book.save(output)
    book.close()
    return output.getvalue()


@pytest.fixture
def preview():
    company = SimpleNamespace(pk=uuid4())
    existing = uuid4()
    records = {"001": ReportingRecord(existing, None, True)}
    with (
        patch.object(
            employee_import_mapping,
            "employee_import_references",
            return_value={"Company": [("Demo", company)]},
        ),
        patch.object(employee_import_duplicates, "employee_import_matches", return_value={"001": existing}),
        patch.object(employee_import_managers, "employee_reporting_records", return_value=records),
    ):

        def run(rows, mode="create"):
            result = preview_employee_import(
                actor=object(),
                company_id=company.pk,
                mode=mode,
                filename="PRIVATE_MARKER.xlsx",
                content=_workbook(rows),
            )
            payload = json.dumps(result)
            assert "PRIVATE_MARKER" not in payload
            assert str(existing) not in payload and str(company.pk) not in payload
            return result

        yield run


def test_upsert_with_forward_reference(preview) -> None:
    result = preview(
        {
            2: {"Reporting Manager Code": "E9"},
            5: {"Employee Code": "001"},
            9: {},
        },
        "upsert",
    )
    assert result["can_confirm"] is True
    assert result["summary"] == {
        "total_rows": 3,
        "valid_rows": 3,
        "invalid_rows": 0,
        "proposed_creates": 2,
        "proposed_updates": 1,
        "skipped_rows": 0,
        "total_errors": 0,
        "total_warnings": 0,
    }
    assert [row["action"] for row in result["rows"]] == ["create", "update", "create"]
    assert result["errors"] == result["warnings"] == []


def test_errors_sorted_and_counted_by_distinct_row(preview) -> None:
    result = preview(
        {
            2: {"Reporting Manager Code": "X"},
            4: {"Department": "PRIVATE_MARKER [BAD]"},
            6: {"Employee Code": "X"},
            8: {"Employee Code": "X", "First Name": None, "Joining Date": "PRIVATE_MARKER"},
            10: {},
        }
    )
    assert result["can_confirm"] is False
    assert result["summary"]["invalid_rows"] == 4
    assert result["summary"]["total_errors"] == 6
    assert result["summary"]["valid_rows"] == result["summary"]["proposed_creates"] == 1
    assert [(e["row_number"], e["code"]) for e in result["errors"]] == [
        (2, "MGR_005"),
        (4, "MST_001"),
        (6, "DUP_001"),
        (8, "DUP_001"),
        (8, "ROW_001"),
        (8, "ROW_002"),
    ]
    assert all(row["action"] is None for row in result["rows"][:-1])


def test_missing_manager_blocks_confirmation(preview) -> None:
    result = preview({2: {"Reporting Manager Code": "E8"}})
    assert result["can_confirm"] is False
    assert result["rows"][0]["action"] is None
    assert [(e["row_number"], e["code"]) for e in result["errors"]] == [(2, "MGR_001")]


def test_validate_only_never_confirms(preview) -> None:
    result = preview({2: {}, 3: {"Employee Code": "001"}}, "validate")
    assert not result["can_confirm"]
    assert result["summary"]["skipped_rows"] == 2
    assert result["summary"]["proposed_updates"] == result["summary"]["proposed_creates"] == 0
    assert not result["errors"]


@pytest.mark.parametrize(
    ("mode", "code", "error"),
    [("create", "001", "DUP_003"), ("update", "NEW", "DUP_004")],
)
def test_mode_conflict_blocks_batch(preview, mode, code, error) -> None:
    result = preview({2: {"Employee Code": code}}, mode)
    assert result["errors"][0]["code"] == error
    assert not result["can_confirm"]
    assert result["summary"]["valid_rows"] == 0


def test_cycle_excluded_from_counts(preview) -> None:
    result = preview({2: {"Reporting Manager Code": "E3"}, 3: {"Reporting Manager Code": "E2"}})
    assert not result["can_confirm"]
    assert result["summary"]["proposed_creates"] == 0
    assert [error["code"] for error in result["errors"]] == ["MGR_003", "MGR_003"]


def test_invalid_workbook_stops_before_lookup(preview) -> None:
    with pytest.raises(ImportFileError) as caught:
        preview({})
    assert caught.value.code == "TPL_005"


def test_access_denial_propagates(preview) -> None:
    with (
        patch.object(employee_import_mapping, "employee_import_references", side_effect=PermissionDenied),
        pytest.raises(PermissionDenied),
    ):
        preview({2: {}})
