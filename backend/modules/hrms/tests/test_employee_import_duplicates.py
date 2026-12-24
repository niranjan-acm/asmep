"""Synthetic batch planning with a mocked tenant lookup."""

from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest

from modules.hrms.services import employee_import_duplicates as duplicates
from modules.hrms.services.employee_import_mapping import MappedEmployeeRow
from modules.hrms.services.employee_import_structure import EmployeeImportRowData


def _plan(mode, codes, matches, excluded=()):
    actor, company = object(), uuid4()
    source = [EmployeeImportRowData(i, {"Employee Code": code, "Middle Name": None}) for i, code in enumerate(codes, 2)]
    mapped = [
        MappedEmployeeRow(row, {"company": SimpleNamespace(pk=company)})
        for row in source
        if row.row_number not in excluded
    ]
    with patch.object(duplicates, "employee_import_matches", return_value=matches) as lookup:
        result = duplicates.plan_employee_import(
            actor=actor, company_id=company, mode=mode, source_rows=source, mapped_rows=mapped
        )
    lookup.assert_called_once()
    return result, lookup.call_args.kwargs["codes"]


@pytest.mark.parametrize(
    ("mode", "existing", "expected"),
    [
        ("create", False, "create"),
        ("create", True, "DUP_003"),
        ("update", False, "DUP_004"),
        ("update", True, "update"),
        ("upsert", False, "create"),
        ("upsert", True, "update"),
        ("validate", False, "skip"),
        ("validate", True, "skip"),
    ],
)
def test_modes(mode: str, existing: bool, expected: str) -> None:
    employee = uuid4()
    result, codes = _plan(mode, ["001"], {"001": employee} if existing else {})
    assert codes == {"001"}
    if expected.startswith("DUP"):
        assert not result.decisions
        assert [error.code for error in result.errors] == [expected]
    else:
        assert not result.errors
        (decision,) = result.decisions
        assert decision.action == expected
        assert decision.employee_id == (employee if existing else None)
        assert "middle_name" not in decision.employee_values()


def test_duplicates_include_rejected_rows_and_preserve_zeros() -> None:
    result, codes = _plan("upsert", ["001", " 001 ", "1", "001", "02"], {"1": uuid4()}, (3,))
    assert codes == {"1", "02"}
    assert [(e.row_number, e.code) for e in result.errors] == [(2, "DUP_001"), (3, "DUP_001"), (5, "DUP_001")]
    assert [item.action for item in result.decisions] == ["update", "create"]


@pytest.mark.parametrize("mode", ["create", "update", "upsert", "validate"])
def test_other_company_is_never_a_candidate(mode: str) -> None:
    result, _ = _plan(mode, ["PRIVATE_MARKER"], {"PRIVATE_MARKER": None})
    assert not result.decisions
    assert [e.code for e in result.errors] == ["DUP_002"]
    assert "PRIVATE_MARKER" not in repr(result)


def test_unknown_mode_fails_closed() -> None:
    with pytest.raises(ValueError, match="Unsupported"):
        _plan("unknown", ["001"], {})
