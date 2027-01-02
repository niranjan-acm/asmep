import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms.models import AttendanceLeaveImpact, LeaveType
from modules.hrms.services.leave_service import apply_leave, cancel_leave, decide_leave

from .test_leave import future_monday


@pytest.mark.django_db
def test_half_day_reversible(world):
    with tenant_context(world.tenant.pk):
        day = future_monday()
        req = apply_leave(
            actor=world.emp.user,
            employee=world.emp,
            leave_type=LeaveType.objects.get(code="CL"),
            start_date=day,
            end_date=day,
            part="pm",
        )
        decide_leave(actor=world.mgr.user, leave_request=req, approve=True)
        cancel_leave(actor=world.hr.user, leave_request=req)
        assert set(AttendanceLeaveImpact.objects.filter(day__request=req).values_list("action", flat=True)) == {
            "approve",
            "reverse",
        }
