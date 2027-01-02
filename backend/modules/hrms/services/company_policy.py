from hashlib import sha256

from django.utils import timezone

from modules.hrms import models as m
from modules.hrms.services.compliance_document import download, upload
from modules.hrms.services.compliance_master import audit, find, log, master, permit, require
from modules.hrms.services.employee_records import cipher
from modules.hrms.services.policy_assignment import assign, reconcile

DECISIONS = {"approve": "approved", "return": "returned", "reject": "rejected"}


def handle(*, ctx):
    d = ctx.data
    op = ctx.op
    versions = ctx.rows(m.PolicyVersion)
    if op == "create":
        require(not ctx.rows(m.CompanyPolicy).filter(title=d["title"]).exists(), "Policy already exists.")
        policy = m.CompanyPolicy.objects.create(
            company=ctx.company,
            title=d["title"],
            category=master(ctx, "category", "policy-category-master"),
            kind=master(ctx, "kind", "policy-type-master"),
        )
        log(ctx, policy)
    elif op == "version":
        policy = find(ctx.rows(m.CompanyPolicy).filter(category__active=True, kind__active=True), d["policy"])
        prior = versions.filter(policy=policy)
        require(not prior.filter(status__in=["review", "approved"]).exists(), "Resolve the pending version first.")
        content = upload(d["pdf"])
        require(d["effective"] >= ctx.day, "Choose today or a future effective date.")
        item = m.PolicyVersion.objects.create(
            company=ctx.company,
            policy=policy,
            number=prior.count() + 1,
            author=ctx.actor.pk,
            content=content,
            digest=sha256(cipher().decrypt(content)).hexdigest(),
            status="review",
            effective=d["effective"],
        )
        log(ctx, item)
    elif op == "assign":
        assign(ctx=ctx)
    elif op == "refresh":
        reconcile(ctx=ctx)
    elif op in ("open", "acknowledge"):
        item = find(
            ctx.rows(m.PolicyAssignment).filter(
                employee=ctx.me,
                version__status="published",
                version__effective__lte=ctx.day,
            ),
            d["id"],
        )
        if op == "open":
            item.opened = timezone.now()
            item.save()
            log(ctx, item)
            return download(item.version.content)
        require(item.opened and d["digest"] == item.version.digest, "Read this version before acknowledging.")
        if not item.acknowledged:
            item.acknowledged = timezone.now()
            item.digest = item.version.digest
            item.save()
            log(ctx, item)
    else:
        item = find(versions, d["id"])
        if op == "download":
            audit(ctx.actor, item, op)
            return download(item.content)
        if op in DECISIONS:
            permit(item.author != ctx.actor.pk)
            require(item.status == "review")
            item.status = DECISIONS[op]
        elif op == "publish":
            require(item.status == "approved" and item.effective <= ctx.day, "Wait for the effective date.")
            for old in versions.filter(policy=item.policy, status="published"):
                old.status = "superseded"
                old.save()
                log(ctx, old, "supersede")
            item.status = "published"
        else:
            require(op == "withdraw" and item.status in ("published", "approved", "review"))
            item.status = "withdrawn"
        item.save()
        log(ctx, item, note=d.get("note", ""))
