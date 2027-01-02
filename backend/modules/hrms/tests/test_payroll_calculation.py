from decimal import Decimal
from types import SimpleNamespace

import pytest

from modules.hrms.services.payroll_calculation import charge
from modules.hrms.services.payroll_export import workbook


@pytest.mark.parametrize(
    ("basis", "rate", "limit", "gross", "expected"),
    [
        ("basic", "10", "0", "30000", "2000.00"),
        ("gross", "5", "0", "30000", "1500.00"),
        ("gross", "5", "250", "30000", "250.00"),
        ("fixed", "500", "0", "30000", "500.00"),
        ("fixed", "500", "0", "30001", "0"),
        ("fixed", "500", "0", "999", "0"),
    ],
)
def test_configured_rule_boundaries(basis, rate, limit, gross, expected):
    settings = dict(floor="1000", ceiling="30000", basis=basis, amount=rate, limit=limit)
    rule = SimpleNamespace(settings=settings)
    assert charge(rule, Decimal("20000"), Decimal(gross)) == Decimal(expected)


def test_export_preserves_leading_zeroes_and_literal_text():
    from io import BytesIO

    from openpyxl import load_workbook

    content = workbook([{"account": "0012345", "holder": "=1+2"}])
    sheet = load_workbook(BytesIO(content)).active
    assert sheet["A2"].value == "0012345"
    assert sheet["B2"].data_type == "s"
