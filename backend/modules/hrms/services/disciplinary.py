from modules.hrms import models as m
from modules.hrms.services.compliance_document import download, protect, render, reveal
from modules.hrms.services.compliance_master import audit, find, log, master, permit, require
from modules.hrms.services.employee_records import cipher


def notices(ctx):
    rows = ctx.rows(m.EmployeeNotice).filter(kind=ctx.menu)
    if ctx.admin:
        return rows
    return rows.filter(incident__employee=ctx.me, status__in=["issued", "answered"])


def handle(*, ctx):
    d = ctx.data
    incidents = ctx.rows(m.DisciplinaryIncident)
    if ctx.op == "record":
        employee = find(ctx.staff, d["employee"])
        permit(employee.user_id != ctx.actor.pk)
        require(d["incident"] <= ctx.day, "Incident date cannot be in the future.")
        item = m.DisciplinaryIncident.objects.create(
            company=ctx.company,
            employee=employee,
            author=ctx.actor.pk,
            incident=d["incident"],
            category=master(ctx, "category", "disciplinary-action-master"),
            details=protect(d["note"]),
            status="open",
        )
    elif ctx.op in ("close", "decide"):
        item = find(incidents, d["id"])
        permit(item.employee.user_id != ctx.actor.pk and item.author != ctx.actor.pk)
        require(item.status == ("open" if ctx.op == "decide" else "decided"))
        outstanding = ctx.rows(m.EmployeeNotice).filter(incident=item)
        require(
            not outstanding.filter(status="draft").exists()
            and not outstanding.filter(status="issued", due__gte=ctx.day).exists(),
            "Await response or deadline.",
        )
        item.status = "closed" if ctx.op == "close" else "decided"
        item.save()
    elif ctx.op == "draft":
        case = find(incidents.filter(status="open"), d["incident_id"])
        permit(case.employee.user_id != ctx.actor.pk)
        template = master(ctx, "template_id", "notice-template-master")
        require(d["due"] >= ctx.day)
        item = m.EmployeeNotice.objects.create(
            company=ctx.company,
            incident=case,
            template=template,
            author=ctx.actor.pk,
            status="draft",
            details=protect(template.template + "\n" + d["note"]),
            kind=ctx.menu,
            due=d["due"],
        )
    else:
        item = find(notices(ctx), d["id"])
        if ctx.op == "download":
            require(item.content)
            audit(ctx.actor, item, ctx.op)
            return download(item.content)
        require(item.incident.status == "open")
        if ctx.op == "withdraw":
            permit(item.incident.employee.user_id != ctx.actor.pk)
            require(item.status == "draft")
            item.status = "withdrawn"
        elif ctx.op == "issue":
            permit(item.author != ctx.actor.pk and item.incident.employee.user_id != ctx.actor.pk)
            require(item.status == "draft" and item.due >= ctx.day)
            body = [str(item.incident.employee), reveal(item.details), f"Reply by {item.due:%d-%m-%Y}"]
            item.content = cipher().encrypt(render(ctx.menu.replace("-", " ").title(), body))
            item.status = "issued"
        else:
            permit(item.incident.employee.user_id == ctx.actor.pk)
            require(item.status == "issued")
            item.status = "answered"
        item.save()
    log(ctx, item, note=d.get("note", "") if ctx.op in ("reply", "decide", "close", "withdraw") else "")
