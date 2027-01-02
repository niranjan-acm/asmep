from datetime import date
from decimal import Decimal, InvalidOperation

from django.db import transaction

from kernel.common.exceptions import DomainError
from modules.hrms import models as m
from modules.hrms.access import exit_rights, get_employee
from modules.hrms.services import (
    exit_access,
    exit_clearance,
    exit_document,
    exit_master,
    exit_separation,
    exit_settlement,
)
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.exit_master import CODES, MENUS, OPTIONS, Context, check, find, permit


def verb(op):
    if op in ("read", "history", "download", "source_file", "export", "breakdown"):
        return "view"
    if op in (
        "approve",
        "endorse",
        "reject",
        "return",
        "match",
        "exempt",
        "clear",
        "verify",
        "review",
        "approve_input",
        "reject_input",
        "issue",
        "process",
    ):
        return "approve"
    if op == "deactivate":
        return "delete"
    if op in ("assign", "revise", "resubmit"):
        return "edit"
    return "add"


def commands(ctx, rights):
    result = {}
    for spec in MENUS[CODES[ctx.index]][1]:
        raw, *fields = spec.split()
        op = raw.lstrip("+@")
        if not ctx.manager and not raw.startswith(("+", "@")):
            continue
        if raw.startswith("+") and not ctx.me and op not in ("request", "history", "download", "breakdown"):
            continue
        if verb(op) in rights:
            result[op] = fields
    return result


def validate(fields, values):
    data = {}
    for field in fields:
        key = field.rstrip("?")
        value = values.get(key, "")
        if key == "answers":
            check(isinstance(value, dict))
            data[key] = value
            continue
        check(isinstance(value, str), "Check " + key)
        value = value.strip()
        if not value and field.endswith("?"):
            continue
        limit = {"note": 4000, "details": 8000, "pdf": 6990508, "body": 8000, "options": 2000}.get(key, 180)
        check(value and len(value) <= limit, "Check " + key)
        if key in OPTIONS:
            check(value in OPTIONS[key])
        if key in ("days", "waiver", "due_days", "service_days"):
            check(value.isascii() and value.isdigit() and len(value) <= 5)
            value = int(value)
        if key in ("amount", "divisor", "factor", "ceiling"):
            try:
                check("e" not in value.lower())
                value = Decimal(value)
                check(value.is_finite() and 0 <= value < 10**16 and value.as_tuple().exponent >= -2)
            except InvalidOperation as exc:
                raise DomainError("Invalid amount.") from exc
            if key != "amount":
                value = str(value)
        if key in ("effective", "submitted", "requested", "last", "due", "paid", "from_date", "to_date"):
            try:
                value = date.fromisoformat(value)
                check(1900 <= value.year <= 9900)
            except ValueError as exc:
                raise DomainError("Check the date.") from exc
        data[key] = value
    return data


@transaction.atomic
def execute(*, actor, resource: str, menu: str, op: str, company=None, payload=None):
    from modules.hrms.selectors.exit_management import history, workspace
    from modules.hrms.services.exit_export import export

    permit(
        menu in MENUS
        and (
            MENUS[menu][0] == resource
            or (resource == "exit-settlement-components" and menu == "final-settlement" and op in ("read", "breakdown"))
        )
    )
    rights, manager = exit_rights(actor=actor, menu=menu)
    permit("view" in rights)
    me = get_employee(actor)
    companies = m.Company.objects.all().order_by("name", "pk")
    if not manager:
        permit(me and me.profile_status == "active" and me.status in ("active", "probation", "on_notice"))
        companies = companies.filter(pk=me.company_id)
    options = [[str(c.pk), c.name] for c in companies]
    check(options and (company or op == "read"), "Select a company.")
    if op != "read":
        companies = companies.select_for_update()
    selected = find(companies, company or options[0][0])
    if me and me.company_id != selected.pk:
        me = None
    ctx = Context(actor, selected, today(selected), me, manager, CODES.index(menu), op, {})
    allowed = commands(ctx, rights)
    if op == "read":
        return workspace(ctx, allowed, options)
    permit(op in allowed)
    ctx.data = validate(allowed[op], payload or {})
    i = ctx.index
    if op == "history":
        return history(ctx)
    if op == "export":
        return export(ctx=ctx)
    if i < 9:
        service = exit_master
    elif i <= 18:
        service = exit_separation
    elif i <= 26:
        service = exit_clearance
    elif i in exit_document.TYPES:
        service = exit_document
    elif i == 39:
        service = exit_access
    else:
        service = exit_settlement
    return service.handle(ctx=ctx) or {"ok": True}
