import pytest

from kernel.common.exceptions import DomainError
from modules.hrms.services.onboarding_statutory import validate

BASE = dict(previous_epf="no", previous_eps="no", international_worker="no", father_or_spouse="Parent", place="City")
NOMINEE = dict(name="Test", relationship="Child", address="City", birth_date="2020-01-01", share_percent="100")


@pytest.mark.parametrize("share", ["", "99", "NaN", "-1", "1.234", "101"])
def test_nominees_must_total_100(share):
    with pytest.raises(DomainError):
        validate("epf", BASE, [dict(NOMINEE, share_percent=share, guardian="Guardian", guardian_address="City")])


def test_minor_guardian_and_membership():
    with pytest.raises(DomainError):
        validate("epf", BASE, [NOMINEE])
    row = dict(NOMINEE, guardian="Guardian", guardian_address="City")
    validate("epf", BASE, [row])
    with pytest.raises(DomainError):
        validate("epf", dict(BASE, previous_epf="yes"), [row])


def test_insured_family_requires_address():
    data = dict(BASE, branch_office="A", dispensary="B", nominee="Test", relationship="Parent", nominee_address="City")
    validate("esic", data, [])
    with pytest.raises(DomainError):
        validate("esic", data, [NOMINEE])
