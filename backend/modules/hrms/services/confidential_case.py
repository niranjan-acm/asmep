from modules.hrms import models as m
from modules.hrms.selectors.confidential_case import assigned, cases
from modules.hrms.services.compliance_committee import members
from modules.hrms.services.compliance_document import download, protect, upload
from modules.hrms.services.compliance_master import audit, find, log, master, permit, require


def appoint(ctx, item, member):
    permit(member.employee_id not in (item.employee_id, item.respondent_id))
    assignment, created = m.CaseAssignment.objects.get_or_create(
        company=ctx.company,
        case=item,
        member=member,
    )
    require(created, "Already assigned or previously removed.")
    log(ctx, assignment, "appoint")


def handle(*, ctx):
    d = ctx.data
    active = members(ctx)
    if ctx.op == "file":
        committee = master(ctx, "committee", "committee-master")
        respondent = ctx.staff.filter(employee_code=d["respondent"]).first()
        require(respondent, "Check the employee code.")
        permit(respondent != ctx.me)
        chair = (
            active.filter(committee=committee, chair=True)
            .exclude(employee__in=[respondent, ctx.me])
            .order_by("start", "pk")
            .first()
        )
        require(chair, "No independent chair is available. Contact your designated reporting channel.")
        item = m.ConfidentialCase.objects.create(
            company=ctx.company,
            committee=committee,
            employee=ctx.me,
            respondent=respondent,
            details=protect(d["note"]),
            status="received",
        )
        appoint(ctx, item, chair)
        log(ctx, item)
        return
    item = find(cases(ctx), d["id"])
    reviewer = assigned(ctx).filter(case=item).first()
    if ctx.op == "download":
        evidence = find(ctx.rows(m.ConfidentialEvidence).filter(case=item), d["evidence"])
        permit(reviewer or evidence.owner == ctx.me)
        audit(ctx.actor, evidence, "download")
        return download(evidence.content)
    require(item.status != "closed")
    if ctx.op == "evidence":
        evidence = m.ConfidentialEvidence.objects.create(
            company=ctx.company,
            case=item,
            owner=ctx.me,
            content=upload(d["pdf"]),
        )
        log(ctx, evidence)
        return
    permit(reviewer)
    if ctx.op in ("appoint", "remove"):
        permit(reviewer.member.chair)
        member = find(active.filter(committee=item.committee), d["member"])
        permit(member.employee != ctx.me)
        if ctx.op == "appoint":
            appoint(ctx, item, member)
        else:
            assignment = ctx.rows(m.CaseAssignment).filter(case=item, member=member, active=True).first()
            require(assignment)
            assignment.active = False
            assignment.save()
            log(ctx, assignment)
        return
    if ctx.op == "close":
        permit(reviewer.member.chair)
        require(item.status == "investigating")
        item.status = "closed"
    else:
        item.status = "investigating"
    item.save()
    log(ctx, item, note=d["note"])
