from django.db.models import Q

from modules.hrms.access import scope_self, scope_team
from modules.hrms.models import BankDetail, Employee, EmployeeDocument


def visible_employees(user, params):
    qs = Employee.objects.filter(is_deleted=False).select_related(
        "company", "department", "designation", "location", "shift", "reports_to", "user"
    )
    qs = scope_team(user, qs, employee_field=None, right="employee.view")
    for field in ("department", "company", "branch", "status", "reports_to"):
        if params.get(field):
            qs = qs.filter(**{f"{field}_id" if field != "status" else field: params[field]})
    if params.get("profile_status"):
        qs = qs.filter(profile_status=params["profile_status"])
    if params.get("q"):
        q = params["q"]
        qs = qs.filter(
            Q(first_name__icontains=q)
            | Q(middle_name__icontains=q)
            | Q(work_email__icontains=q)
            | Q(last_name__icontains=q)
            | Q(employee_code__icontains=q)
        )
    return qs


def visible_documents(user, params):
    qs = scope_self(user, EmployeeDocument.objects.select_related("employee"))
    if params.get("employee"):
        qs = qs.filter(employee_id=params["employee"])
    return qs


def visible_bank_details(user):
    return scope_self(user, BankDetail.objects.select_related("employee"))
