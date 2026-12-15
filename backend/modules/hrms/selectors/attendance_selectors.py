from modules.hrms.access import scope_team
from modules.hrms.models import Attendance, AttendanceRegularization, BiometricDevice


def visible_attendance(user, params):
    qs = scope_team(user, Attendance.objects.select_related("employee"), right="attendance.approve")
    if params.get("employee"):
        qs = qs.filter(employee_id=params["employee"])
    if params.get("date_from"):
        qs = qs.filter(date__gte=params["date_from"])
    if params.get("date_to"):
        qs = qs.filter(date__lte=params["date_to"])
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    return qs


def visible_regularizations(user, params):
    qs = scope_team(user, AttendanceRegularization.objects.select_related("employee"), right="attendance.approve")
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    return qs


def devices():
    return BiometricDevice.objects.select_related("location")
