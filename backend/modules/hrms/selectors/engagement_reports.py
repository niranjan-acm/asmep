from modules.hrms import models as m
from modules.hrms.access import engagement_rights
from modules.hrms.services.engagement_master import CODES, check, permit, uid

# Only export non-private projections. Each report also requires its source menu.
REPORTS = {
    "Annual Budget": (6, m.EngagementBudget, "code version start headcount base reserve status"),
    "Monthly Allocation": (
        7,
        m.EngagementBudgetPhasing,
        "line__budget__code line__budget__version line__title month amount",
    ),
    "Category Budget": (6, m.EngagementBudgetLine, "budget__code budget__version category__title title amount"),
    "Budget vs Actual": (18, m.EngagementBudgetLine, "budget__code budget__version title amount"),
    "Expense Register": (16, m.EngagementExpense, "event__title code vendor invoice incurred amount approved status"),
    "Pending Expense Approval": (17, m.EngagementExpense, "event__title code vendor incurred amount status"),
    "Event Register": (10, m.EngagementEvent, "title venue start end capacity status"),
    "Event Participation": (14, m.EngagementEventParticipant, "event__title employee__employee_code status attendance"),
    "Event Feedback": (15, m.EngagementEventParticipant, "event__title score"),
    "Department Engagement": (14, m.EngagementEventParticipant, "employee__department__name event__title attendance"),
    "Festival Expense": (16, m.EngagementExpense, "event__title code incurred amount approved status"),
    "Rewards and Recognition": (21, m.EngagementRecognition, "employee__employee_code kind__title status"),
    "Survey Summary": (23, m.EngagementSurvey, "title start end status"),
    "Suggestion Status": (24, m.EngagementSuggestion, "created_at status"),
    "Employee Welfare": (25, m.EngagementWelfare, "title start end status"),
}


def permitted(ctx, index):
    rights, manager = engagement_rights(actor=ctx.actor, menu=CODES[index])
    return manager and "view" in rights


def catalogue(ctx):
    return [name for name, (index, _, _) in REPORTS.items() if permitted(ctx, index)]


def actual(ctx, line):
    return sum(
        b.approved
        for b in ctx.rows(m.EngagementExpense).filter(event__line__key=line.key, status__in=["approved", "paid"])
    )


def report(ctx):
    d = ctx.data
    name = d["report"]
    permit(name in REPORTS)
    index, model, fields = REPORTS[name]
    permit(permitted(ctx, index))
    rows = ctx.rows(model)
    if name == "Pending Expense Approval":
        rows = rows.filter(status="submitted")
    if name == "Festival Expense":
        rows = rows.filter(event__festival=True)
    if name == "Event Feedback":
        rows = rows.filter(score__gt=0)
    if name == "Budget vs Actual":
        rows = rows.filter(budget__status__in=["active", "closed"])
    if name == "Employee Welfare":
        rows = rows.exclude(parent=None)
    keys = fields.split()
    if d.get("status"):
        check("status" in keys, "Status is unavailable for this report.")
        rows = rows.filter(status=d["status"])
    if d.get("department"):
        check(index in (14, 15, 21, 25), "Choose a participant report for department filtering.")
        rows = rows.filter(employee__department_id=uid(d["department"]))
    if d.get("category"):
        prefix = {
            m.EngagementBudgetLine: "",
            m.EngagementBudgetPhasing: "line__",
            m.EngagementEvent: "line__",
            m.EngagementExpense: "event__line__",
            m.EngagementEventParticipant: "event__line__",
        }.get(model)
        check(prefix is not None, "Choose a line or event report for category filtering.")
        rows = rows.filter(**{prefix + "category_id": uid(d["category"])})
    date_key = {
        m.EngagementBudgetLine: "budget__start",
        m.EngagementBudgetPhasing: "month",
        m.EngagementEvent: "start__date",
        m.EngagementExpense: "incurred",
        m.EngagementEventParticipant: "event__start__date",
    }.get(model, "start" if "start" in keys else "created_at__date")
    if d.get("financial_year"):
        from modules.hrms.services.engagement_calculation import month_at

        start = next(
            (
                day
                for day in ctx.rows(m.EngagementBudget).values_list("start", flat=True)
                if str(day) == d["financial_year"]
            ),
            None,
        )
        check(start, "Choose a configured financial year.")
        rows = rows.filter(**{date_key + "__gte": start, date_key + "__lt": month_at(start, 12)})
    for key, operator in (("from_date", "gte"), ("to_date", "lte")):
        if key in d:
            rows = rows.filter(**{date_key + "__" + operator: d[key]})
    header = [key.replace("_", " ").title() for key in keys]
    if name == "Budget vs Actual":
        return [
            header + ["Actual", "Balance"],
            *[
                [line.budget.code, line.budget.version, line.title, line.amount, spent, line.amount - spent]
                for line in rows
                for spent in [actual(ctx, line)]
            ],
        ]
    if name == "Survey Summary":
        return [
            header + ["Participants"],
            *[
                [
                    row.title,
                    row.start,
                    row.end,
                    row.status,
                    ctx.rows(m.EngagementSurveyResponse).filter(survey=row, employee__isnull=False).count(),
                ]
                for row in rows
            ],
        ]
    return [header, *rows.values_list(*keys)]
