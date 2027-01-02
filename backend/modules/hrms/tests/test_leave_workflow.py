import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms.models import LeaveTransaction, LeaveType
from modules.hrms.services.leave_service import apply_leave, decide_leave, execute

from .test_leave import future_monday


@pytest.mark.django_db
def test_return_and_resubmit(world):
    with tenant_context(world.tenant.pk):
        day = future_monday()
        req = apply_leave(
            actor=world.emp.user,
            employee=world.emp,
            leave_type=LeaveType.objects.get(code="CL"),
            start_date=day,
            end_date=day,
        )
        execute(actor=world.mgr.user, op="return", payload={"id": req.pk, "note": "Please clarify"})
        execute(actor=world.emp.user, op="resubmit", payload={"id": req.pk, "note": "Revised"})
        result = decide_leave(actor=world.mgr.user, leave_request=req, approve=True)
        assert result.status == "approved"
        assert LeaveTransaction.objects.filter(source_key=f"reserve:{req.pk}").count() == 1


@pytest.mark.django_db
def test_final_stage_consumes_reservation_once(world):
    from kernel.common.exceptions import DomainError
    from modules.hrms.models import LeaveBalance

    with tenant_context(world.tenant.pk):
        day = future_monday()
        kind = LeaveType.objects.get(code="CL")
        req = apply_leave(actor=world.emp.user, employee=world.emp, leave_type=kind, start_date=day, end_date=day)
        req.stages = ["manager", "hr"]
        req.save()
        assert decide_leave(actor=world.mgr.user, leave_request=req, approve=True).status == "pending"
        assert decide_leave(actor=world.hr.user, leave_request=req, approve=True).status == "approved"
        with pytest.raises(DomainError):
            decide_leave(actor=world.hr.user, leave_request=req, approve=True)
        balance = LeaveBalance.objects.get(employee=world.emp, leave_type=kind, year=day.year)
        assert (balance.used, balance.pending) == (1, 0)
