"""PUBLIC surface of pmg. Other modules may only import from here (and only via ID-based calls)."""

from modules.pmg.models import Project


def project_exists(project_id) -> bool:
    return Project.objects.filter(id=project_id, is_deleted=False).exists()
