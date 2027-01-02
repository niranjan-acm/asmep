from django.db import transaction

from modules.hrms import models as m
from modules.hrms.services.compliance_document import download, render
from modules.hrms.services.employee_records import cipher
from modules.hrms.services.exit_clearance import cleared
from modules.hrms.services.exit_master import DOCUMENTS, audit, cases, check, find, permit

TYPES = {27: DOCUMENTS[:6], 36: ["relieving"], 37: ["experience"], 38: ["statement"]}


def documents(ctx):
    return ctx.rows(m.ExitDocument).filter(case__in=cases(ctx), kind__in=TYPES[ctx.index])


@transaction.atomic
def handle(*, ctx):
    if ctx.op == "download":
        row = find(documents(ctx), ctx.data["id"])
        audit(ctx.actor, row, "download")
        return download(row.content)
    case = find(cases(ctx), ctx.data["case"])
    ctx.independent(case)
    template = ctx.master(8, "template")
    config = template.settings
    kind = config["document"]
    permit(kind in TYPES[ctx.index])
    check(case.status not in ("withdrawn", "rejected", "draft"))
    if kind != "acknowledgement":
        check(case.last and case.status in ("notice", "departed", "closed"))
    if kind in ("termination", "retirement"):
        check(case.kind == kind)
    if kind == "waiver":
        check(case.waived)
    if kind in ("no_dues", "relieving", "experience"):
        check(case.status in ("departed", "closed") and cleared(ctx, case))
    if kind == "no_dues":
        check(case.status == "closed", "Complete financial reconciliation first.")
    emp = case.employee
    body = config["body"]
    for key, value in {
        "employee": str(emp),
        "company": ctx.company.name,
        "joining": f"{emp.date_of_joining:%d-%m-%Y}",
        "last": f"{case.last:%d-%m-%Y}" if case.last else "Pending",
        "reference": case.code,
    }.items():
        body = body.replace("{" + key + "}", value)
    prior = documents(ctx).filter(case=case, kind=kind)
    version = prior.count() + 1
    lines = [ctx.company.name, f"{case.code}/{kind}/{version}   {ctx.day:%d-%m-%Y}", str(emp), body]
    if kind == "statement":
        row = ctx.rows(m.FinalSettlement).filter(case=case, status="closed").first()
        check(row, "Close the settlement first.")
        lines.extend(f"{title} | {direction} | INR {amount}" for title, _, amount, direction in row.snapshot["items"])
        lines.append(f"Net INR {row.net}")
    lines.append(config["signatory"])
    content = cipher().encrypt(render(template.title, lines))
    for old in prior.filter(status="issued"):
        old.status = "superseded"
        ctx.save(old, "supersede")
    ctx.save(
        m.ExitDocument(
            company=ctx.company,
            case=case,
            template=template,
            version=version,
            author=ctx.actor.pk,
            status="issued",
            kind=kind,
            content=content,
        )
    )
