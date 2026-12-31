from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404

from modules.hrms.access import onboarding_rights
from modules.hrms.models import Applicant, Employee, OnboardingCase
from modules.hrms.selectors.offer import signed_offer
from modules.hrms.services import employee_code


def require(actor, action="view"):
    if "onboarding." + action not in onboarding_rights(actor):
        raise PermissionDenied


def cases(actor):
    require(actor)
    return (
        OnboardingCase.objects.filter(
            employee__tenant_id=actor.tenant_id,
            application__tenant_id=actor.tenant_id,
            application__job__tenant_id=actor.tenant_id,
            offer__tenant_id=actor.tenant_id,
            proposal__tenant_id=actor.tenant_id,
            employee__company__tenant_id=actor.tenant_id,
        )
        .select_related("employee__company", "offer", "application__job", "proposal")
        .order_by("-created_at", "-pk")
    )


def summary(row):
    return dict(
        id=row.pk,
        application=row.application_id,
        employee=row.employee_id,
        name=row.employee.full_name,
        code=row.employee.employee_code,
        company=row.employee.company.name,
        position=row.application.job.title,
        expected_joining=row.expected_joining,
        status=row.status,
        offer=row.offer.reference,
        annual=row.proposal.snapshot["annual"]["total_ctc"],
        revision=row.proposal.revision,
    )


def listing(actor, page=1, search="", status="", application=None):
    items = cases(actor)
    if application:
        items = items.filter(application_id=application)
    if search:
        items = items.filter(
            Q(application__full_name__icontains=search)
            | Q(employee__employee_code__icontains=search)
            | Q(employee__company__name__icontains=search)
            | Q(application__job__title__icontains=search)
            | Q(employee__department__name__icontains=search)
        )
    total = items.count()
    reserved = items.filter(application__status="onboarding").count()
    if status:
        items = items.filter(status=status)
    return dict(
        total=total,
        reserved=reserved,
        count=items.count(),
        results=[summary(row) for row in items[(page - 1) * 15 : page * 15]],
    )


def managers(company_id):
    return Employee.objects.filter(company_id=company_id, is_deleted=False, profile_status="active").exclude(
        status__in=["resigned", "terminated", "pre_onboarding", "not_joined"]
    )


def preview(actor, application, offer):
    require(actor, "start")
    app = get_object_or_404(
        Applicant.objects.filter(job__tenant_id=actor.tenant_id, job__company__tenant_id=actor.tenant_id),
        pk=application,
    )
    item = signed_offer(app, offer)
    job = app.job

    def label(obj, key="name"):
        return getattr(obj, key) if obj and obj.tenant_id == actor.tenant_id else ""

    return dict(
        application=app.pk,
        offer=item.pk,
        name=app.full_name,
        email=app.email,
        company=job.company.name,
        branch=label(job.branch, "branch_name"),
        department=label(job.department),
        designation=label(job.designation) or job.title,
        grade=label(job.grade, "grade_name"),
        employment=label(job.employment_type_master, "type_name") or job.employment_type.replace("_", " ").title(),
        annual=item.proposal.snapshot["annual"]["total_ctc"],
        joining=item.joining,
        code=employee_code.preview(),
        managers=[dict(id=e.pk, name=f"{e.employee_code} · {e.full_name}") for e in managers(job.company_id)],
    )
