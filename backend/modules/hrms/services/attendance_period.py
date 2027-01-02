from calendar import monthrange
from datetime import date

from django.db import transaction
from django.db.models import F

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import (
    Attendance,
    AttendancePeriod,
    AttendanceRegularization,
    Company,
    CompOffRequest,
    Employee,
    LeaveRequest,
    Payslip,
)
from modules.hrms.services.attendance_policy import today


def bounds(day: date) -> tuple[date, date]:
    return day.replace(day=1), day.replace(day=monthrange(day.year, day.month)[1])


def ensure_open(employee: Employee, day: date, through: date | None = None) -> None:
    """Serialize writers with period transitions, including the first close."""
    Company.objects.select_for_update().get(pk=employee.company_id)
    from modules.hrms.models import FinalSettlement

    first, last = day.replace(day=1), (through or day).replace(day=1)
    if FinalSettlement.objects.filter(
        case__employee=employee, status__in=["approved", "partial", "closed"], case__last__gte=day
    ).exists():
        raise DomainError("This employee has an approved final settlement.")
    if AttendancePeriod.objects.filter(company=employee.company, month__range=(first, last), locked=True).exists():
        raise DomainError("Attendance is locked. Contact HR.")
    if day < employee.date_of_joining or (employee.date_of_leaving and (through or day) > employee.date_of_leaving):
        raise DomainError("Date outside employment.")


@transaction.atomic
def change_period(*, actor, company: Company, month: date, locked: bool, reason: str, reconciled: bool):
    first, last = bounds(month)
    Company.objects.select_for_update().get(pk=company.pk)
    period = AttendancePeriod.objects.filter(company=company, month=first).first()
    if bool(period and period.locked) == locked:
        raise DomainError("The period is already in this state.")
    if locked:
        if last >= today(company) or not reconciled:
            raise DomainError("Confirm leave reconciliation for a completed month.")
        scope = {"employee__company": company, "date__range": (first, last)}
        rows = Attendance.objects.filter(**scope)
        if (
            rows.filter(status="incomplete").exists()
            or rows.filter(overtime_minutes__gt=F("approved_overtime")).exists()
        ):
            raise DomainError("Resolve missing punches and overtime first.")
        if AttendanceRegularization.objects.filter(**scope, status="pending").exists():
            raise DomainError("Decide attendance corrections first.")
        if LeaveRequest.objects.filter(
            employee__company=company, start_date__lte=last, end_date__gte=first, status="pending"
        ).exists():
            raise DomainError("Decide leave requests first.")
    elif Payslip.objects.filter(
        employee__company=company, period_year=first.year, period_month=first.month, status="published"
    ).exists():
        raise DomainError("Published payroll prevents reopening.")
    period, _ = AttendancePeriod.objects.update_or_create(
        company=company, month=first, defaults={"locked": locked, "reason": reason}
    )
    record_audit(
        actor=actor,
        action="lock" if locked else "reopen",
        entity_type="hrms.AttendancePeriod",
        entity_id=period.pk,
        changes={"reason": reason, "reconciled": reconciled},
    )


@transaction.atomic
def overtime(*, actor, employee: Employee, day: date, minutes: int, approve: bool):
    ensure_open(employee, day)
    row = Attendance.objects.filter(employee=employee, date=day).first()
    if not row or row.overtime_minutes != minutes or minutes <= 0 or row.approved_overtime:
        raise DomainError("Refresh the overtime request.")
    if employee.user_id == actor.pk:
        raise DomainError("A different reviewer must decide overtime.")
    if approve:
        if CompOffRequest.objects.filter(employee=employee, worked=day, status__in=["approved", "expired"]).exists():
            raise DomainError("Comp-off already credited for this day.")
        row.approved_overtime = minutes
    else:
        row.overtime_minutes = 0
    row.save()
    record_audit(
        actor=actor,
        action="approve_ot" if approve else "reject_ot",
        entity_type="hrms.Attendance",
        entity_id=row.pk,
        changes={"minutes": minutes},
    )
