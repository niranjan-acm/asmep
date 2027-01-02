from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from kernel.common.exceptions import DomainError
from modules.hrms.services.engagement_calculation import cost, money, month_at, percent, total


@pytest.mark.parametrize("value", ["-1", "0.001", "NaN", "Infinity", "not money", "10000000000000000"])
def test_money_validation(value):
    with pytest.raises(DomainError):
        money(value)


@pytest.mark.parametrize(
    ("offset", "expected"), [(0, "2027-04-01"), (9, "2028-01-01"), (11, "2028-03-01"), (12, "2028-04-01")]
)
def test_phasing(offset, expected):
    assert str(month_at(date(2027, 4, 1), offset)) == expected


@pytest.mark.parametrize(
    ("basis", "quantity", "frequency", "expected"),
    [
        ("employee", 1, 2, 200),
        ("payroll", 1, 2, 2000),
        ("fixed", 4, 2, 80),
        ("fixed", 10, 12, 1200),
    ],
)
def test_line_calculation(basis, quantity, frequency, expected):
    budget = SimpleNamespace(headcount=10, payroll=Decimal(10000))
    assert cost(budget, basis, Decimal(10), quantity, frequency) == expected


@pytest.mark.parametrize("rate", ["-1", "101"])
def test_invalid_rate(rate):
    with pytest.raises(DomainError):
        percent(Decimal(100), Decimal(rate))


def test_contingency():
    budget = SimpleNamespace(base=Decimal(500000), reserve=Decimal(5))
    assert total(budget) == 525000


def test_round_half_up():
    assert percent(Decimal("1.50"), Decimal(1)) == Decimal("0.02")
