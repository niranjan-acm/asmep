"""Master resolution with synthetic references and no database queries."""

from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.core.exceptions import PermissionDenied

from modules.hrms.services import employee_import_mapping as mapping
from modules.hrms.services.employee_import_structure import EmployeeImportRowData

LABELS = {
    "Company": "Example",
    "Branch": "Office [001]",
    "Department": "Engineering [ENG]",
    "Designation": "Engineer",
    "Location": "Main",
    "Grade": "Junior [G1]",
    "Employment Type": "Full Time [FT]",
    "Employee Status": "Active [ACT]",
    "Shift": "General",
}


@pytest.fixture
def lookup():
    records = {key: [(label, SimpleNamespace(pk=uuid4()))] for key, label in LABELS.items()}
    records["Location"][0][1].branch_id = records["Branch"][0][1].pk
    with patch.object(mapping, "employee_import_references", return_value=records) as fetch:
        yield fetch


def test_batch_resolves_all_links_once(lookup) -> None:
    actor = object()
    company_id = lookup.return_value["Company"][0][1].pk
    rows = [EmployeeImportRowData(n, dict(LABELS)) for n in (2, 9)]
    result = mapping.map_employee_masters(actor=actor, company_id=company_id, rows=rows)
    lookup.assert_called_once_with(actor=actor, company_id=company_id)
    assert not result.errors
    assert [item.source.row_number for item in result.valid_rows] == [2, 9]
    for key, attr in mapping.FIELDS.items():
        assert result.valid_rows[0].references[attr] is lookup.return_value[key][0][1]
    assert rows[0].values == LABELS


def test_blank_links_are_omitted(lookup) -> None:
    row = EmployeeImportRowData(4, {"Company": "Example", "Shift": None})
    result = mapping.map_employee_masters(actor=object(), company_id=uuid4(), rows=[row])
    assert set(result.valid_rows[0].references) == {"company"}


@pytest.mark.parametrize(
    ("key", "value", "code"),
    [
        ("Company", "PRIVATE_MARKER", "MST_003"),
        ("Company", None, "MST_003"),
        ("Department", "PRIVATE_MARKER [ENG]", "MST_001"),
        ("Shift", "PRIVATE_MARKER", "MST_001"),
        ("Branch", "Office", "MST_005"),
        ("Grade", "Junior []", "MST_005"),
    ],
)
def test_rejects_unavailable_or_malformed_labels(lookup, key, value, code) -> None:
    row = EmployeeImportRowData(8, {**LABELS, key: value})
    result = mapping.map_employee_masters(actor=object(), company_id=uuid4(), rows=[row])
    assert not result.valid_rows
    assert [(e.row_number, e.field, e.code) for e in result.errors] == [(8, key, code)]
    assert "PRIVATE_MARKER" not in repr(result)


def test_ambiguity_and_branch_mismatch(lookup) -> None:
    lookup.return_value["Shift"].append(("General", SimpleNamespace(pk=uuid4())))
    lookup.return_value["Location"][0][1].branch_id = uuid4()
    rows = [EmployeeImportRowData(6, dict(LABELS)), EmployeeImportRowData(7, {"Company": "Example"})]
    result = mapping.map_employee_masters(actor=object(), company_id=uuid4(), rows=rows)
    assert [item.source.row_number for item in result.valid_rows] == [7]
    assert {(e.field, e.code) for e in result.errors} == {("Shift", "MST_002"), ("Location", "MST_004")}


def test_company_wide_location(lookup) -> None:
    lookup.return_value["Location"][0][1].branch_id = None
    row = EmployeeImportRowData(5, dict(LABELS))
    result = mapping.map_employee_masters(actor=object(), company_id=uuid4(), rows=[row])
    assert not result.errors


def test_access_denial_propagates(lookup) -> None:
    lookup.side_effect = PermissionDenied
    with pytest.raises(PermissionDenied):
        mapping.map_employee_masters(actor=object(), company_id=uuid4(), rows=[])
