from kernel.common.exceptions import DomainError
from modules.hrms.models import Attendance, AttendanceLeaveImpact
from modules.hrms.services.attendance_service import recompute_day
from modules.hrms.services.calendar import working_days
from modules.hrms.services.leave_policy import audit


def reconcile(req, actor, items, *, reverse=False):
    dates = {x.date: x for x in items} or dict.fromkeys(
        working_days(req.employee.company, req.start_date, req.end_date)
    )
    if reverse and not items:
        dates = dict.fromkeys(Attendance.objects.filter(leave_request=req).values_list("date", flat=True))
    for day, item in dates.items():
        row = Attendance.objects.filter(employee=req.employee, date=day).first()
        if item:
            impact = AttendanceLeaveImpact.objects.create(
                day=item,
                action="reverse" if reverse else "approve",
                actor=actor.pk,
                snapshot={"status": row.status, "minutes": row.work_minutes, "id": str(row.pk)} if row else {},
            )
            audit(impact, actor, impact.action)
        if req.is_half_day:
            continue
        if reverse:
            if not row or row.leave_request_id != req.pk:
                continue
            audit(row, actor, "cancel_leave", date=str(day), leave=str(req.pk))
            row.leave_request = None
            row.source = Attendance.Source.PUNCH
            row.status = Attendance.Status.INCOMPLETE
            row.save()
            if not recompute_day(req.employee, day).check_in:
                row.delete()
        else:
            if row and (row.is_regularized or row.approved_overtime or row.leave_request_id):
                raise DomainError("Resolve existing attendance or overtime before full-day leave.")
            row, _ = Attendance.objects.update_or_create(
                employee=req.employee,
                date=day,
                defaults={
                    "status": "on_leave",
                    "source": "leave",
                    "leave_request": req,
                    "check_in": None,
                    "check_out": None,
                    "work_minutes": 0,
                    "break_minutes": 0,
                    "early_minutes": 0,
                    "overtime_minutes": 0,
                    "is_late": False,
                },
            )
            audit(row, actor, "leave")
