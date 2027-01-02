from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import Attendance, AttendanceRegularization, Employee
from modules.hrms.services.attendance_period import ensure_open
from modules.hrms.services.attendance_policy import policy_for


def calculate(employee: Employee, day: date, stamps: list[datetime]) -> dict:
    from modules.hrms.services.attendance_service import evaluate

    tz = ZoneInfo(employee.company.timezone)
    policy = policy_for(employee, day)
    first, last = stamps[0], stamps[-1] if len(stamps) % 2 == 0 else None
    seconds = sum((b - a).total_seconds() for a, b in zip(stamps[::2], stamps[1::2], strict=False))
    minutes = int(seconds // 60)
    elapsed = int((stamps[-1] - first).total_seconds() // 60)
    early = overtime = 0
    if policy:
        late = first > datetime.combine(day, policy.start, tz) + timedelta(minutes=policy.grace)
        status = "present" if minutes >= policy.full else "half_day" if minutes >= policy.half else "absent"
        if last:
            early = max(0, int((datetime.combine(day, policy.end, tz) - last).total_seconds() // 60))
            overtime = max(0, minutes - policy.full)
    else:
        status, _, late = evaluate(employee.shift, first, first + timedelta(seconds=seconds), tz)
    return {
        "check_in": first,
        "check_out": last,
        "work_minutes": minutes,
        "break_minutes": max(0, elapsed - minutes),
        "early_minutes": early,
        "overtime_minutes": overtime,
        "approved_overtime": 0,
        "is_late": late,
        "status": status if last else "incomplete",
    }


def validate_times(employee: Employee, day: date, start: datetime, end: datetime) -> None:
    tz = ZoneInfo(employee.company.timezone)
    if not start < end <= timezone.now() or any(t.astimezone(tz).date() != day for t in (start, end)):
        raise DomainError("Use completed, ordered times on the selected company day.")


@transaction.atomic
def manual(*, actor, employee: Employee, day: date, start: datetime, end: datetime, reason: str, mode: str):
    ensure_open(employee, day)
    validate_times(employee, day, start, end)
    if AttendanceRegularization.objects.filter(employee=employee, date=day, status="pending").exists():
        raise DomainError("Resolve the pending correction first.")
    row = Attendance.objects.filter(employee=employee, date=day).first()
    if row and row.leave_request_id:
        raise DomainError("Resolve leave before adjusting attendance.")
    before = str(row.work_minutes) if row else ""
    row, _ = Attendance.objects.update_or_create(
        employee=employee,
        date=day,
        defaults={
            **calculate(employee, day, [start, end]),
            "source": "manual",
            "work_mode": mode,
            "notes": reason,
            "is_regularized": True,
        },
    )
    record_audit(
        actor=actor,
        action="manual",
        entity_type="hrms.Attendance",
        entity_id=row.pk,
        changes={"previous_minutes": before, "minutes": row.work_minutes, "reason": reason},
    )
    return row
