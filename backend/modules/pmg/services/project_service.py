from django.db import transaction

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from kernel.events.publisher import publish
from modules.pmg.events.published import PROJECT_CREATED, project_created_payload
from modules.pmg.models import Project


@transaction.atomic
def create_project(*, actor, code: str, name: str, description: str = "", start_date=None, end_date=None) -> Project:
    if Project.objects.filter(code=code, is_deleted=False).exists():
        raise DomainError(f"Project code '{code}' already exists")
    if start_date and end_date and end_date < start_date:
        raise DomainError("end_date cannot be before start_date")

    project = Project.objects.create(
        code=code, name=name, description=description, start_date=start_date, end_date=end_date
    )
    record_audit(
        action="create",
        entity_type="pmg.Project",
        entity_id=project.id,
        actor=actor,
        changes={"code": code, "name": name},
    )
    publish(PROJECT_CREATED, project_created_payload(project))
    return project
