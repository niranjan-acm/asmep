from django.db.models import Prefetch, Q

from modules.hrms.access import interview_employee
from modules.hrms.models import Employee, InterviewPanel, InterviewSchedule, InterviewType


def schedules(params, *, panel_user=None):
    rows = InterviewSchedule.objects.select_related("round__application__job", "round__kind", "coordinator")
    members = InterviewPanel.objects.select_related("employee", "feedback")
    if panel_user is not None:
        employee = interview_employee(panel_user)
        if not employee:
            return rows.none()
        rows = rows.filter(panel__employee=employee, round__application__job__company_id=employee.company_id)
        members = members.filter(employee=employee)
    else:
        rows = rows.prefetch_related("invitations")
    rows = rows.prefetch_related(Prefetch("panel", queryset=members, to_attr="visible_panel"))
    if term := params.get("search", "").strip():
        rows = rows.filter(
            Q(round__application__full_name__icontains=term) | Q(round__application__job__title__icontains=term)
        )
    if status := params.get("status"):
        rows = rows.filter(status=status)
    return rows.order_by("-starts_at", "pk")


def choices():
    employees = Employee.objects.filter(is_deleted=False, user__is_active=True).exclude(
        status__in=("resigned", "terminated")
    )
    return {
        "types": [{"id": row.pk, "name": row.type_name} for row in InterviewType.objects.filter(is_active=True)],
        "people": [
            {"id": row.pk, "company": row.company_id, "name": f"{row.employee_code} · {row.full_name}"}
            for row in employees.order_by("employee_code")
        ],
    }
