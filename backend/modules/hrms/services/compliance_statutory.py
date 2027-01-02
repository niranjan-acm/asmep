from modules.hrms import models as m
from modules.hrms.services.compliance_document import download, protect, upload
from modules.hrms.services.compliance_master import audit, find, log, master, permit, require


def handle(*, ctx):
    d = ctx.data
    forms = ctx.rows(m.StatutorySubmission)
    if ctx.op == "submit":
        employee = ctx.me
        if ctx.admin:
            employee = find(ctx.staff, d["employee"]) if d.get("employee") else None
        joining = None
        if d.get("joining"):
            require(employee)
            joining = find(m.JoiningForm.objects.filter(case__employee=employee, completed=True), d["joining"])
        form = master(ctx, "form", "statutory-form-master")
        prior = forms.filter(form=form, reference=d["reference"])
        require(not prior.exclude(employee=employee).exists(), "Choose a different reference.")
        require(not prior.filter(status="submitted").exists(), "Submission awaiting review.")
        row = m.StatutorySubmission.objects.create(
            company=ctx.company,
            employee=employee,
            joining=joining,
            form=form,
            reference=d["reference"],
            number=prior.count() + 1,
            author=ctx.actor.pk,
            status="submitted",
            content=upload(d["pdf"]),
            receipt=protect(d["receipt"]),
        )
    else:
        if not ctx.admin:
            forms = forms.filter(employee=ctx.me)
        row = find(forms, d["id"])
        if ctx.op == "download":
            audit(ctx.actor, row, ctx.op)
            return download(row.content)
        permit(row.author != ctx.actor.pk)
        require(row.status == "submitted")
        row.status = "verified" if ctx.op == "verify" else "returned"
        row.save()
    log(ctx, row, note=d.get("note", ""))
