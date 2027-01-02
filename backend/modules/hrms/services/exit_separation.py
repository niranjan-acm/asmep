import json
from datetime import timedelta
from uuid import uuid4

from django.db import transaction

from modules.hrms import models as m
from modules.hrms.services.compliance_document import protect
from modules.hrms.services.exit_attachment import attach, evidence
from modules.hrms.services.exit_master import check, find, permit


def notice(submitted, days, counting):
    start = submitted + timedelta(days=int(counting == "next_day" and days > 0))
    return start, start + timedelta(days=max(0, days - 1))


def shortfall(case):
    return max(0, (case.expected - case.last).days - case.waived)


def schedule(ctx, case):
    grant = getattr(ctx.actor, "active_assignment", None)
    closure = ctx.rows(m.ExitAccessClosure).filter(case=case).first() or m.ExitAccessClosure(
        company=ctx.company, case=case
    )
    closure.due = case.last + timedelta(days=1)
    closure.actor = ctx.actor.pk
    closure.grant = grant.pk if grant else None
    closure.status = "scheduled"
    ctx.save(closure, "schedule")


def initialize(ctx, case):
    schedule(ctx, case)
    for index, model in [(3, m.ExitChecklist), (4, m.ExitClearance)]:
        for master in ctx.active(index):
            rule = master.settings
            extra = {"category": rule["category"]} if index == 4 else {}
            ctx.save(
                model(
                    company=ctx.company,
                    case=case,
                    title=master.title,
                    mandatory=rule["mandatory"] == "Yes",
                    due=case.last - timedelta(days=rule["due_days"]),
                    status="pending",
                    **extra,
                ),
                "generate",
            )
    if case.rules["interview"] == "Yes":
        check(case.rules["questions"], "Configure interview questions before submitting the exit.")
        ctx.save(m.ExitInterview(company=ctx.company, case=case, status="pending"), "invite")


def create(ctx):
    d = ctx.data
    employee = find(ctx.staff.select_for_update(), d["employee"]) if ctx.index != 10 else ctx.me
    check(employee and ctx.staff.filter(pk=employee.pk).exists(), "Select an active employee.")
    if ctx.index != 10:
        permit(employee.user_id != ctx.actor.pk)
    kind = d["kind"]
    permit(
        kind
        in {
            10: ["resignation"],
            15: ["termination", "mutual", "death", "probation"],
            16: ["retirement"],
            17: ["absconding"],
            18: ["contract"],
        }[ctx.index]
    )
    check(
        not ctx.rows(m.EmployeeSeparation)
        .filter(employee=employee)
        .exclude(status__in=["rejected", "withdrawn", "closed"])
        .exists(),
        "An exit case already exists.",
    )
    reason = ctx.master(1, "reason")
    type_row = find(ctx.active(0), reason.settings["type_id"])
    check(type_row.settings["kind"] == kind, "Select a matching separation reason.")
    check(employee.date_of_joining <= d["submitted"] <= ctx.day and d["requested"] >= d["submitted"])
    if kind == "contract":
        check(
            employee.contract_end_date and employee.contract_end_date == d["requested"], "Check the contract end date."
        )
    policy = ctx.master(2, "policy")
    rules = {**type_row.settings, **policy.settings}
    check(rules["mandatory"] != "Yes" or d.get("pdf"), "Attach the required separation PDF.")
    days = employee.notice_period_days
    days = (days if days is not None else rules["days"]) if rules["notice"] == "Yes" else 0
    check(0 <= days <= 3650)
    start, end = notice(d["submitted"], days, rules["counting"])
    rules.update(submitted=str(d["submitted"]), questions=[str(q.pk) for q in ctx.active(5)])
    case = ctx.save(
        m.EmployeeSeparation(
            company=ctx.company,
            employee=employee,
            author=ctx.actor.pk,
            kind=kind,
            reason=reason,
            code="EXIT-" + uuid4().hex[:12].upper(),
            policy=policy,
            notice_start=start,
            expected=end,
            days=days,
            requested=d["requested"],
            previous=employee.status,
            rules=rules,
            status="draft" if ctx.index == 10 else "hr",
            details=protect(json.dumps({k: d.get(k, "") for k in ("details", "email", "phone")})),
        )
    )
    attach(ctx, case)


def adjust(ctx):
    d = ctx.data
    if ctx.op == "request":
        case = find(ctx.rows(m.EmployeeSeparation).filter(status="notice"), d["case"])
        permit(ctx.manager or ctx.me == case.employee)
        check(ctx.day <= case.last and d["requested"] >= ctx.day)
        check(d["waiver"] <= max(0, (case.expected - d["requested"]).days))
        check(not ctx.rows(m.NoticeAdjustment).filter(case=case, status="pending").exists())
        ctx.save(
            m.NoticeAdjustment(
                company=ctx.company,
                case=case,
                requested=d["requested"],
                waiver=d["waiver"],
                author=ctx.actor.pk,
                status="pending",
                note=protect(d["note"]),
            )
        )
        return
    item = find(ctx.rows(m.NoticeAdjustment).filter(status="pending", case__status="notice"), d["id"])
    case = item.case
    ctx.independent(case)
    permit(item.author != ctx.actor.pk)
    if ctx.op == "approve":
        check(ctx.day <= min(case.last, item.requested))
        delta = item.requested - case.last
        for model in (m.ExitChecklist, m.ExitClearance):
            for task in ctx.rows(model).filter(case=case).exclude(status__in=["cleared", "exempt"]):
                task.due += delta
                ctx.save(task, "reschedule")
        case.last, case.waived = item.requested, item.waiver
        schedule(ctx, case)
        ctx.save(case, "adjust")
        item.status = "approved"
    else:
        item.status = "rejected"
    ctx.save(item)


@transaction.atomic
def handle(*, ctx):
    d, op = ctx.data, ctx.op
    if op in ("draft", "initiate"):
        return create(ctx)
    if ctx.index == 14:
        return adjust(ctx)
    case = find(ctx.rows(m.EmployeeSeparation), d["id"])
    if ctx.index == 10:
        permit(case.kind == "resignation")
    emp = case.employee
    before = case.status
    if op == "download":
        permit(ctx.manager or ctx.me == emp)
        return evidence(ctx, case)
    if op in ("submit", "resubmit"):
        permit(ctx.me == emp and case.kind == "resignation")
        check(before == ("draft" if op == "submit" else "returned"))
        if op == "resubmit":
            check(d["requested"] >= ctx.day)
            case.last = None
            case.rules.pop("endorser", None)
            case.requested = d["requested"]
            case.details = protect(json.dumps({"details": d["details"]}))
        case.status = "manager" if emp.reports_to_id else "hr"
    elif ctx.index == 12:
        check(case.kind == "resignation")
        if op == "withdraw":
            permit(ctx.me == emp)
            check(not case.last or ctx.day <= case.last, "The withdrawal deadline has passed.")
            check(before in ("draft", "returned", "manager", "hr", "management", "notice"))
            case.prior = before
            case.status = "withdrawn" if before in ("draft", "returned") else "withdrawing"
        else:
            ctx.independent(case)
            check(before == "withdrawing")
            case.status = "withdrawn" if op == "approve" else case.prior
            if case.status == "withdrawn":
                for model in (
                    m.ExitAccessClosure,
                    m.ExitChecklist,
                    m.ExitHandover,
                    m.ExitClearance,
                    m.NoticeAdjustment,
                    m.ExitInterview,
                ):
                    for item in ctx.rows(model).filter(case=case):
                        item.status = "cancelled"
                        ctx.save(item, "withdraw")
    else:
        ctx.independent(case)
        permit(case.author != ctx.actor.pk)
        check(before in ("manager", "hr", "management"))
        if op in ("recommend", "retain"):
            permit(ctx.me and emp.reports_to_id == ctx.me.pk)
            check(before == "manager")
            case.status = "hr"
        elif op in ("reject", "return"):
            check(op == "reject" or case.kind == "resignation")
            case.status = "rejected" if op == "reject" else "returned"
        elif op == "endorse":
            check(before == "hr" and case.rules["management"] == "Yes")
            check(d["last"] >= case.requested or d["last"] >= case.notice_start)
            case.rules["endorser"] = str(ctx.actor.pk)
            case.last = d["last"]
            case.status = "management"
        else:
            check(before == ("management" if case.rules["management"] == "Yes" else "hr"))
            permit(case.rules.get("endorser") != str(ctx.actor.pk))
            check(str(d["last"]) >= case.rules["submitted"] and (not case.last or case.last == d["last"]))
            case.last = d["last"]
            case.status = "notice"
            initialize(ctx, case)
    ctx.save(case, before=before)
