from modules.hrms.access import effective_rights, scope_self
from modules.hrms.models import Payslip, SalaryStructure


def visible_structures(user, params):
    qs = scope_self(user, SalaryStructure.objects.select_related("employee").prefetch_related("components"))
    if params.get("employee"):
        qs = qs.filter(employee_id=params["employee"])
    return qs


def visible_payslips(user, params):
    qs = Payslip.objects.select_related("employee")
    if not effective_rights(user) & {"payroll.generate", "payroll.publish"}:
        qs = scope_self(user, qs)
        qs = qs.filter(status=Payslip.Status.PUBLISHED)  # employees never see drafts
    for field, key in (
        ("period_year", "year"),
        ("period_month", "month"),
        ("employee_id", "employee"),
    ):
        if params.get(key):
            qs = qs.filter(**{field: params[key]})
    return qs
