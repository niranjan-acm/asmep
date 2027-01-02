from datetime import date

import pytest

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.services.leave_policy import create_period


@pytest.mark.django_db
def test_overlapping_periods_fail(world):
    with tenant_context(world.tenant.pk):
        data = dict(actor=world.hr.user, company=world.company, start=date(2027, 4, 1), end=date(2028, 3, 31))
        create_period(**data)
        with pytest.raises(DomainError):
            create_period(**data)
