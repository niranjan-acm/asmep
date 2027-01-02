from collections import defaultdict
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from modules.hrms.models import (
    Attendance,
    AttendancePeriod,
    AttendancePolicy,
    AttendancePunch,
    Company,
    Employee,
    Location,
)
from modules.hrms.services.attendance_period import bounds
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.calendar import daterange, holiday_dates


def history(employee: Employee, month: date) -> list[dict]:
    first, last = bounds(month)
    tz = ZoneInfo(employee.company.timezone)
    rows = AttendancePunch.objects.filter(
        employee=employee,
        punched_at__gte=datetime.combine(first, time.min, tz),
        punched_at__lt=datetime.combine(last + timedelta(days=1), time.min, tz),
    ).order_by("punched_at")
    return [{"at": row.punched_at.astimezone(tz).isoformat(), "source": row.source} for row in rows]


def register(company: Company, month: date, employee: Employee | None = None) -> list[dict]:
    first, last = bounds(month)
    tz = ZoneInfo(company.timezone)
    holidays = holiday_dates(company, first, last)
    current = today(company)
    employees = Employee.objects.filter(company=company, is_deleted=False, profile_status="active")
    if employee:
        employees = employees.filter(pk=employee.pk)
    records = defaultdict(dict)
    for row in Attendance.objects.filter(employee__in=employees, date__range=(first, last)):
        records[row.employee_id][row.date] = row
    result = []
    for emp in employees:
        for day in daterange(max(first, emp.date_of_joining), min(last, emp.date_of_leaving or last)):
            row = records[emp.pk].get(day)
            status = "absent" if day < current else "open"
            if day in holidays:
                status = "holiday"
            elif day.weekday() in company.weekly_off_days:
                status = "weekly_off"
            result.append(
                {
                    "employee": str(emp.pk),
                    "code": emp.employee_code,
                    "name": emp.full_name,
                    "day": day.isoformat(),
                    "status": row.status if row else status,
                    "mode": row.work_mode if row else "",
                    "in": row.check_in.astimezone(tz).strftime("%H:%M") if row and row.check_in else "",
                    "out": row.check_out.astimezone(tz).strftime("%H:%M") if row and row.check_out else "",
                    "minutes": row.work_minutes if row else 0,
                    "breaks": row.break_minutes if row else 0,
                    "late": row.is_late if row else False,
                    "early": row.early_minutes if row else 0,
                    "overtime": row.overtime_minutes if row else 0,
                    "approved": row.approved_overtime if row else 0,
                }
            )
    return result


def dashboard(company: Company | None, month: date) -> dict:
    companies = list(Company.objects.filter(is_active=True).values("id", "name", "timezone"))
    if not company:
        return {"companies": companies}
    return {
        "companies": companies,
        "locations": list(Location.objects.filter(company=company, is_active=True).values("id", "name")),
        "policies": list(
            AttendancePolicy.objects.filter(company=company)
            .order_by("-effective")
            .values("location_id", "effective", "start", "end", "full", "half", "grace", "window")
        ),
        "locked": AttendancePeriod.objects.filter(company=company, month=month.replace(day=1), locked=True).exists(),
        "rows": register(company, month),
    }
