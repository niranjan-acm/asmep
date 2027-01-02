from datetime import date

import pytest

from kernel.common.exceptions import DomainError
from modules.hrms.services.compliance_calendar import next_due
from modules.hrms.services.compliance_document import upload
from modules.hrms.services.compliance_export import literal


@pytest.mark.parametrize(
    ("day", "months", "expected"),
    [
        ("2028-01-31", 1, "2028-02-29"),
        ("2028-02-29", 12, "2029-02-28"),
        ("2027-11-30", 3, "2028-02-29"),
        ("2027-10-31", 6, "2028-04-30"),
    ],
)
def test_recurring_dates(day, months, expected):
    assert str(next_due(date.fromisoformat(day), months)) == expected


@pytest.mark.parametrize("value", ["bad", "YWJj", "JVBERi0="])
def test_reject_invalid_upload(value):
    with pytest.raises(DomainError):
        upload(value)


def test_literal_export():
    assert literal("  =1+2") == "'  =1+2"
    assert literal("001") == "001"
    assert literal(date(2027, 1, 2)) == "02-01-2027"
