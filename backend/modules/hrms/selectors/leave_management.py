from datetime import date

from kernel.common.exceptions import DomainError
from modules.hrms import models as m
from modules.hrms.access import get_employee, is_hr, scope_team
from modules.hrms.services.attendance_policy import today


def workspace(actor, params):
    year = params["year"]
    first = params.get("start", date(year, 1, 1))
    last = params.get("end", date(year, 12, 31))
    if first > last or (last - first).days > 731:
        raise DomainError("Choose up to two years.")
    admin = is_hr(actor)
    me = get_employee(actor)
    people = scope_team(actor, m.Employee.objects.filter(is_deleted=False), None, right="leave.approve")
    if params.get("mine"):
        people = people.filter(pk=me.pk) if me else people.none()
    for key in ("company", "department", "branch", "employee"):
        if params.get(key):
            people = people.filter(**{("pk" if key == "employee" else key + "_id"): params[key]})
    company_ids = people.values("company_id")
    companies = m.Company.objects.filter(is_active=True)
    if not admin:
        companies = companies.filter(pk__in=company_ids)
    selected = companies.filter(pk=params["company"]) if params.get("company") else companies
    data = {
        "companies": list(companies.values("id", "name")),
        "types": list(
            m.LeaveType.objects.filter(is_active=True).values("id", "name", "code", "is_paid", "allow_half_day")
        ),
        "me": str(me.pk) if me else "",
        "today": today(me.company) if me else date.today(),
    }
    if admin:
        data.update(
            departments=list(m.Department.objects.filter(company__in=selected).values("id", "name")),
            branches=[{"id": b.pk, "name": b.branch_name} for b in m.Branch.objects.filter(company__in=selected)],
            grades=[{"id": g.pk, "name": g.grade_name} for g in m.Grade.objects.filter(company__in=selected)],
            periods=list(
                m.LeavePeriod.objects.filter(company__in=selected)
                .order_by("-start")
                .values("id", "company_id", "start", "end", "closed")
            ),
            policies=[
                {
                    "id": r.policy_id,
                    "type": r.policy.leave_type.name,
                    "company": r.policy.company.name,
                    "name": r.policy.name,
                    "version": r.policy.version,
                    "effective": r.policy.effective,
                    "frequency": r.frequency,
                    "quota": r.quota,
                    "stages": r.stages,
                    "rules": r.rules,
                }
                for r in m.LeavePolicyRule.objects.filter(policy__company__in=selected)
                .select_related("policy__company", "policy__leave_type")
                .order_by("-policy__effective")
            ],
        )
    data["people"] = [
        {
            "id": e.pk,
            "name": e.full_name,
            "code": e.employee_code,
            "company": e.company_id,
            "active": e.profile_status == "active" and e.status in ("active", "probation", "on_notice"),
        }
        for e in people
    ]
    requests = m.LeaveRequest.objects.filter(employee__in=people, start_date__lte=last, end_date__gte=first)
    balances = m.LeaveBalance.objects.filter(employee__in=people, year=year)
    if params.get("leave_type"):
        requests = requests.filter(leave_type_id=params["leave_type"])
        balances = balances.filter(leave_type_id=params["leave_type"])
    if params.get("state"):
        requests = requests.filter(status=params["state"])
    attachments = set(m.LeaveAttachment.objects.filter(request__in=requests).values_list("request_id", flat=True))
    data["requests"] = [
        {
            "id": r.pk,
            "employee": r.employee_id,
            "name": r.employee.full_name,
            "type": r.leave_type.name,
            "department": r.employee.department.name if r.employee.department_id else "Unassigned",
            "code": r.leave_type.code,
            "paid": r.paid if r.paid is not None else r.leave_type.is_paid,
            "start": r.start_date,
            "end": r.end_date,
            "days": r.days,
            "part": r.part,
            "status": r.status,
            "stage": (r.stages or ["approver"])[r.level] if r.status == "pending" else "",
            "returned": r.returned,
            "reason": r.reason,
            "note": r.decision_note,
            "handover": r.handover,
            "evidence": r.pk in attachments,
        }
        for r in requests.select_related("employee__department", "leave_type")
    ]
    data["days"] = list(
        m.LeaveApplicationDay.objects.filter(request__in=requests, date__range=(first, last)).values(
            "request_id", "date", "part", "days"
        )
    )
    data["range"] = (first, last)
    data["balances"] = [
        {
            "employee": b.employee_id,
            "name": b.employee.full_name,
            "type": b.leave_type.name,
            "year": year,
            "allocated": b.allocated,
            "carry": b.carried_forward,
            "used": b.used,
            "pending": b.pending,
            "available": b.available,
        }
        for b in balances.select_related("employee", "leave_type")
    ]
    data["history"] = list(
        m.LeaveApprovalHistory.objects.filter(request__in=requests)
        .order_by("created_at")
        .values("request_id", "stage", "action", "created_at", "note")
    )
    data["ledger"] = [
        {
            "name": t.balance.employee.full_name,
            "employee": t.balance.employee_id,
            "type": t.balance.leave_type.name,
            "date": t.created_at.date(),
            "kind": t.kind,
            "posted": t.posted,
            "reserved": t.reserved,
            "available": t.available,
            "remarks": t.remarks,
            "reference": t.source_key,
        }
        for t in m.LeaveTransaction.objects.filter(balance__in=balances)
        .select_related("balance__employee", "balance__leave_type")
        .order_by("-created_at")
    ]
    data["holidays"] = list(
        m.Holiday.objects.filter(company__in=selected, date__range=(first, last)).values(
            "date", "name", "company_id", "is_optional"
        )
    )
    data["claims"] = [
        {
            "id": c.pk,
            "employee": c.employee_id,
            "name": c.employee.full_name,
            "worked": c.worked,
            "expiry": c.expiry,
            "days": c.days,
            "status": c.status,
            "reason": c.reason,
            "note": c.note,
        }
        for c in m.CompOffRequest.objects.filter(balance__in=balances).select_related("employee")
    ]
    data["cash"] = [
        {
            "id": c.pk,
            "employee": c.employee_id,
            "name": c.employee.full_name,
            "days": c.days,
            "rate": c.rate if admin or (me and me.pk == c.employee_id) else None,
            "amount": c.amount if admin or (me and me.pk == c.employee_id) else None,
            "status": c.status,
            "reason": c.reason,
            "note": c.note,
        }
        for c in m.LeaveEncashment.objects.filter(balance__in=balances).select_related("employee")
    ]
    data["impacts"] = list(
        m.AttendanceLeaveImpact.objects.filter(day__request__in=requests).values(
            "day__request_id", "day__date", "day__part", "day__days", "action"
        )
    )
    return data
