from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.events.publisher import publish
from modules.hrms.access import can_act_for, can_decide_for, is_hr
from modules.hrms.models import (
    Attendance,
    Employee,
    LeaveBalance,
    LeaveRequest,
    LeaveType,
)
from modules.hrms.services.calendar import working_days

HALF = Decimal("0.5")


def count_leave_days(employee: Employee, start, end, is_half_day: bool) -> Decimal:
    days = working_days(employee.company, start, end)
    if is_half_day and start != end:
        raise DomainError("A half-day leave must be a single day.")
    if not days:
        raise DomainError("The selected dates contain no working days (weekly off / holiday).")
    return HALF if is_half_day else Decimal(len(days)).quantize(Decimal("0.1"))


def _get_balance(employee: Employee, leave_type: LeaveType, year: int) -> LeaveBalance:
    balance, _ = LeaveBalance.objects.select_for_update().get_or_create(
        employee=employee,
        leave_type=leave_type,
        year=year,
        defaults={"allocated": leave_type.annual_quota},
    )
    return balance


@transaction.atomic
def allocate_balances(*, year: int, employee: Employee | None = None) -> int:
    """Create missing yearly balances (with carry-forward from the previous year). Idempotent."""
    employees = (
        [employee]
        if employee
        else list(
            Employee.objects.filter(is_deleted=False, profile_status="active").exclude(
                status__in=["resigned", "terminated"]
            )
        )
    )
    created = 0
    for emp in employees:
        for lt in LeaveType.objects.filter(is_active=True, is_paid=True):
            carried = Decimal("0")
            if lt.carry_forward:
                prev = LeaveBalance.objects.filter(employee=emp, leave_type=lt, year=year - 1).first()
                if prev:
                    carried = min(max(prev.available, Decimal("0")), lt.max_carry_forward)
            _, was_created = LeaveBalance.objects.get_or_create(
                employee=emp,
                leave_type=lt,
                year=year,
                defaults={"allocated": lt.annual_quota, "carried_forward": carried},
            )
            created += int(was_created)
    return created


@transaction.atomic
def apply_leave(
    *,
    actor,
    employee: Employee,
    leave_type: LeaveType,
    start_date,
    end_date,
    is_half_day: bool = False,
    reason: str = "",
) -> LeaveRequest:
    if not can_act_for(actor, employee):
        raise PermissionDeniedError("You can only apply leave for yourself.")
    if employee.status in ("resigned", "terminated"):
        raise DomainError("Leave cannot be applied for an employee who has left.")
    if end_date < start_date:
        raise DomainError("end_date cannot be before start_date.")
    if start_date.year != end_date.year:
        raise DomainError("Split leave that spans two calendar years into two requests.")
    if not leave_type.is_active:
        raise DomainError("This leave type is not active.")
    if is_half_day and not leave_type.allow_half_day:
        raise DomainError(f"{leave_type.name} does not allow half-day leave.")

    overlap = LeaveRequest.objects.filter(
        employee=employee,
        status__in=[LeaveRequest.Status.PENDING, LeaveRequest.Status.APPROVED],
        start_date__lte=end_date,
        end_date__gte=start_date,
    ).exists()
    if overlap:
        raise DomainError("You already have a pending or approved leave in this period.")

    days = count_leave_days(employee, start_date, end_date, is_half_day)
    if leave_type.is_paid:
        balance = _get_balance(employee, leave_type, start_date.year)
        if balance.available < days:
            raise DomainError(
                f"Insufficient {leave_type.name} balance: {balance.available} available, {days} requested."
            )
        balance.pending += days
        balance.save(update_fields=["pending", "updated_at"])

    req = LeaveRequest.objects.create(
        employee=employee,
        leave_type=leave_type,
        start_date=start_date,
        end_date=end_date,
        is_half_day=is_half_day,
        days=days,
        reason=reason,
    )
    record_audit(
        action="apply",
        entity_type="hrms.LeaveRequest",
        entity_id=req.id,
        actor=actor,
        changes={"employee": str(employee.id), "days": str(days), "type": leave_type.code},
    )
    publish(
        "hrms.leave.requested.v1",
        {"leave_request_id": str(req.id), "employee_id": str(employee.id), "days": str(days)},
    )
    return req


def _release_pending(req: LeaveRequest) -> None:
    if req.leave_type.is_paid:
        balance = _get_balance(req.employee, req.leave_type, req.start_date.year)
        balance.pending -= req.days
        balance.save(update_fields=["pending", "updated_at"])


@transaction.atomic
def decide_leave(*, actor, leave_request: LeaveRequest, approve: bool, note: str = "") -> LeaveRequest:
    req = (
        LeaveRequest.objects.select_for_update()
        .select_related("employee", "employee__company", "leave_type")
        .get(pk=leave_request.pk)
    )
    if req.status != LeaveRequest.Status.PENDING:
        raise DomainError(f"Only pending requests can be decided (this one is {req.status}).")
    if not can_decide_for(actor, req.employee, right="leave.approve"):
        raise PermissionDeniedError("You are not allowed to decide this leave request.")

    if req.leave_type.is_paid:
        balance = _get_balance(req.employee, req.leave_type, req.start_date.year)
        balance.pending -= req.days
        if approve:
            balance.used += req.days
        balance.save(update_fields=["pending", "used", "updated_at"])

    req.status = LeaveRequest.Status.APPROVED if approve else LeaveRequest.Status.REJECTED
    req.decided_by, req.decided_at, req.decision_note = actor, timezone.now(), note
    req.save()

    if approve and not req.is_half_day:
        for day in working_days(req.employee.company, req.start_date, req.end_date):
            Attendance.objects.update_or_create(
                employee=req.employee,
                date=day,
                defaults={
                    "status": Attendance.Status.ON_LEAVE,
                    "source": Attendance.Source.LEAVE,
                    "leave_request": req,
                    "check_in": None,
                    "check_out": None,
                    "work_minutes": 0,
                    "is_late": False,
                },
            )
    record_audit(
        action="approve" if approve else "reject",
        entity_type="hrms.LeaveRequest",
        entity_id=req.id,
        actor=actor,
        changes={"note": note},
    )
    publish(
        "hrms.leave.approved.v1" if approve else "hrms.leave.rejected.v1",
        {"leave_request_id": str(req.id), "employee_id": str(req.employee_id)},
    )
    return req


@transaction.atomic
def cancel_leave(*, actor, leave_request: LeaveRequest) -> LeaveRequest:
    req = LeaveRequest.objects.select_for_update().select_related("employee", "leave_type").get(pk=leave_request.pk)
    if not can_act_for(actor, req.employee):
        raise PermissionDeniedError("You cannot cancel someone else's leave.")
    if req.status not in (LeaveRequest.Status.PENDING, LeaveRequest.Status.APPROVED):
        raise DomainError(f"A {req.status} request cannot be cancelled.")

    if req.status == LeaveRequest.Status.APPROVED:
        if not is_hr(actor) and req.start_date <= timezone.localdate():
            raise DomainError("Approved leave that has already started can only be cancelled by HR.")
        if req.leave_type.is_paid:
            balance = _get_balance(req.employee, req.leave_type, req.start_date.year)
            balance.used -= req.days
            balance.save(update_fields=["used", "updated_at"])
        Attendance.objects.filter(leave_request=req).delete()
    else:
        _release_pending(req)

    req.status = LeaveRequest.Status.CANCELLED
    req.save(update_fields=["status", "updated_at"])
    record_audit(action="cancel", entity_type="hrms.LeaveRequest", entity_id=req.id, actor=actor)
    return req


def cancel_pending_for(employee: Employee, *, actor) -> int:
    """Used when offboarding: release all pending requests."""
    count = 0
    for req in LeaveRequest.objects.filter(employee=employee, status=LeaveRequest.Status.PENDING):
        cancel_leave(actor=actor, leave_request=req)
        count += 1
    return count
