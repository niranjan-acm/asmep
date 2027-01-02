from decimal import Decimal

import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms.models import LeaveBalance
from modules.hrms.services.leave_ledger import post


@pytest.mark.django_db
def test_idempotent_credit(world):
    with tenant_context(world.tenant.pk):
        row = LeaveBalance.objects.filter(employee=world.emp).first()
        initial = row.available
        args = dict(balance=row, actor=world.hr.user, key="test", kind="credit", credit=Decimal("0.5"))
        assert post(**args)
        assert not post(**args)
        row.refresh_from_db()
        assert row.available == initial + Decimal("0.5")
