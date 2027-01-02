from datetime import date
from decimal import Decimal

from modules.hrms.services.leave_allocation import prorate


def test_prorate():
    start = date(2025, 1, 1)
    end = date(2025, 12, 31)
    assert prorate(Decimal("12"), start, end, start) == 12
    assert prorate(Decimal("12"), start, end, date(2025, 7, 1)) == 6
    assert prorate(Decimal("12"), start, end, date(2026, 1, 1)) == 0
