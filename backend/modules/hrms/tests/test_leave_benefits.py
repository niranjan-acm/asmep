from datetime import date
from decimal import Decimal

import pytest

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import LeaveType
from modules.hrms.services.leave_encashment import request_cash


@pytest.mark.django_db
def test_approved_cash_consumes_reserved_days(world):
    from modules.hrms.models import (
        LeaveBalance,
        LeaveEncashment,
        LeavePeriod,
        LeavePolicy,
        LeavePolicyAssignment,
        LeavePolicyRule,
    )
    from modules.hrms.services.attendance_policy import today
    from modules.hrms.services.leave_encashment import decide_cash

    with tenant_context(world.tenant.pk):
        day = today(world.company)
        kind = LeaveType.objects.get(code="CL")
        LeavePeriod.objects.create(company=world.company, start=date(day.year, 1, 1), end=date(day.year, 12, 31))
        policy = LeavePolicy.objects.create(
            company=world.company, leave_type=kind, effective=day, version=1, name="Paid"
        )
        LeavePolicyAssignment.objects.create(policy=policy)
        LeavePolicyRule.objects.create(
            policy=policy, frequency="annual", rules={"rate": "100", "cash_limit": "1", "retain": "1"}
        )
        result = request_cash(
            actor=world.emp.user, employee=world.emp, leave_type=kind, days=Decimal(1), reason="Test", confirmed=True
        )
        assert result["amount"] == 100
        item = LeaveEncashment.objects.get(employee=world.emp)
        decide_cash(actor=world.hr.user, cash=item, approve=True, note="")
        balance = LeaveBalance.objects.get(pk=item.balance_id)
        assert (balance.used, balance.pending) == (1, 0)


@pytest.mark.django_db
def test_cash_requires_authorized_policy(world):
    with tenant_context(world.tenant.pk), pytest.raises(DomainError):
        request_cash(
            actor=world.emp.user,
            employee=world.emp,
            leave_type=LeaveType.objects.get(code="CL"),
            days=Decimal("1"),
            reason="Test",
            confirmed=True,
        )
