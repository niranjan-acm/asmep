from django.db.models import Max, OuterRef, Subquery

from modules.hrms import models as m
from modules.hrms.selectors.company_policy import SCOPES
from modules.hrms.selectors.compliance_reports import report, visible_reports
from modules.hrms.selectors.confidential_case import assigned, cases
from modules.hrms.services.compliance_committee import members
from modules.hrms.services.compliance_document import reveal
from modules.hrms.services.compliance_master import FREQUENCIES, MASTERS, audit, find, require
from modules.hrms.services.disciplinary import notices
from modules.hrms.services.grievance import visible


def records(ctx):
    menu = ctx.menu
    if menu in MASTERS:
        return ctx.rows(m.ComplianceMaster).filter(kind=menu)
    if menu == "company-policies":
        return ctx.rows(m.CompanyPolicy).select_related("category", "kind")
    if menu == "policy-assignment":
        return ctx.rows(m.PolicyAudience).select_related("version__policy").defer("version__content")
    if menu in ("my-policies", "acknowledgements"):
        items = ctx.rows(m.PolicyAssignment)
        if menu == "my-policies":
            items = items.filter(employee=ctx.me, version__status="published", version__effective__lte=ctx.day)
        return items.select_related("version__policy", "employee").defer("version__content")
    if menu.startswith("policy-"):
        versions = ctx.rows(m.PolicyVersion).select_related("policy").defer("content")
        return versions.filter(status="review") if menu == "policy-approval" else versions
    if menu == "statutory-forms":
        rows = ctx.rows(m.StatutorySubmission).select_related("form", "employee", "joining").defer("content")
        return rows if ctx.admin else rows.filter(employee=ctx.me)
    if menu in ("employee-grievance", "grievance-resolution"):
        return visible(ctx)
    if menu == "disciplinary-action":
        return ctx.rows(m.DisciplinaryIncident)
    if menu in ("show-cause-notice", "warning-letters"):
        return notices(ctx).select_related("incident__employee").defer("content")
    if menu == "committee-management":
        return ctx.rows(m.CommitteeMember)
    if menu == "confidential-posh-workflow":
        return cases(ctx)
    reminders = ctx.rows(m.ComplianceReminder).filter(entry=OuterRef("pk")).values("entry").annotate(last=Max("due"))
    rows = (
        ctx.rows(m.ComplianceEntry)
        .select_related("officer", "frequency")
        .defer("content")
        .annotate(last_reminder=Subquery(reminders.values("last")))
    )
    if menu == "compliance-renewal":
        scheduled = ctx.rows(m.ComplianceEntry).exclude(previous=None).values("previous_id")
        return rows.filter(status="verified", frequency__code="custom").exclude(pk__in=scheduled)
    return rows if ctx.admin else rows.filter(officer=ctx.me)


def history(ctx):
    item = find(records(ctx), ctx.data["id"])
    events = ctx.rows(m.ComplianceEvent).filter(resource=item._meta.model_name, target=item.pk)
    if isinstance(item, m.ConfidentialCase):
        require(assigned(ctx).filter(case=item).exists())
    audit(ctx.actor, item, "history")
    return {
        "history": [
            {"action": event.action, "date": event.created_at, "note": reveal(event.note)}
            for event in events.order_by("created_at", "pk")
        ]
    }


def version_label(row):
    return f"{row.policy.title} v{row.number}"


def describe(ctx, row):
    if isinstance(row, m.ComplianceMaster):
        return dict(title=row.title, code=row.code, effective=row.effective, active=row.active, template=row.template)
    if isinstance(row, m.CompanyPolicy):
        return dict(title=row.title, category=row.category.title, kind=row.kind.title)
    if isinstance(row, m.PolicyVersion):
        return dict(title=version_label(row), status=row.status, effective=row.effective, digest=row.digest)
    if isinstance(row, m.PolicyAudience):
        return dict(title=version_label(row.version), scope=row.scope, target=row.value, days=row.days)
    if isinstance(row, m.PolicyAssignment):
        return dict(
            title=version_label(row.version),
            employee=row.employee.employee_code,
            deadline=row.deadline,
            status=row.version.status
            if row.version.status != "published"
            else "acknowledged"
            if row.acknowledged
            else "overdue"
            if row.deadline < ctx.day
            else "pending",
            opened=row.opened,
            acknowledged=row.acknowledged,
            digest=row.digest or row.version.digest,
        )
    if isinstance(row, m.ComplianceEntry):
        return dict(
            title=row.title,
            due=row.due,
            officer=str(row.officer),
            frequency=row.frequency.title,
            status=row.status,
            reminder=row.last_reminder,
            overdue=row.due < ctx.day and row.status != "verified",
            receipt=reveal(row.receipt) if ctx.menu == "compliance-submission" else "",
        )
    if isinstance(row, m.StatutorySubmission):
        return dict(
            title=row.form.title,
            employee=str(row.employee) if row.employee else "Company",
            reference=row.reference,
            version=row.number,
            status=row.status,
            receipt=reveal(row.receipt),
            joining=row.joining.kind if row.joining else "",
        )
    if isinstance(row, m.EmployeeGrievance):
        return dict(
            title=row.category.title,
            employee=str(row.employee),
            status=row.status,
            details=reveal(row.details),
            officer=str(row.officer) if row.officer else "",
            attachment=bool(row.content),
        )
    if isinstance(row, m.DisciplinaryIncident):
        return dict(
            title=row.category.title,
            employee=str(row.employee),
            incident=row.incident,
            status=row.status,
            details=reveal(row.details),
        )
    if isinstance(row, m.EmployeeNotice):
        return dict(title=str(row.incident.employee), due=row.due, status=row.status, details=reveal(row.details))
    if isinstance(row, m.CommitteeMember):
        return dict(
            title=row.committee.title,
            employee=str(row.employee),
            start=row.start,
            end=row.end,
            status=row.status,
            chair=row.chair,
        )
    reviewer = assigned(ctx).filter(case=row).first()
    details = dict(title="Case " + str(row.pk)[:8], status=row.status)
    if reviewer:
        details.update(
            complainant=str(row.employee),
            respondent=str(row.respondent),
            details=reveal(row.details),
            role="chair" if reviewer.member.chair else "member",
        )
    return details


def pairs(query, label=str):
    return [[str(row.pk), label(row)] for row in query]


def choices(ctx, allowed, items):
    keys = {field.rstrip("?") for fields in allowed.values() for field in fields}
    result = {}
    if "employee" in keys:
        result["employee"] = pairs(ctx.staff)
    if ctx.menu == "compliance-frequency-master":
        result["code"] = [[name, name] for name in FREQUENCIES]
    if "policy" in keys:
        result["policy"] = pairs(ctx.rows(m.CompanyPolicy), lambda p: p.title)
    if "version" in keys:
        result["version"] = pairs(
            ctx.rows(m.PolicyVersion).filter(status="published").select_related("policy").defer("content"),
            version_label,
        )
        result["scope"] = [[scope, scope.replace("_", " ").title()] for scope in SCOPES]
        people = ctx.staff.select_related("department", "designation", "grade", "branch")
        for scope in SCOPES[1:]:
            values = set()
            for person in people:
                if scope == "employee":
                    values.add((str(person.pk), str(person)))
                elif scope == "employment_type":
                    values.add((person.employment_type, person.get_employment_type_display()))
                elif getattr(person, scope):
                    group = getattr(person, scope)
                    values.add((str(group.pk), group.name))
            result[scope] = sorted(values, key=lambda pair: pair[1])
    if "incident_id" in keys:
        result["incident_id"] = pairs(
            ctx.rows(m.DisciplinaryIncident).filter(status="open"), lambda i: f"{i.employee} / {i.incident:%d-%m-%Y}"
        )
    if "joining" in keys:
        employees = ctx.staff if ctx.admin else ctx.staff.filter(pk=ctx.me.pk)
        result["joining"] = pairs(
            m.JoiningForm.objects.filter(case__employee__in=employees, completed=True),
            lambda f: f"{f.case.employee.employee_code} / {f.kind} v{f.version}",
        )
    if "role" in keys:
        result["role"] = [["member", "Member"], ["chair", "Chair"]]
    if ctx.menu == "confidential-posh-workflow":
        for item in items:
            if "member" in keys and assigned(ctx).filter(case=item, member__chair=True).exists():
                result["member:" + str(item.pk)] = pairs(
                    members(ctx).filter(committee=item.committee), lambda r: str(r.employee)
                )
            evidence = ctx.rows(m.ConfidentialEvidence).filter(case=item).defer("content")
            if item.employee == ctx.me:
                evidence = evidence.filter(owner=ctx.me)
            result["evidence:" + str(item.pk)] = pairs(evidence, lambda r: f"{r.created_at:%d-%m-%Y} / {str(r.pk)[:8]}")
    prefix = {
        "company-policies": "policy",
        "employee-grievance": "grievance",
        "disciplinary-action": "disciplinary",
    }.get(ctx.menu, "compliance")
    mapping = {
        "category": prefix + "-category-master" if prefix != "disciplinary" else "disciplinary-action-master",
        "kind": prefix + "-type-master",
        "frequency": "compliance-frequency-master",
        "committee": "committee-master",
        "form": "statutory-form-master",
        "template_id": "notice-template-master",
    }
    for field, kind in mapping.items():
        if field in keys:
            result[field] = pairs(
                ctx.rows(m.ComplianceMaster).filter(kind=kind, active=True, effective__lte=ctx.day), lambda r: r.title
            )
    return result


def workspace(ctx, allowed, companies):
    data = dict(company=str(ctx.company.pk), companies=companies, commands=allowed, rows=[], choices={}, today=ctx.day)
    if ctx.menu in ("compliance-dashboard", "compliance-reports"):
        names = visible_reports(ctx)
        data["choices"] = {"report": [[name, name] for name in names], "format": [["Excel", "Excel"], ["PDF", "PDF"]]}
        data["rows"] = [dict(id=name, title=name, count=report(ctx, name).count()) for name in names]
    else:
        ordering = "due" if ctx.menu == "compliance-calendar" else "-created_at"
        items = list(records(ctx).order_by(ordering, "pk"))
        data["rows"] = [dict(id=str(item.pk), **describe(ctx, item)) for item in items]
        data["choices"] = choices(ctx, allowed, items)
    audit(ctx.actor, ctx.company, "read")
    return data
