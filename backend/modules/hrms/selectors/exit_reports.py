from collections import Counter
from decimal import Decimal

from django.db.models import Q

from modules.hrms import models as m
from modules.hrms.access import exit_rights
from modules.hrms.services.exit_master import CODES, cases, check, permit, uid

REPORTS = {
    "Exit register": 40,
    "Resignations": 10,
    "Pending approvals": 11,
    "Serving notice": 13,
    "Upcoming last days": 13,
    "Waivers": 14,
    "Notice recovery": 32,
    "Department exits": 40,
    "Exit reasons": 40,
    "Attrition": 40,
    "Pending handover": 20,
    "Clearance": 23,
    "Asset clearance": 24,
    "Interview status": 26,
    "Leave encashment": 30,
    "Gratuity": 31,
    "Loan recovery": 33,
    "Settlements": 28,
    "Outstanding": 35,
    "Payments": 35,
}


def catalogue(ctx):
    result = []
    for name, i in REPORTS.items():
        rights, manager = exit_rights(actor=ctx.actor, menu=CODES[i])
        if manager and "view" in rights:
            result.append(name)
    return result


def report(ctx, name):
    permit(name in catalogue(ctx))
    d = ctx.data
    rows = cases(ctx).select_related("employee__department", "reason")
    staff = ctx.rows(m.Employee)
    start = d.get("from_date", ctx.day.replace(month=1, day=1))
    end = d.get("to_date", ctx.day)
    if name != "Payments" or ("from_date" in d and "to_date" in d):
        check(start <= end, "Check report dates.")
    if "department" in d:
        department = uid(d["department"])
        rows = rows.filter(employee__department_id=department)
        staff = staff.filter(department_id=department)
    if "employee" in d:
        employee = uid(d["employee"])
        rows = rows.filter(employee_id=employee)
        staff = staff.filter(pk=employee)
    for field in ("kind", "status"):
        if field in d:
            rows = rows.filter(**{field: d[field]})
    if name in ("Department exits", "Exit reasons", "Attrition"):
        rows = rows.filter(status__in=["departed", "closed"], last__range=(start, end))
        if name == "Attrition":

            def count(day):
                return (
                    staff.filter(date_of_joining__lte=day)
                    .filter(Q(date_of_leaving=None) | Q(date_of_leaving__gte=day))
                    .count()
                )

            average = Decimal(count(start) + count(end)) / 2
            total = rows.count()
            return [
                ["Exits", "Average headcount", "Exits / average (%)"],
                [total, average, round(100 * total / average, 2) if average else "N/A"],
            ]
        counts = Counter(r.reason.title if name == "Exit reasons" else str(r.employee.department) for r in rows)
        return [["Group", "Total"], *counts.items()]
    if name == "Upcoming last days":
        rows = rows.filter(status="notice", last__gte=ctx.day)
        field = "last"
    else:
        field = "created_at__date"
    if name != "Payments" and "from_date" in d:
        rows = rows.filter(**{field + "__gte": start})
    if name != "Payments" and "to_date" in d:
        rows = rows.filter(**{field + "__lte": end})
    if name == "Resignations":
        rows = rows.filter(kind="resignation")
    if name == "Serving notice":
        rows = rows.filter(status="notice")
    if name == "Pending approvals":
        rows = rows.filter(status__in=["manager", "hr", "management"])
    if name == "Interview status":
        counts = Counter(ctx.rows(m.ExitInterview).filter(case__in=rows).values_list("status", flat=True))
        return [["Status", "Total"], *counts.items()]
    if name == "Pending handover":
        items = (
            ctx.rows(m.ExitHandover).filter(case__in=rows, kind="general").exclude(status__in=["cleared", "cancelled"])
        )
        return [["Case", "Due", "Status"], *items.values_list("case__code", "due", "status")]
    if name in ("Asset clearance", "Clearance"):
        items = ctx.rows(m.ExitClearance).filter(case__in=rows)
        if name == "Asset clearance":
            items = items.filter(category="it")
        return [
            ["Case", "Category", "Status", "Amount"],
            *items.values_list("case__code", "category", "status", "amount"),
        ]
    if name == "Waivers":
        return [
            ["Case", "Days", "Status"],
            *ctx.rows(m.NoticeAdjustment).filter(case__in=rows).values_list("case__code", "waiver", "status"),
        ]
    current = ctx.rows(m.FinalSettlement).filter(case__in=rows).exclude(status="superseded")
    prefix = {
        "Leave encashment": "leave:",
        "Gratuity": "gratuity",
        "Loan recovery": "loan:",
        "Notice recovery": "notice",
    }
    if name in prefix:
        items = ctx.rows(m.SettlementComponent).filter(settlement__in=current, source__startswith=prefix[name])
        return [["Case", "Amount"], *items.values_list("settlement__case__code", "value")]
    if name == "Settlements":
        return [["Case", "Net", "Status"], *current.values_list("case__code", "net", "status")]
    payments = ctx.rows(m.SettlementPayment).filter(settlement__in=current)
    if name == "Payments":
        if "from_date" in d:
            payments = payments.filter(paid__gte=start)
        if "to_date" in d:
            payments = payments.filter(paid__lte=end)
        return [
            ["Case", "Date", "Amount", "Mode", "Status"],
            *payments.values_list("settlement__case__code", "paid", "amount", "mode", "status"),
        ]
    if name == "Outstanding":
        return [
            ["Case", "Net", "Remaining"],
            *[
                [
                    s.case.code,
                    s.net,
                    abs(s.net) - sum(p.amount for p in payments.filter(settlement=s, status="matched")),
                ]
                for s in current.filter(status__in=["approved", "partial"])
            ],
        ]
    return [
        ["Case", "Employee", "Kind", "Last day", "Status"],
        *[[c.code, str(c.employee), c.kind, c.last, c.status] for c in rows],
    ]
