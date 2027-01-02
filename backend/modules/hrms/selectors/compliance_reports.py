"""Only non-case projections may reach general dashboards or exports."""

from modules.hrms import models as m
from modules.hrms.access import compliance_access
from modules.hrms.services.compliance_master import permit

REPORTS = {
    "Policies": "company-policies",
    "Version register": "policy-versions",
    "Under review": "policy-approval",
    "Published versions": "policy-publishing",
    "Audiences": "policy-assignment",
    "Acknowledged": "acknowledgements",
    "Awaiting acknowledgement": "acknowledgements",
    "Late acknowledgements": "acknowledgements",
    "Register": "compliance-register",
    "Overdue obligations": "compliance-calendar",
    "Verified submissions": "compliance-submission",
    "Renewals": "compliance-renewal",
    "Statutory filing status": "statutory-forms",
}


def visible_reports(ctx):
    return [label for label, menu in REPORTS.items() if compliance_access(actor=ctx.actor, menu=menu, action="view")]


def report(ctx, name):
    permit(name in REPORTS and compliance_access(actor=ctx.actor, menu=REPORTS[name], action="view"))
    menu = REPORTS[name]
    if menu == "company-policies":
        return ctx.rows(m.CompanyPolicy).values_list("title", "category__title", "kind__title")
    if menu == "statutory-forms":
        return ctx.rows(m.StatutorySubmission).values_list("form__title", "number", "status")
    if menu == "policy-assignment":
        return ctx.rows(m.PolicyAudience).values_list("version__policy__title", "version__number", "scope", "days")
    if menu == "acknowledgements":
        rows = ctx.rows(m.PolicyAssignment)
        if name == "Acknowledged":
            rows = rows.filter(acknowledged__isnull=False)
        else:
            rows = rows.filter(acknowledged=None, version__status="published")
            if name == "Late acknowledgements":
                rows = rows.filter(deadline__lt=ctx.day)
        return rows.values_list(
            "version__policy__title", "version__number", "employee__employee_code", "deadline", "acknowledged"
        )
    if menu.startswith("policy-"):
        versions = ctx.rows(m.PolicyVersion)
        if menu != "policy-versions":
            versions = versions.filter(status="review" if menu == "policy-approval" else "published")
        return versions.values_list("policy__title", "number", "effective", "status")
    entries = ctx.rows(m.ComplianceEntry)
    if menu == "compliance-calendar":
        entries = entries.filter(due__lt=ctx.day).exclude(status="verified")
    if menu == "compliance-submission":
        entries = entries.filter(status="verified")
    if menu == "compliance-renewal":
        entries = entries.exclude(previous=None)
    return entries.values_list("title", "officer__employee_code", "due", "status")
