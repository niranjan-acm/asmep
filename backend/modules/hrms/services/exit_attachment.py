from modules.hrms import models as m
from modules.hrms.services.compliance_document import download, upload
from modules.hrms.services.exit_master import audit, check


def attach(ctx, row):
    if ctx.data.get("pdf"):
        ctx.save(m.ExitAttachment(company=ctx.company, target=row.pk, content=upload(ctx.data["pdf"])), "attach")


def evidence(ctx, row):
    file = ctx.rows(m.ExitAttachment).filter(target=row.pk).order_by("-created_at").first()
    check(file, "No attachment.")
    audit(ctx.actor, file, "download")
    return download(file.content)
