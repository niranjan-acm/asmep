from calendar import monthrange

from modules.hrms import models as m
from modules.hrms.services.compliance_document import download, protect, upload
from modules.hrms.services.compliance_master import FREQUENCIES, audit, find, log, master, permit, require


def next_due(due, months):
    year, month = divmod(due.year * 12 + due.month - 1 + months, 12)
    require(year <= 9999)
    return due.replace(year=year, month=month + 1, day=min(due.day, monthrange(year, month + 1)[1]))


def schedule(ctx, item, due):
    require(due > item.due and not ctx.rows(m.ComplianceEntry).filter(previous=item).exists())
    row = m.ComplianceEntry.objects.create(
        company=ctx.company,
        title=item.title,
        category=item.category,
        kind=item.kind,
        frequency=item.frequency,
        officer=item.officer,
        due=due,
        previous=item,
        status="open",
    )
    log(ctx, row, "schedule")


def handle(*, ctx):
    d = ctx.data
    entries = ctx.rows(m.ComplianceEntry)
    if ctx.op == "create":
        require(not entries.filter(title=d["title"], due=d["due"]).exists(), "Already registered.")
        item = m.ComplianceEntry.objects.create(
            company=ctx.company,
            title=d["title"],
            due=d["due"],
            officer=find(ctx.staff, d["employee"]),
            category=master(ctx, "category", "compliance-category-master"),
            kind=master(ctx, "kind", "compliance-type-master"),
            frequency=master(ctx, "frequency", "compliance-frequency-master"),
            status="open",
        )
        log(ctx, item)
        return
    if not ctx.admin:
        entries = entries.filter(officer=ctx.me)
    item = find(entries, d["id"])
    if ctx.op == "remind":
        require(item.status != "verified")
        reminder, created = m.ComplianceReminder.objects.get_or_create(company=ctx.company, entry=item, due=ctx.day)
        if created:
            log(ctx, reminder)
        return
    if ctx.op == "renew":
        require(item.status == "verified" and item.frequency.code == "custom")
        schedule(ctx, item, d["due"])
        return
    if ctx.op == "download":
        require(item.content)
        audit(ctx.actor, item, ctx.op)
        return download(item.content)
    if ctx.op == "submit":
        require(item.status in ("open", "returned"))
        item.receipt = protect(d["receipt"])
        item.content = upload(d["pdf"])
        item.submitted_by = ctx.actor.pk
        item.status = "submitted"
    elif ctx.op == "reassign":
        require(item.status != "verified")
        item.officer = find(ctx.staff, d["employee"])
    else:
        require(item.status == "submitted")
        permit(item.submitted_by != ctx.actor.pk)
        item.status = "verified" if ctx.op == "verify" else "returned"
        months = FREQUENCIES[item.frequency.code]
        if months and item.status == "verified":
            schedule(ctx, item, next_due(item.due, months))
    item.save()
    log(ctx, item, note=d.get("note", ""))
