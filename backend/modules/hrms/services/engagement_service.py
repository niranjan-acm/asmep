from datetime import date, datetime
from zoneinfo import ZoneInfo

from django.db import transaction

from kernel.common.exceptions import DomainError
from modules.hrms import models as m
from modules.hrms.access import engagement_rights, get_employee
from modules.hrms.selectors.company_policy import staff
from modules.hrms.services import (
    engagement_announcement,
    engagement_budget,
    engagement_event,
    engagement_expense,
    engagement_master,
    engagement_survey,
)
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.engagement_calculation import money
from modules.hrms.services.engagement_master import CODES, MENUS, Context, check, find, permit

OPTIONS = {
    "priority": ["normal", "important", "urgent"],
    "scope": ["company", "branch", "department", "designation", "grade", "employee"],
    "basis": ["fixed", "employee", "payroll"],
    "question_type": ["single", "multiple", "rating", "yes_no", "text"],
    "format": ["Excel", "PDF"],
    "anonymous": ["No", "Yes"],
    "birthday": ["No", "Yes"],
    "anniversary": ["No", "Yes"],
}


def verb(op):
    if op in ("history", "download", "results", "export", "certificate", "read_notice"):
        return "view"
    if op in ("approve", "review", "return", "reject", "pay", "publish", "close", "accept", "complete"):
        return "approve"
    if op == "deactivate":
        return "delete"
    if op in ("change", "adjust", "edit", "allocate", "cancel", "archive", "present", "absent", "preferences"):
        return "edit"
    return "add"


def commands(ctx, rights):
    result = {}
    for spec in MENUS[CODES[ctx.index]][1]:
        action, *fields = spec.split()
        op = action.lstrip("+@")
        if verb(op) not in rights:
            continue
        if action.startswith("+") and not ctx.me and not (ctx.manager and op in ("download", "certificate")):
            continue
        if not ctx.manager and not action.startswith(("+", "@")):
            continue
        result[op] = fields
    return result


def validate(ctx, fields, payload):
    values = {}
    for field in fields:
        key = field.rstrip("?")
        value = payload.get(key, "")
        if key == "answers":
            check(isinstance(value, dict))
            values[key] = value
            continue
        check(isinstance(value, str), "Check " + key)
        value = value.strip()
        if not value and field.endswith("?"):
            continue
        limit = {
            "pdf": 6990508,
            "details": 8000,
            "response": 4000,
            "note": 2000,
            "feedback": 2000,
            "options": 2000,
            "months": 500,
        }
        check(value and len(value) <= limit.get(key, 180), "Check " + key)
        if key in OPTIONS:
            check(value in OPTIONS[key])
            if key in ("anonymous", "birthday", "anniversary"):
                value = value == "Yes"
        elif key in ("start", "end", "effective", "incurred", "billed", "paid", "from_date", "to_date"):
            try:
                value = date.fromisoformat(value)
            except ValueError as exc:
                raise DomainError("Invalid date.") from exc
            check(1900 <= value.year <= 9998)
        elif key in ("start_time", "end_time", "deadline"):
            try:
                value = datetime.fromisoformat(value)
                check(value.tzinfo is None and 1900 <= value.year <= 9998)
                value = value.replace(tzinfo=ZoneInfo(ctx.company.timezone))
            except ValueError as exc:
                raise DomainError("Check event time.") from exc
        elif key in ("payroll", "rate", "reserve", "base", "price", "estimate", "amount", "approved", "ceiling"):
            value = money(value)
        elif key in ("headcount", "quantity", "frequency", "month", "capacity", "score", "minimum"):
            check(value.isascii() and value.isdigit() and len(value) <= 9, "Enter a whole number.")
            value = int(value)
        values[key] = value
    return values


@transaction.atomic
def execute(*, actor, resource: str, menu: str, op: str, company=None, payload=None):
    from modules.hrms.selectors.engagement import history, workspace
    from modules.hrms.services.engagement_export import export

    permit(
        menu in MENUS
        and (
            MENUS[menu][0] == resource
            or (resource == "engagement-budget-lines" and menu == "annual-budgets" and op in ("read", "line"))
        )
    )
    rights, manager = engagement_rights(actor=actor, menu=menu)
    permit("view" in rights)
    me = get_employee(actor)
    companies = m.Company.objects.all().order_by("name", "pk")
    if not manager:
        permit(me)
        companies = companies.filter(pk=me.company_id)
    options = [[str(c.pk), c.name] for c in companies]
    check(options and (company or op == "read"), "Choose a company.")
    if op != "read":
        companies = companies.select_for_update()
    selected = find(companies, company or options[0][0])
    day = today(selected)
    if me and not staff(selected, day).filter(pk=me.pk).exists():
        me = None
    permit(manager or me)
    ctx = Context(actor, selected, day, me, manager, CODES.index(menu), op, {})
    allowed = commands(ctx, rights)
    if op == "read":
        return workspace(ctx, allowed, options, OPTIONS)
    permit(op in allowed)
    ctx.data = validate(ctx, allowed[op], payload or {})
    if op == "history":
        return history(ctx)
    if op == "export":
        return export(ctx=ctx)
    if ctx.index < 5:
        service = engagement_master
    elif ctx.index <= 9:
        service = engagement_budget
    elif ctx.index <= 15:
        service = engagement_event
    elif ctx.index <= 17:
        service = engagement_expense
    elif ctx.index == 23:
        service = engagement_survey
    else:
        service = engagement_announcement
    return service.handle(ctx=ctx) or {"ok": True}
