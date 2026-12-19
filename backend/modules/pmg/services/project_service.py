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
        created_by=actor,
        updated_by=actor,
        code=code,
        name=name,
        description=description,
        start_date=start_date,
        end_date=end_date,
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


@transaction.atomic
def save_project_master(*, actor, data, instance=None):
    from django.conf import settings
    from django.utils.module_loading import import_string

    from kernel.tenancy.context import get_current_tenant_id

    if actor.tenant_id != get_current_tenant_id():
        raise DomainError("Invalid tenant.")
    if instance:
        instance = Project.objects.select_for_update().get(pk=instance.pk, is_deleted=False)

    def value(key):
        return data.get(key, getattr(instance, key, None))

    if instance:
        for key in ("company_id", "branch_id"):
            if getattr(instance, key) and value(key) != getattr(instance, key):
                raise DomainError("Existing project links cannot be moved.")
    if set(data) != {"is_active"} or data.get("is_active"):
        if not import_string(settings.MASTER_LINKS_VALID)(
            value("company_id"), value("branch_id"), value("project_manager_id")
        ):
            raise DomainError("Select active records belonging to the same company.")
    for key in ("actual_end_date", "expected_end_date", "end_date"):
        if value("start_date") and value(key) and value(key) < value("start_date"):
            raise DomainError("End dates must follow the start date.")
    if "code" in data:
        data["code"] = data["code"].strip().upper()
        if (
            Project.objects.filter(code__iexact=data["code"], is_deleted=False)
            .exclude(pk=getattr(instance, "pk", None))
            .exists()
        ):
            raise DomainError("Project code already in use.")
    obj = instance or Project(created_by=actor)
    for key, v in data.items():
        setattr(obj, key, v)
    obj.updated_by = actor
    obj.save()
    record_audit(
        actor=actor,
        entity_type="pmg.Project",
        entity_id=obj.pk,
        action="update" if instance else "create",
        changes={"fields": sorted(data)},
    )
    if not instance:
        publish(PROJECT_CREATED, project_created_payload(obj))
    return obj
