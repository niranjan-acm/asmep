from modules.hrms import models as m
from modules.hrms.services.compliance_document import download, protect, upload
from modules.hrms.services.compliance_master import audit, find, log, master, permit, require


def visible(ctx):
    rows = ctx.rows(m.EmployeeGrievance)
    if ctx.menu == "employee-grievance":
        return rows.filter(employee=ctx.me)
    if ctx.admin:
        return rows.exclude(employee__user=ctx.actor)
    return rows.filter(officer=ctx.me)


def handle(*, ctx):
    d = ctx.data
    if ctx.op == "file":
        item = m.EmployeeGrievance.objects.create(
            company=ctx.company,
            employee=ctx.me,
            category=master(ctx, "category", "grievance-category-master"),
            status="filed",
            details=protect(d["note"]),
            content=upload(d["pdf"]) if d.get("pdf") else b"",
        )
    else:
        item = find(visible(ctx), d["id"])
        if ctx.op == "download":
            require(item.content)
            audit(ctx.actor, item, ctx.op)
            return download(item.content)
        if ctx.op == "assign":
            require(item.status in ("filed", "escalated", "reopened", "assigned"))
            officer = find(ctx.staff, d["employee"])
            permit(officer != item.employee and officer != item.officer and officer.user_id != ctx.actor.pk)
            item.officer = officer
            item.status = "assigned"
        elif ctx.op == "reopen":
            require(item.status == "resolved")
            item.status = "reopened"
        elif ctx.op == "escalate":
            require(item.status in ("assigned", "investigating", "reopened"))
            item.status = "escalated"
        elif ctx.op == "reply":
            require(item.status in ("assigned", "investigating", "reopened"))
        else:
            permit(item.officer_id and item.officer.user_id == ctx.actor.pk)
            require(item.status in ("assigned", "investigating", "reopened"))
            item.status = "resolved" if ctx.op == "resolve" else "investigating"
        item.save()
    log(ctx, item, note="" if ctx.op == "file" else d.get("note", ""))
