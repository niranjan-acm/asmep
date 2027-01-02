from zoneinfo import ZoneInfo

from modules.hrms import models as m
from modules.hrms.selectors.company_policy import audience
from modules.hrms.selectors.engagement_dashboard import balances, celebrations, dashboard
from modules.hrms.selectors.engagement_reports import catalogue
from modules.hrms.services.compliance_document import reveal
from modules.hrms.services.engagement_announcement import visible
from modules.hrms.services.engagement_budget import allocations
from modules.hrms.services.engagement_event import eligible, events, participation
from modules.hrms.services.engagement_expense import expense_events, expenses
from modules.hrms.services.engagement_master import MASTERS, audit, find
from modules.hrms.services.engagement_survey import questions, responses


def records(ctx):
    i = ctx.index
    if i < 5:
        return ctx.rows(MASTERS[i])
    if i in (6, 8, 9):
        return ctx.rows(m.EngagementBudget)
    if i == 7:
        return ctx.rows(m.EngagementBudgetLine)
    if i in (10, 11, 12, 13):
        rows = events(ctx)
        if i == 13 or not ctx.manager:
            return [r for r in rows.filter(status="published") if eligible(ctx, r)]
        return rows
    if i in (14, 15):
        return participation(ctx).filter(status="registered")
    if i in (16, 17):
        return expenses(ctx)
    if i in (19, 23):
        rows = ctx.rows(m.EngagementAnnouncement if i == 19 else m.EngagementSurvey)
        if ctx.manager:
            return rows
        return [r for r in rows.filter(status="published", start__lte=ctx.day, end__gte=ctx.day) if eligible(ctx, r)]
    model = {
        21: m.EngagementRecognition,
        22: m.EngagementAppreciation,
        24: m.EngagementSuggestion,
        25: m.EngagementWelfare,
    }[i]
    items = visible(ctx, model)
    if i == 25 and not ctx.manager:
        return [r for r in items if r.parent_id or eligible(ctx, r)]
    return items


def history(ctx):
    row = find(records(ctx), ctx.data["id"])
    audit(ctx.actor, row, "history")
    return {
        "history": [
            dict(date=r.created_at, action=r.action, actor=str(r.actor), note=reveal(r.note))
            for r in ctx.rows(m.EngagementApprovalHistory).filter(target=row.pk).order_by("created_at")
        ]
    }


def label(row):
    return f"{row.code} v{row.version}"


def present(ctx, row):
    i = ctx.index

    def fields(keys):
        return {key: getattr(row, key) for key in keys.split()}

    if i < 5:
        return fields("code title details effective active" + (" ceiling month minimum" if i == 4 else ""))
    if i in (6, 8, 9):
        from modules.hrms.services.engagement_calculation import total

        return dict(
            title=label(row),
            total=str(total(row)),
            **fields("start headcount payroll rate base reserve status approved_at"),
        )
    if i == 7:
        return dict(
            budget=label(row.budget),
            category=row.category.title,
            start=row.budget.start,
            status=row.budget.status,
            months=",".join(str(item.amount) for item in allocations(ctx, row)),
            **fields("title quantity price frequency amount basis"),
        )
    if i in (10, 11, 12, 13):
        data = fields("title code details start end deadline venue capacity status")
        zone = ZoneInfo(ctx.company.timezone)
        for key in ("start", "end", "deadline"):
            data[key] = data[key].astimezone(zone).isoformat()
        participants = ctx.rows(m.EngagementEventParticipant).filter(event=row, status="registered")
        data.update(organizer=str(row.organizer), registered=participants.count(), kind=row.kind.title)
        if i == 13:
            data["joined"] = participants.filter(employee=ctx.me).exists()
        elif ctx.manager:
            data.update(estimate=str(row.estimate), line=row.line.title)
        return data
    if i in (14, 15):
        return dict(
            title=row.event.title,
            employee=str(row.employee),
            event_status=row.event.status,
            **fields("attendance score feedback"),
        )
    if i in (16, 17):
        return dict(
            title=row.event.title, **fields("code vendor invoice incurred billed amount approved status payment paid")
        )
    if i == 19:
        data = fields("title details start end status")
        receipts = ctx.rows(m.EngagementAnnouncementReceipt).filter(announcement=row)
        created = ctx.rows(m.EngagementApprovalHistory).filter(target=row.pk, action__startswith="create_").first()
        data["priority"] = created.action.removeprefix("create_") if created else "normal"
        data["read"] = receipts.filter(employee=ctx.me).exists()
        if ctx.manager:
            data["pending_readers"] = (
                audience(ctx.staff, row.scope, row.value).exclude(pk__in=receipts.values("employee_id")).count()
            )
        return data
    if i in (21, 22):
        return dict(
            title=str(row.employee), kind=row.kind.title if i == 21 else "Appreciation", **fields("details status")
        )
    if i == 23:
        return dict(
            questions=[dict(id=str(q.pk), title=q.title, kind=q.kind, options=q.options) for q in questions(ctx, row)],
            answered=bool(ctx.me and responses(ctx, row).filter(employee=ctx.me).exists()),
            **fields("title start end anonymous status"),
        )
    if i == 24:
        return dict(
            title=row.title,
            employee=str(row.employee) if row.employee else "Anonymous",
            details=reveal(row.details),
            response=reveal(row.response),
            status=row.status,
        )
    return dict(
        details=reveal(row.details) if row.parent_id else row.details,
        employee=str(row.employee) if row.employee else "",
        response=reveal(row.response),
        **fields("title start end status"),
    )


def pairs(rows, fn=str):
    return [[str(row.pk), fn(row)] for row in rows]


def choices(ctx, allowed, options):
    keys = {field.rstrip("?") for group in allowed.values() for field in group}
    result = {key: [[v, v] for v in values] for key, values in options.items() if key in keys}
    for key, model in zip(("category", "kind", "expense_category", "reward", "policy"), MASTERS, strict=True):
        if key in keys:
            result[key] = pairs(ctx.rows(model).filter(active=True, effective__lte=ctx.day), lambda row: row.title)
    if "line" in keys:
        result["line"] = pairs(
            ctx.rows(m.EngagementBudgetLine).filter(budget__status="active"),
            lambda row: label(row.budget) + " / " + row.title,
        )
    if "event" in keys:
        result["event"] = pairs(expense_events(ctx), lambda row: row.title)
    if "report" in keys:
        result["financial_year"] = [
            [str(day), f"{day:%d-%m-%Y}"]
            for day in sorted(set(ctx.rows(m.EngagementBudget).values_list("start", flat=True)))
        ]
        result["report"] = [[name, name] for name in catalogue(ctx)]
    if keys.intersection({"organizer", "employee", "scope", "department"}):
        staff = ctx.staff.select_related("branch", "department", "designation", "grade")
        if "employee" in keys or "scope" in keys or "organizer" in keys:
            result["employee"] = pairs(staff)
        if "organizer" in keys:
            result["organizer"] = result["employee"]
        if "scope" in keys or "department" in keys:
            for name in ("branch", "department", "grade", "designation"):
                result[name] = sorted(
                    {(str(group.pk), str(group)) for person in staff if (group := getattr(person, name))},
                    key=lambda item: item[1],
                )
    return result


def workspace(ctx, allowed, companies, options):
    cards = {}
    if ctx.index == 5:
        cards, rows = dashboard(ctx)
    elif ctx.index == 18:
        rows = list(balances(ctx))
    elif ctx.index == 20:
        rows = celebrations(ctx)
    elif ctx.index == 26:
        rows = [dict(id=name, title=name) for name in catalogue(ctx)]
    else:
        rows = [dict(id=str(row.pk), **present(ctx, row)) for row in records(ctx)]
        if "download" in allowed:
            attached = set(map(str, ctx.rows(m.EngagementAttachment).values_list("target", flat=True)))
            for entry in rows:
                entry["attachment"] = entry["id"] in attached
    audit(ctx.actor, ctx.company, "read")
    return dict(
        company=str(ctx.company.pk),
        companies=companies,
        today=ctx.day,
        commands=allowed,
        manager=ctx.manager,
        rows=rows,
        choices=choices(ctx, allowed, options),
        cards=cards,
    )
