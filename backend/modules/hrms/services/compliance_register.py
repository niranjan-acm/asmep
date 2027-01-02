"""Allowlisted commands shared by the API, service checks and form descriptions."""

from dataclasses import dataclass
from datetime import date

from django.db import transaction

from modules.hrms import models as m
from modules.hrms.access import compliance_access, get_employee
from modules.hrms.selectors.company_policy import SCOPES, staff
from modules.hrms.services import (
    company_policy,
    compliance_calendar,
    compliance_committee,
    compliance_master,
    compliance_statutory,
    confidential_case,
    disciplinary,
    grievance,
)
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.compliance_master import MASTERS, MENUS, find, permit, require

COMMANDS = {
    "policy-category-master": "create code title effective|edit id title effective|deactivate id|history id",
    "notice-template-master": (
        "create code title effective template|edit id title effective template|deactivate id|history id"
    ),
    "compliance-dashboard": "",
    "company-policies": "create title category kind",
    "policy-versions": "version policy effective pdf|history id|download id",
    "policy-documents": "download id",
    "policy-approval": "download id|approve id|return id note|reject id note|history id",
    "policy-publishing": "publish id|withdraw id note|download id",
    "policy-assignment": "assign version scope value? days|refresh",
    "acknowledgements": "",
    "my-policies": "open id|acknowledge id digest",
    "compliance-calendar": "remind id",
    "compliance-register": "create title category kind frequency employee due|reassign id employee|history id",
    "statutory-forms": (
        "submit form employee? joining? reference receipt pdf|download id|verify id|return id note|history id"
    ),
    "compliance-submission": "submit id receipt pdf|download id|verify id|return id note|history id",
    "compliance-renewal": "renew id due",
    "employee-grievance": (
        "file category note pdf?|reply id note|escalate id note|reopen id note|download id|history id"
    ),
    "grievance-resolution": "assign id employee|investigate id note|resolve id note|download id|history id",
    "disciplinary-action": "record employee category incident note|decide id note|close id note|history id",
    "show-cause-notice": (
        "draft incident_id template_id due note|issue id|withdraw id note|reply id note|download id|history id"
    ),
    "warning-letters": (
        "draft incident_id template_id due note|issue id|withdraw id note|reply id note|download id|history id"
    ),
    "committee-management": "propose committee employee start end role|approve id|revoke id",
    "confidential-posh-workflow": (
        "file committee respondent note|appoint id member"
        "|remove id member|evidence id pdf|download id evidence|investigate id note|close id note|history id"
    ),
    "compliance-reports": "export report format",
}
PERSONAL = {"my-policies", "employee-grievance", "confidential-posh-workflow"}
SHARED = {"statutory-forms", "compliance-submission", "show-cause-notice", "warning-letters", "grievance-resolution"}
PERSONAL_OPS = {
    "statutory-forms": {"submit", "download", "history"},
    "compliance-submission": {"submit", "download", "history"},
    "grievance-resolution": {"investigate", "resolve", "download", "history"},
    "show-cause-notice": {"reply", "download", "history"},
    "warning-letters": {"reply", "download", "history"},
}


def verb(op):
    if op in ("history", "open", "download", "export", "read"):
        return "view"
    if op in (
        "approve",
        "reject",
        "return",
        "verify",
        "publish",
        "withdraw",
        "issue",
        "decide",
        "close",
        "appoint",
        "remove",
        "revoke",
    ):
        return "approve"
    if op in ("edit", "refresh", "reassign", "investigate", "resolve", "renew", "reopen", "escalate"):
        return "edit"
    if op == "deactivate":
        return "delete"
    return "add"


@dataclass
class Context:
    actor: object
    menu: str
    company: m.Company
    day: date
    me: m.Employee | None
    admin: bool
    op: str
    data: dict

    def rows(self, model):
        return model.objects.filter(company=self.company)

    @property
    def staff(self):
        return staff(self.company, self.day)


def commands(ctx):
    menu = ctx.menu
    key = MASTERS[0] if menu in MASTERS[:-1] else menu
    result = {}
    rights = {}
    for command in COMMANDS[key].split("|"):
        if not command:
            continue
        name, *fields = command.split()
        if not ctx.admin and menu in SHARED and name not in PERSONAL_OPS[menu]:
            continue
        action = verb(name)
        if action not in rights:
            rights[action] = compliance_access(actor=ctx.actor, menu=menu, action=action, personal=not ctx.admin)
        if rights[action]:
            if menu == "statutory-forms" and not ctx.admin and name == "submit":
                fields.remove("employee?")
            result[name] = fields
    return result


def validate(fields, payload):
    data = {}
    for field in fields:
        key = field.rstrip("?")
        value = payload.get(key, "")
        require(isinstance(value, str), "Check " + key)
        value = value.strip()
        if not value and field.endswith("?"):
            continue
        limit = {"pdf": 6990508, "note": 8000, "template": 8000, "code": 60}.get(key, 180)
        require(value and len(value) <= limit, "Check " + key)
        if key in {"incident", "effective", "due", "start", "end"}:
            try:
                value = date.fromisoformat(value)
            except ValueError as exc:
                raise compliance_master.DomainError("Check the date.") from exc
            require(value.year < 9999)
        if key == "days":
            require(value.isascii() and value.isdigit() and 1 <= int(value) <= 3650, "Use 1 to 3650 days.")
            value = int(value)
        if key == "scope":
            require(value in SCOPES)
        if key == "role":
            require(value in ("member", "chair"))
        data[key] = value
    return data


@transaction.atomic
def execute(*, actor, resource: str, menu: str, op: str, company=None, payload=None):
    from modules.hrms.selectors.compliance import history, workspace
    from modules.hrms.services.compliance_export import export

    permit(menu in MENUS and MENUS[menu] == resource)
    admin = menu not in PERSONAL and compliance_access(actor=actor, menu=menu, action="view")
    me = get_employee(actor)
    companies = m.Company.objects.all().order_by("name", "pk")
    if not admin:
        permit(
            me
            and (menu in PERSONAL | SHARED)
            and compliance_access(actor=actor, menu=menu, action="view", personal=True)
        )
        companies = companies.filter(pk=me.company_id)
    options = [[str(c.pk), c.name] for c in companies]
    require(options, "No company available.")
    require(company or op == "read", "Choose a company.")
    if op != "read" or menu == "confidential-posh-workflow":
        companies = companies.select_for_update()
    selected = find(companies, company or options[0][0])
    day = today(selected)
    if not admin:
        permit(staff(selected, day).filter(pk=me.pk).exists())
    ctx = Context(actor, menu, selected, day, me, admin, op, {})
    allowed = commands(ctx)
    if op == "read":
        return workspace(ctx, allowed, options)
    permit(op in allowed)
    ctx.data = validate(allowed[op], payload or {})
    if op == "history":
        return history(ctx)
    if op == "export":
        return export(ctx=ctx)
    if menu in MASTERS:
        service = compliance_master
    elif menu == "confidential-posh-workflow":
        service = confidential_case
    elif menu == "committee-management":
        service = compliance_committee
    elif menu == "statutory-forms":
        service = compliance_statutory
    elif menu in ("employee-grievance", "grievance-resolution"):
        service = grievance
    elif menu in ("disciplinary-action", "show-cause-notice", "warning-letters"):
        service = disciplinary
    elif menu.startswith("compliance-"):
        service = compliance_calendar
    else:
        service = company_policy
    return service.handle(ctx=ctx) or {"ok": True}
