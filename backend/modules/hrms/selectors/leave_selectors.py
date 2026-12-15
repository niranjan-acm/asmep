from modules.hrms.access import get_employee, scope_team
from modules.hrms.models import LeaveBalance, LeaveRequest


def visible_balances(user, params):
    qs = scope_team(user, LeaveBalance.objects.select_related("employee", "leave_type"))
    for field in ("year", "employee_id"):
        key = "employee" if field == "employee_id" else field
        if params.get(key):
            qs = qs.filter(**{field: params[key]})
    return qs


def visible_requests(user, params):
    qs = scope_team(user, LeaveRequest.objects.select_related("employee", "leave_type"), right="leave.approve")
    if params.get("mine") in ("1", "true", "True"):
        me = get_employee(user)
        qs = qs.filter(employee_id=me.id) if me else qs.none()
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    if params.get("employee"):
        qs = qs.filter(employee_id=params["employee"])
    return qs
