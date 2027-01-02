from uuid import UUID

from django.utils.text import slugify

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from modules.hrms import models as m
from modules.hrms.services.compliance_document import protect

MENUS = {
    "policy-category-master": "compliance-masters",
    "policy-type-master": "compliance-masters",
    "compliance-category-master": "compliance-masters",
    "compliance-type-master": "compliance-masters",
    "compliance-frequency-master": "compliance-masters",
    "statutory-form-master": "compliance-masters",
    "grievance-category-master": "compliance-masters",
    "disciplinary-action-master": "compliance-masters",
    "committee-master": "compliance-masters",
    "notice-template-master": "compliance-masters",
    "compliance-dashboard": "compliance-dashboard",
    "company-policies": "company-policies",
    "policy-versions": "policy-versions",
    "policy-documents": "policy-documents",
    "policy-approval": "policy-approvals",
    "policy-publishing": "policy-publishing",
    "policy-assignment": "policy-assignments",
    "acknowledgements": "policy-acknowledgements",
    "my-policies": "my-policies",
    "compliance-calendar": "compliance-calendar",
    "compliance-register": "compliance-register",
    "statutory-forms": "statutory-forms",
    "compliance-submission": "compliance-submissions",
    "compliance-renewal": "compliance-renewals",
    "employee-grievance": "grievances",
    "grievance-resolution": "grievance-resolution",
    "disciplinary-action": "disciplinary-actions",
    "show-cause-notice": "employee-notices",
    "warning-letters": "employee-notices",
    "committee-management": "compliance-committees",
    "confidential-posh-workflow": "confidential-cases",
    "compliance-reports": "compliance-reports",
}
MASTERS = tuple(key for key, value in MENUS.items() if value == "compliance-masters")
FREQUENCIES = {"once": 0, "monthly": 1, "quarterly": 3, "half-yearly": 6, "yearly": 12, "custom": 0}


def require(condition, message="This action is unavailable.") -> None:
    if not condition:
        raise DomainError(message)


def permit(condition) -> None:
    if not condition:
        raise PermissionDeniedError("Access denied.")


def identifier(value):
    try:
        return UUID(str(value))
    except ValueError as exc:
        raise DomainError("Select a valid record.") from exc


def find(query, value):
    item = query.filter(pk=identifier(value)).first()
    require(item, "Record unavailable.")
    return item


def audit(actor, row, action):
    record_audit(actor=actor, action="compliance_" + action, entity_type=row._meta.label, entity_id=row.pk)


def log(ctx, row, action=None, note=""):
    action = action or ctx.op
    event = m.ComplianceEvent.objects.create(
        company=ctx.company,
        resource=row._meta.model_name,
        target=row.pk,
        actor=ctx.actor.pk,
        action=action,
        note=protect(note),
    )
    audit(ctx.actor, row, action)
    audit(ctx.actor, event, "record")


def master(ctx, key, kind):
    return find(ctx.rows(m.ComplianceMaster).filter(kind=kind, active=True, effective__lte=ctx.day), ctx.data[key])


def handle(*, ctx):
    data = ctx.data
    items = ctx.rows(m.ComplianceMaster).filter(kind=ctx.menu)
    if ctx.op == "create":
        code = slugify(data["code"])
        require(code and not items.filter(code=code).exists(), "Use a unique code.")
        if ctx.menu == "compliance-frequency-master":
            require(code in FREQUENCIES, "Select a supported frequency.")
        item = m.ComplianceMaster(company=ctx.company, kind=ctx.menu, code=code)
    else:
        item = find(items, data["id"])
    before = f"{item.title} | {item.effective} | {item.template}" if item.pk and ctx.op != "create" else ""
    if ctx.op == "deactivate":
        require(item.active)
        item.active = False
    else:
        require(item.active)
        item.title = data["title"]
        item.effective = data["effective"]
        item.template = data.get("template", "")
    item.save()
    log(ctx, item, note=before)
