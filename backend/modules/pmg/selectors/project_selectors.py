from modules.pmg.models import Project


def list_projects(*, status: str | None = None):
    qs = Project.objects.filter(is_deleted=False)
    if status:
        qs = qs.filter(status=status)
    return qs
