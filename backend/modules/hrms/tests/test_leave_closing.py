from datetime import date

import pytest

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import LeavePeriod
from modules.hrms.services.leave_closing import close


@pytest.mark.django_db
def test_closing_requires_successor(world):
    with tenant_context(world.tenant.pk):
        period = LeavePeriod.objects.create(company=world.company, start=date(2022, 1, 1), end=date(2022, 12, 31))
        with pytest.raises(DomainError):
            close(actor=world.hr.user, period=period, confirmed=True)
        period.refresh_from_db()
        assert not period.closed


@pytest.mark.django_db
def test_preview_then_close(world):
    from modules.hrms.models import LeaveBalance, LeaveType

    with tenant_context(world.tenant.pk):
        period = LeavePeriod.objects.create(company=world.company, start=date(2021, 1, 1), end=date(2021, 12, 31))
        LeavePeriod.objects.create(company=world.company, start=date(2022, 1, 1), end=date(2022, 12, 31))
        kind = LeaveType.objects.create(code="CF", name="Carry", carry_forward=True, max_carry_forward=1)
        row = LeaveBalance.objects.create(employee=world.emp, leave_type=kind, year=2021, allocated=3)
        summary = close(actor=world.hr.user, period=period, confirmed=False)
        assert (summary["carry"], summary["lapse"]) == (1, 2)
        row.refresh_from_db()
        assert row.available == 3
        close(actor=world.hr.user, period=period, confirmed=True)
        row.refresh_from_db()
        assert row.available == 0
        assert LeaveBalance.objects.get(employee=world.emp, leave_type=kind, year=2022).available == 1
        with pytest.raises(DomainError):
            close(actor=world.hr.user, period=period, confirmed=True)
