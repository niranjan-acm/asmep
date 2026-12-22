"""PUBLIC surface of pmg. Other modules may only import from here (and only via ID-based calls)."""

from modules.pmg.models import Project


def project_exists(project_id) -> bool:
    return Project.objects.filter(id=project_id, is_deleted=False, is_active=True).exists()


def project_labels(project_ids):
    """Return display data only for live projects in the bound tenant."""
    return {
        pk: (code, name)
        for pk, code, name in Project.objects.filter(pk__in=project_ids, is_deleted=False, is_active=True).values_list(
            "pk", "code", "name"
        )
    }


def _eligible_projects(company_id, branch_id):
    from django.db import models

    return Project.objects.filter(company_id=company_id, is_deleted=False, is_active=True).filter(
        models.Q(branch_id=None) | models.Q(branch_id=branch_id)
    )


def project_matches(project_id, company_id, branch_id):
    return _eligible_projects(company_id, branch_id).filter(pk=project_id).exists()


def employee_project_options(company_id, branch_id):
    if not company_id:
        return []
    projects = _eligible_projects(company_id, branch_id).order_by("code")
    return [[str(pk), f"{code} - {name}"] for pk, code, name in projects.values_list("pk", "code", "name")]
