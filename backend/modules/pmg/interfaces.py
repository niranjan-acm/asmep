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


def project_matches(project_id, company_id, branch_id):
    from django.db import models

    return (
        Project.objects.filter(pk=project_id, company_id=company_id, is_deleted=False, is_active=True)
        .filter(models.Q(branch_id=None) | models.Q(branch_id=branch_id))
        .exists()
    )
