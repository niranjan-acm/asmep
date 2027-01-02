from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from modules.hrms import models as m
from modules.hrms.selectors.company_policy import audience
from modules.hrms.services.engagement_budget import active_line, exposure
from modules.hrms.services.engagement_calculation import month_at
from modules.hrms.services.engagement_master import check, find, permit, uid


def target(ctx):
    scope = ctx.data["scope"]
    value = "" if scope == "company" else str(uid(ctx.data.get("value")))
    check(scope == "company" or audience(ctx.staff, scope, value).exists(), "Select a valid audience.")
    return {"scope": scope, "value": value}


def eligible(ctx, row):
    return bool(ctx.me and audience(ctx.staff, row.scope, row.value).filter(pk=ctx.me.pk).exists())


def events(ctx):
    return ctx.rows(m.EngagementEvent).filter(festival=True) if ctx.index == 12 else ctx.rows(m.EngagementEvent)


def participation(ctx):
    rows = ctx.rows(m.EngagementEventParticipant)
    if ctx.index == 14:
        return rows if ctx.manager else rows.filter(event__organizer=ctx.me)
    return rows.filter(employee=ctx.me)


def local_date(ctx, value):
    return value.astimezone(ZoneInfo(ctx.company.timezone)).date()


@transaction.atomic
def handle(*, ctx):
    d, op = ctx.data, ctx.op
    now = timezone.now()
    if ctx.index in (14, 15):
        item = find(participation(ctx), d["id"])
        check(item.status == "registered" and item.event.status in ("published", "closed"))
        if op == "feedback":
            check(item.attendance == "present" and not item.score and now >= item.event.end and 1 <= d["score"] <= 5)
            item.score, item.feedback = d["score"], d["feedback"]
        else:
            check(item.event.start <= now and item.event.status == "published")
            item.attendance = op
        ctx.save(item)
        return
    if op == "create":
        line = find(ctx.rows(m.EngagementBudgetLine).filter(budget__status="active"), d["line"])
        check(now <= d["deadline"] <= d["start_time"] < d["end_time"], "Check registration and event times.")
        check(
            line.budget.start <= local_date(ctx, d["start_time"])
            and local_date(ctx, d["end_time"]) < month_at(line.budget.start, 12),
            "Event outside financial year.",
        )
        check(d["capacity"] > 0 and not ctx.rows(m.EngagementEvent).filter(code__iexact=d["code"]).exists())
        row = m.EngagementEvent(
            company=ctx.company,
            line=line,
            kind=ctx.master(m.EngagementEventType, "kind"),
            festival=ctx.index == 12,
            organizer=ctx.employee("organizer"),
            author=ctx.actor.pk,
            status="draft",
            start=d["start_time"],
            end=d["end_time"],
            **ctx.pick("code title details deadline venue capacity estimate"),
            **target(ctx),
        )
    else:
        row = find(events(ctx), d["id"])
        attendees = ctx.rows(m.EngagementEventParticipant).filter(event=row)
        if ctx.index == 13:
            permit(eligible(ctx, row))
            check(row.status == "published" and now <= row.deadline, "Registration is closed.")
            item = attendees.filter(employee=ctx.me).first()
            if op == "register":
                check(not item or item.status == "cancelled", "Already registered.")
                check(attendees.filter(status="registered").count() < row.capacity, "Event is full.")
                item = item or m.EngagementEventParticipant(company=ctx.company, event=row, employee=ctx.me)
                item.status = "registered"
            else:
                check(item and item.status == "registered")
                item.status = "cancelled"
            ctx.save(item)
            return
        if op == "approve":
            permit(row.author != ctx.actor.pk)
            line = active_line(ctx, row.line)
            check(
                row.status == "draft" and line and exposure(ctx, line) + row.estimate <= line.amount,
                "Check active budget and remaining funds.",
            )
            row.status = "approved"
        elif op == "publish":
            check(row.status == "approved" and now <= row.deadline)
            row.status = "published"
        else:
            bills = ctx.rows(m.EngagementExpense).filter(event=row)
            if op == "cancel":
                check(row.status not in ("cancelled", "closed") and not bills.exclude(status="rejected").exists())
                row.status = "cancelled"
                for participant in attendees.filter(status="registered"):
                    participant.status = "cancelled"
                    ctx.save(participant, "cancel_registration")
            else:
                check(row.status == "published" and now >= row.end)
                check(not bills.exclude(status__in=["paid", "rejected"]).exists(), "Settle expenses first.")
                row.status = "closed"
    ctx.save(row)
