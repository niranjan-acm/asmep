"""Synthetic reporting graphs. No persistence or live employee data."""

from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.core.exceptions import PermissionDenied

from modules.hrms.selectors.employee_import_selectors import ReportingRecord
from modules.hrms.services import employee_import_managers as managers
from modules.hrms.services.employee_import_duplicates import Action, ImportDecision
from modules.hrms.services.employee_import_mapping import MappedEmployeeRow
from modules.hrms.services.employee_import_structure import EmployeeImportRowData


def _resolve(
    pairs: list[tuple[str, str | None]],
    records: dict[str, ReportingRecord] | None = None,
    *,
    rejected: str | None = None,
    terminal: str | None = None,
) -> managers.ManagerResult:
    records = records or {}
    actor = object()
    company = SimpleNamespace(pk=uuid4())
    rows = []
    decisions = []
    for number, (code, target) in enumerate(pairs, 2):
        row = EmployeeImportRowData(number, {"Employee Code": code, managers.MANAGER: target})
        rows.append(row)
        if code == rejected:
            continue
        refs = {"company": company}
        if code == terminal:
            refs["employee_status"] = SimpleNamespace(is_terminal=True)
        mapped = MappedEmployeeRow(row, refs)
        existing = records.get(code)
        action = Action.UPDATE if existing else Action.CREATE
        decisions.append(ImportDecision(mapped, action, existing.employee_id if existing else None))
    with patch.object(managers, "employee_reporting_records", return_value=records) as lookup:
        result = managers.resolve_employee_managers(
            actor=actor, company_id=company.pk, source_rows=rows, decisions=decisions
        )
    lookup.assert_called_once_with(actor=actor, company_id=company.pk)
    return result


def test_forward_reference_and_existing_manager() -> None:
    manager = uuid4()
    result = _resolve([("A", "002"), ("002", "001")], {"001": ReportingRecord(manager, None, True)})
    assert not result.errors
    assert result.valid_rows[0].manager_row == 3
    assert result.valid_rows[1].manager_id == manager


@pytest.mark.parametrize(
    ("target", "expected"),
    [("PRIVATE_MARKER", "MGR_001"), ("A", "MGR_002"), ("B", "MGR_004")],
)
def test_invalid_manager(target: str, expected: str) -> None:
    result = _resolve([("A", target)], {"B": ReportingRecord(uuid4(), None, False)})
    assert not result.valid_rows
    assert [error.code for error in result.errors] == [expected]
    assert "PRIVATE_MARKER" not in repr(result)


def test_terminal_status_in_upload() -> None:
    result = _resolve([("A", "B"), ("B", None)], terminal="B")
    assert [error.code for error in result.errors] == ["MGR_004"]


def test_rejected_manager_and_dependents() -> None:
    result = _resolve([("A", "B"), ("B", "C"), ("C", None)], rejected="C")
    assert [error.code for error in result.errors] == ["MGR_005", "MGR_005"]


def test_cycle_isolated_from_valid_rows() -> None:
    result = _resolve([("A", "B"), ("B", "C"), ("C", "A"), ("D", None)])
    assert [e.code for e in result.errors] == ["MGR_003"] * 3
    assert [r.decision.row.source.row_number for r in result.valid_rows] == [5]


def test_combined_cycle_and_blank_update() -> None:
    a, b = uuid4(), uuid4()
    records = {"A": ReportingRecord(a, None, True), "B": ReportingRecord(b, a, True)}
    result = _resolve([("A", "B"), ("B", None)], records)
    assert [e.code for e in result.errors] == ["MGR_003", "MGR_003"]
    unchanged = _resolve([("B", None)], records).valid_rows[0]
    assert unchanged.manager_id is None and unchanged.manager_row is None
    replaced = _resolve([("A", "B"), ("B", "C"), ("C", None)], records)
    assert not replaced.errors


def test_cycle_through_unsubmitted_manager() -> None:
    a = uuid4()
    records = {"A": ReportingRecord(a, None, True), "B": ReportingRecord(uuid4(), a, True)}
    result = _resolve([("A", "B")], records)
    assert [e.code for e in result.errors] == ["MGR_003"]


def test_long_chain_does_not_recurse() -> None:
    pairs = [(str(i), str(i + 1)) for i in range(999)]
    result = _resolve([*pairs, ("999", None)])
    assert len(result.valid_rows) == 1000


def test_access_denied() -> None:
    with (
        patch.object(managers, "employee_reporting_records", side_effect=PermissionDenied),
        pytest.raises(PermissionDenied),
    ):
        managers.resolve_employee_managers(actor=object(), company_id=uuid4(), source_rows=[], decisions=[])
