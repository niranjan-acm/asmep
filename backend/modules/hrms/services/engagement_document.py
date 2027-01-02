from modules.hrms import models as m
from modules.hrms.services.compliance_document import download, upload
from modules.hrms.services.engagement_master import audit, check


def attach(ctx, row):
    if ctx.data.get("pdf"):
        ctx.save(m.EngagementAttachment(company=ctx.company, target=row.pk, content=upload(ctx.data["pdf"])), "attach")


def document(ctx, row):
    item = ctx.rows(m.EngagementAttachment).filter(target=row.pk).first()
    check(item, "No attachment.")
    audit(ctx.actor, item, "download")
    return download(item.content)
