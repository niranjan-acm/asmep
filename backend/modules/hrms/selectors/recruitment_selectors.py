from uuid import UUID

from django.db.models import Count, F, Q
from django.utils import timezone

from kernel.common.exceptions import DomainError
from modules.hrms.models import (
    Applicant,
    Branch,
    Company,
    Department,
    Designation,
    Employee,
    EmploymentType,
    Grade,
    JobPosting,
    Location,
    Qualification,
    Skill,
)


def jobs(params, *, manage=False):
    qs = JobPosting.objects.all()
    qs = qs.annotate(
        hired_count=Count("applicants", filter=Q(applicants__status=Applicant.Status.HIRED)),
        reserved_count=Count("applicants", filter=Q(applicants__status=Applicant.Status.ONBOARDING)),
    )
    if manage:
        qs = qs.prefetch_related("skill_links")
    else:
        qs = qs.filter(
            Q(closes_on__isnull=True) | Q(closes_on__gte=timezone.localdate()),
            status=JobPosting.Status.OPEN,
            visibility__in=(JobPosting.Visibility.INTERNAL, JobPosting.Visibility.BOTH),
            company__is_active=True,
            company__tenant_id=F("tenant_id"),
            openings__gt=F("hired_count") + F("reserved_count"),
        )
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    for field in ("company", "department"):
        if params.get(field):
            try:
                value = UUID(params[field])
            except ValueError as exc:
                raise DomainError("Invalid vacancy filter.") from exc
            qs = qs.filter(**{field + "_id": value})
    if search := params.get("search", "").strip():
        qs = qs.filter(Q(title__icontains=search) | Q(vacancy_code__icontains=search))
    return qs.order_by("-created_at", "-pk")


def vacancy_choices():
    catalogues = {
        "company": (Company, "name"),
        "branch": (Branch, "branch_name"),
        "department": (Department, "name"),
        "designation": (Designation, "name"),
        "location": (Location, "name"),
        "grade": (Grade, "grade_name"),
        "employment_type_master": (EmploymentType, "type_name"),
        "qualification": (Qualification, "qualification_name"),
        "skills": (Skill, "skill_name"),
    }
    result = {}
    for key, (model, label) in catalogues.items():
        result[key] = [
            {
                "id": row.pk,
                "name": getattr(row, label),
                "company": getattr(row, "company_id", None),
                "branch": getattr(row, "branch_id", None),
                "code": getattr(row, "type_code", ""),
            }
            for row in model.objects.filter(is_active=True).order_by(label, "pk")
        ]
    managers = Employee.objects.filter(is_deleted=False, profile_status="active").exclude(
        status__in=("resigned", "terminated")
    )
    result["hiring_manager"] = [
        {"id": row.pk, "name": f"{row.employee_code} · {row.full_name}", "company": row.company_id}
        for row in managers.order_by("employee_code")
    ]
    return result


def applicants(params):
    qs = Applicant.objects.select_related("job")
    if params.get("job"):
        try:
            qs = qs.filter(job_id=UUID(params["job"]))
        except ValueError as exc:
            raise DomainError("Invalid vacancy.") from exc
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    if term := params.get("search", "").strip():
        qs = qs.filter(
            Q(full_name__icontains=term) | Q(job__title__icontains=term) | Q(job__vacancy_code__icontains=term)
        )
    return qs.order_by("-created_at", "-pk")
