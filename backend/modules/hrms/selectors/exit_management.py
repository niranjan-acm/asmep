import json
from collections import Counter
from decimal import Decimal

from kernel.contracts.projects import projects
from modules.hrms import models as m
from modules.hrms.selectors.exit_reports import catalogue
from modules.hrms.services.compliance_document import reveal
from modules.hrms.services.exit_clearance import handovers, interview, tasks
from modules.hrms.services.exit_document import TYPES, documents
from modules.hrms.services.exit_master import MASTERS, OPTIONS, audit, cases, find
from modules.hrms.services.exit_separation import shortfall
from modules.hrms.services.exit_settlement import lines, settlements

KINDS = {
    10: ["resignation"],
    12: ["resignation"],
    15: ["termination", "mutual", "death", "probation"],
    16: ["retirement"],
    17: ["absconding"],
    18: ["contract"],
}


def visible(ctx):
    rows = cases(ctx).select_related("employee", "reason")
    if ctx.index in KINDS:
        rows = rows.filter(kind__in=KINDS[ctx.index])
    if ctx.index == 11:
        rows = rows.exclude(status="draft")
    return rows


def history(ctx):
    if ctx.index < 9:
        rows = ctx.rows(MASTERS[ctx.index])
    elif ctx.index in (28, 34):
        rows = settlements(ctx)
    else:
        rows = visible(ctx)
    row = find(rows, ctx.data["id"])
    audit(ctx.actor, row, "history")
    return {
        "history": [
            dict(
                action=h.action,
                date=h.created_at,
                actor=str(h.actor)[:8] if ctx.manager else "",
                note=reveal(h.note) if ctx.manager else h.after,
            )
            for h in ctx.rows(m.ExitApprovalHistory).filter(target=row.pk).order_by("created_at")
        ]
    }


def label(case):
    return f"{case.code} · {case.employee}"


def choices(ctx, commands):
    fields = {key.rstrip("?") for spec in commands.values() for key in spec}
    i = ctx.index
    result = {key: [[v, v] for v in values] for key, values in OPTIONS.items() if key in fields}
    if "kind" in fields and i in KINDS:
        result["kind"] = [[v, v] for v in KINDS[i]]
    for key, index in {
        "type_id": 0,
        "reason": 1,
        "policy": 6 if i == 28 else 2,
        "gratuity_policy": 7,
        "template": 8,
    }.items():
        if key not in fields:
            continue
        records = ctx.active(index)
        if key == "template":
            records = records.filter(settings__document__in=TYPES[i])
        if key == "reason":
            types = ctx.active(0).filter(settings__kind__in=KINDS[i])
            records = records.filter(settings__type_id__in=[str(t.pk) for t in types])
        result[key] = [[str(r.pk), f"{r.code} · {r.title} (v{r.version})"] for r in records]
    if "case" in fields:
        rows = visible(ctx)
        if i in (14, 20, 21, 22):
            rows = rows.filter(status="notice")
        elif i == 28:
            rows = rows.filter(status__in=["notice", "departed"])
        result["case"] = [[str(c.pk), label(c)] for c in rows]
    for key in fields & {"employee", "owner", "recipient"}:
        staff = ctx.rows(m.Employee) if i == 41 else ctx.staff
        result[key] = [[str(e.pk), str(e)] for e in staff]
    if "project" in fields:
        branches = visible(ctx).filter(status="notice").values_list("employee__branch_id", flat=True).distinct()
        result["project"] = sorted(
            {tuple(p) for b in branches for p in projects.get().employee_project_options(ctx.company.pk, b)}
        )
    if "source" in fields:
        result["source"] = [
            [str(s.pk), f"{label(s.case)} · {s.title} · {s.direction} {s.amount} · {s.reference} · {s.status}"]
            for s in ctx.rows(m.SettlementSource)
        ]
    if "settlement" in fields:
        result["settlement"] = [
            [str(s.pk), f"{label(s.case)} · Net {s.net}"]
            for s in settlements(ctx).filter(status__in=["approved", "partial"])
        ]
    if "report" in fields:
        result["report"] = [[name, name] for name in catalogue(ctx)]
        result["department"] = [[str(d.pk), d.name] for d in ctx.rows(m.Department)]
    return result


def listed(ctx):
    i = ctx.index
    if i < 9:
        for r in ctx.rows(MASTERS[i]).order_by("code", "-version"):
            yield dict(
                id=str(r.pk),
                title=r.title,
                code=r.code,
                version=r.version,
                effective=r.effective,
                status=("approved" if r.approved else "draft") if r.active else "inactive",
                **r.settings,
            )
        return
    if i == 41:
        for name in catalogue(ctx):
            yield dict(id=name, title=name)
        return
    if i in (9, 10, 11, 12, 13, 15, 16, 17, 18, 40):
        for c in visible(ctx).order_by("-created_at"):
            row = dict(
                id=str(c.pk),
                title=label(c),
                status=c.status,
                kind=c.kind,
                submitted=c.rules["submitted"],
                requested=c.requested,
                notice_start=c.notice_start,
                days=c.days,
                expected=c.expected,
                last=c.last,
                waived=c.waived,
                shortfall=shortfall(c) if c.last else None,
            )
            if i == 11:
                row["management"] = c.rules["management"]
            if i in (10, 11, 15, 16, 17, 18) and (ctx.manager or ctx.me == c.employee):
                row.update(reason=c.reason.title, **json.loads(reveal(c.details)))
            yield row
        return
    if 28 <= i <= 34:
        for s in settlements(ctx).select_related("case__employee").order_by("-created_at"):
            row = dict(id=str(s.pk), title=label(s.case), status=s.status, version=s.version)
            if i in (28, 34):
                row.update(gross=str(s.gross), recovery=str(s.recovery), net=str(s.net))
            else:
                items = lines(ctx, s)
                if i == 29:
                    row["amount"] = str(
                        sum((Decimal(v) if kind == "earning" else -Decimal(v) for _, _, v, kind in items), 0)
                    )
                else:
                    row["amount"] = str(sum((Decimal(item[2]) for item in items), 0))
            yield row
        return
    if i in TYPES:
        records = documents(ctx).defer("content")
    elif i == 14:
        records = ctx.rows(m.NoticeAdjustment).filter(case__in=cases(ctx))
    elif i in (19, 23, 24, 25):
        records = tasks(ctx)
    elif i in (20, 21, 22):
        records = handovers(ctx)
    elif i == 26:
        records = interview(ctx)
    elif i == 35:
        records = ctx.rows(m.SettlementPayment)
    else:
        records = ctx.rows(m.ExitAccessClosure)
    for item in records.order_by("-created_at"):
        case = item.settlement.case if i == 35 else item.case
        row = dict(id=str(item.pk), title=label(case), status=item.status)
        for field in (
            "due",
            "mandatory",
            "category",
            "version",
            "kind",
            "requested",
            "waiver",
            "paid",
            "mode",
            "reference",
        ):
            if hasattr(item, field):
                row[field] = getattr(item, field)
        for field in ("owner", "recipient", "amount", "project"):
            if hasattr(item, field):
                row[field] = str(getattr(item, field) or "")
        if hasattr(item, "title"):
            row["task"] = item.title
        if hasattr(item, "details"):
            row["details"] = reveal(item.details)
        if hasattr(item, "note"):
            row["note"] = reveal(item.note)
        if i == 26:
            row["questions"] = [
                dict(
                    id=str(q.pk),
                    title=q.title,
                    kind=q.settings["question_type"],
                    options=[v.strip() for v in q.settings.get("options", "").split(",") if v.strip()],
                )
                for q in ctx.rows(m.ExitInterviewQuestion).filter(pk__in=case.rules["questions"])
            ]
            if ctx.manager and item.status in ("submitted", "reviewed"):
                row["answers"] = "\n".join(
                    f"{r.question.title} · {reveal(r.answer)}"
                    for r in ctx.rows(m.ExitInterviewResponse).filter(interview=item)
                )
        yield row


def workspace(ctx, commands, options):
    rows = list(listed(ctx))
    cards = dict(Counter(r["status"] for r in rows)) if ctx.index == 9 else {}
    if ctx.index == 9:
        cards["overdue_closures"] = sum(1 for r in rows if r["status"] == "notice" and r["last"] < ctx.day)
    return dict(
        company=str(ctx.company.pk),
        companies=options,
        today=ctx.day,
        commands=commands,
        choices=choices(ctx, commands),
        rows=rows,
        cards=cards,
        manager=ctx.manager,
    )
