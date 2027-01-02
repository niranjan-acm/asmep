from django.db import transaction

from kernel.contracts.projects import projects
from modules.hrms import models as m
from modules.hrms.services.compliance_document import protect
from modules.hrms.services.exit_attachment import attach, evidence
from modules.hrms.services.exit_master import cases, check, find, permit


def tasks(ctx):
    if ctx.index == 19:
        rows = ctx.rows(m.ExitChecklist)
    else:
        rows = ctx.rows(m.ExitClearance)
        if ctx.index in (24, 25):
            rows = rows.filter(category="it" if ctx.index == 24 else "finance")
    return rows if ctx.manager else rows.filter(owner=ctx.me)


def handovers(ctx):
    from django.db.models import Q

    rows = ctx.rows(m.ExitHandover).filter(kind=["general", "knowledge", "project"][ctx.index - 20])
    if not ctx.manager:
        rows = rows.filter(Q(case__in=cases(ctx)) | Q(recipient=ctx.me))
    return rows


def handover(ctx):
    d, op = ctx.data, ctx.op
    if op == "create":
        case = find(cases(ctx).filter(status="notice"), d["case"])
        recipient = find(ctx.staff, d["recipient"])
        check(recipient != case.employee and ctx.day <= d["due"] <= case.last)
        project = None
        if ctx.index == 22:
            from modules.hrms.services.exit_master import uid

            project = uid(d["project"])
            check(
                projects.get().project_matches(project, ctx.company.pk, case.employee.branch_id)
                and projects.get().project_matches(project, ctx.company.pk, recipient.branch_id),
                "Select an eligible project.",
            )
        item = ctx.save(
            m.ExitHandover(
                company=ctx.company,
                case=case,
                title=d["title"],
                details=protect(d["details"]),
                due=d["due"],
                recipient=recipient,
                project=project,
                status="submitted",
                kind=["general", "knowledge", "project"][ctx.index - 20],
            )
        )
        attach(ctx, item)
        return
    row = find(handovers(ctx), d["id"])
    if op == "download":
        return evidence(ctx, row)
    check(row.case.status in ("notice", "departed"))
    if op == "approve":
        ctx.independent(row.case)
        check(row.status == "accepted")
        row.status = "cleared"
    elif op == "resubmit":
        permit(ctx.manager or row.case.employee == ctx.me)
        check(row.status == "returned")
        row.details = protect(d["details"])
        row.status = "submitted"
        attach(ctx, row)
    else:
        permit(row.recipient == ctx.me)
        check(row.status == "submitted")
        row.status = "accepted" if op == "accept" else "returned"
    ctx.save(row)


def interview(ctx):
    rows = ctx.rows(m.ExitInterview)
    if not ctx.manager:
        rows = rows.filter(case__employee=ctx.me)
    return rows


def answer(ctx):
    item = find(interview(ctx), ctx.data["id"])
    check(item.case.status in ("notice", "departed"))
    if ctx.op == "review":
        ctx.independent(item.case)
        check(item.status == "submitted")
        item.status = "reviewed"
    else:
        permit(item.case.employee == ctx.me)
        check(item.status == "pending")
        data = ctx.data["answers"]
        keys = item.case.rules["questions"]
        check(keys and set(data) == set(keys), "Answer every question.")
        for key in keys:
            question = find(ctx.rows(m.ExitInterviewQuestion), key)
            value = data[key]
            check(isinstance(value, str) and 0 < len(value.strip()) <= 2000)
            kind = question.settings["question_type"]
            options = [s.strip() for s in question.settings.get("options", "").split(",")]
            if kind == "rating":
                check(value in ("1", "2", "3", "4", "5"))
            if kind == "yes_no":
                check(value in ("Yes", "No"))
            if kind in ("single", "multiple"):
                check(all(v in options for v in value.split("|")) and (kind == "multiple" or "|" not in value))
            ctx.save(
                m.ExitInterviewResponse(company=ctx.company, interview=item, question=question, answer=protect(value)),
                "answer",
            )
        item.status = "submitted"
    ctx.save(item)


def cleared(ctx, case):
    for model in (m.ExitChecklist, m.ExitClearance):
        if (
            ctx.rows(model)
            .filter(case=case, mandatory=True)
            .exclude(status__in=["cleared", "exempt", "approved"])
            .exists()
        ):
            return False
    return not ctx.rows(m.ExitHandover).filter(case=case).exclude(status="cleared").exists()


@transaction.atomic
def handle(*, ctx):
    if ctx.index in (20, 21, 22):
        return handover(ctx)
    if ctx.index == 26:
        return answer(ctx)
    op, d = ctx.op, ctx.data
    item = find(tasks(ctx), d["id"])
    if op == "download":
        return evidence(ctx, item)
    check(item.case.status in ("notice", "departed") and item.status not in ("cleared", "exempt", "approved"))
    check(not ctx.rows(m.FinalSettlement).filter(case=item.case, status__in=["approved", "partial", "closed"]).exists())
    if op == "assign":
        check(item.status in ("pending", "assigned"))
        item.owner = find(ctx.staff, d["owner"])
        check(item.owner != item.case.employee or ctx.index == 19)
        item.status = "assigned"
    elif op == "exempt":
        ctx.independent(item.case)
        item.status = "exempt"
    elif op == "approve":
        ctx.independent(item.case)
        permit(item.owner != ctx.me)
        check(item.status == "outstanding")
        item.status = "approved"
    elif op == "clear" and ctx.index == 19:
        ctx.independent(item.case)
        check(item.status == "submitted")
        item.status = "cleared"
    else:
        permit(item.owner_id and item.owner == ctx.me)
        check(item.status == "assigned")
        item.status = {"submit": "submitted", "outstanding": "outstanding", "clear": "cleared"}[op]
        if op == "outstanding":
            check(d["amount"] > 0)
            item.amount = d["amount"]
        attach(ctx, item)
    item.note = protect(d.get("note", ""))
    ctx.save(item)
