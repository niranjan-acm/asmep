from django.db import transaction
from django.db.models import Q

from modules.hrms import models as m
from modules.hrms.services.compliance_document import file_result, protect, render
from modules.hrms.services.engagement_document import attach, document
from modules.hrms.services.engagement_event import eligible, target
from modules.hrms.services.engagement_master import audit, check, find, permit


def visible(ctx, model):
    rows = ctx.rows(model)
    if ctx.manager:
        return rows
    if model in (m.EngagementRecognition, m.EngagementAppreciation):
        return rows.filter(Q(employee=ctx.me) | Q(author=ctx.actor.pk) | Q(status="approved"))
    if model == m.EngagementWelfare:
        return rows.filter(Q(employee=ctx.me) | Q(parent=None))
    return rows.filter(employee=ctx.me)


def announcement(ctx):
    d, op = ctx.data, ctx.op
    if op == "create":
        check(ctx.day <= d["start"] <= d["end"])
        row = ctx.save(
            m.EngagementAnnouncement(
                company=ctx.company,
                status="draft",
                author=ctx.actor.pk,
                **ctx.pick("title details start end"),
                **target(ctx),
            ),
            action="create_" + d.get("priority", "normal"),
        )
        attach(ctx, row)
        return
    row = find(ctx.rows(m.EngagementAnnouncement), d["id"])
    if op in ("publish", "archive"):
        check(row.status == ("draft" if op == "publish" else "published"))
        row.status = "published" if op == "publish" else "archived"
        ctx.save(row)
    else:
        if not ctx.manager or op != "download":
            permit(row.status == "published" and row.start <= ctx.day <= row.end and eligible(ctx, row))
        if op == "download":
            return document(ctx, row)
        if not ctx.rows(m.EngagementAnnouncementReceipt).filter(announcement=row, employee=ctx.me).exists():
            ctx.save(m.EngagementAnnouncementReceipt(company=ctx.company, announcement=row, employee=ctx.me))


def recognition(ctx):
    op, d = ctx.op, ctx.data
    award = ctx.index == 21
    model = m.EngagementRecognition if award else m.EngagementAppreciation
    if op in ("nominate", "appreciate"):
        employee = ctx.employee()
        permit(employee != ctx.me)
        item = model(
            company=ctx.company, employee=employee, author=ctx.actor.pk, details=d["details"], status="pending"
        )
        if award:
            item.kind = ctx.master(m.EngagementRewardType, "reward")
    else:
        item = find(visible(ctx, model), d["id"])
        if op == "download":
            permit(ctx.manager)
            return document(ctx, item)
        if op == "certificate":
            permit(item.status == "approved" and (ctx.manager or ctx.me == item.employee))
            audit(ctx.actor, item, "certificate")
            return file_result(
                render("Certificate of recognition", [str(item.employee), item.kind.title, item.details]),
                "recognition.pdf",
            )
        permit(item.author != ctx.actor.pk and item.employee.user_id != ctx.actor.pk)
        check(item.status in ("pending", "reviewed"))
        if op == "review":
            check(item.status == "pending")
            item.status = "reviewed"
        elif op == "approve":
            check(not award or item.status == "reviewed")
            item.status = "approved"
        else:
            item.status = "rejected"
    ctx.save(item)
    if op == "nominate":
        attach(ctx, item)


def welfare(ctx):
    d, op = ctx.data, ctx.op
    model = m.EngagementWelfare
    if op == "create":
        check(ctx.day <= d["start"] <= d["end"])
        ctx.save(model(company=ctx.company, status="available", **target(ctx), **ctx.pick("title details start end")))
        return
    row = find(visible(ctx, model), d["id"])
    if op == "request":
        permit(not row.parent_id and eligible(ctx, row))
        check(row.start <= ctx.day <= row.end and not ctx.rows(model).filter(parent=row, employee=ctx.me).exists())
        item = ctx.save(
            model(
                company=ctx.company,
                parent=row,
                employee=ctx.me,
                title=row.title,
                status="requested",
                start=row.start,
                end=row.end,
                details=protect(d["details"]),
            )
        )
        attach(ctx, item)
        return
    check(row.parent_id)
    if op == "download":
        return document(ctx, row)
    permit(row.employee.user_id != ctx.actor.pk)
    check(row.status == ("approved" if op == "close" else "requested"))
    row.status = {"close": "closed", "approve": "approved", "reject": "rejected"}[op]
    row.response = protect(d["response"])
    ctx.save(row)


@transaction.atomic
def handle(*, ctx):
    d = ctx.data
    if ctx.index == 19:
        return announcement(ctx)
    if ctx.index == 20:
        row = ctx.rows(m.EngagementPrivacyPreference).filter(employee=ctx.me).first() or m.EngagementPrivacyPreference(
            company=ctx.company, employee=ctx.me
        )
        row.birthday, row.anniversary = d["birthday"], d["anniversary"]
        ctx.save(row)
    elif ctx.index in (21, 22):
        return recognition(ctx)
    elif ctx.index == 25:
        return welfare(ctx)
    elif ctx.op == "suggest":
        ctx.save(
            m.EngagementSuggestion(
                company=ctx.company,
                employee=None if d["anonymous"] else ctx.me,
                title=d["title"],
                details=protect(d["details"]),
                status="submitted",
            ),
            private=d["anonymous"],
        )
    else:
        row = find(ctx.rows(m.EngagementSuggestion), d["id"])
        check(row.status == ("accepted" if ctx.op == "complete" else "submitted"))
        permit(not row.employee_id or row.employee.user_id != ctx.actor.pk)
        row.response = protect(d["response"])
        row.status = {"accept": "accepted", "reject": "rejected", "complete": "completed", "respond": "submitted"}[
            ctx.op
        ]
        ctx.save(row)
