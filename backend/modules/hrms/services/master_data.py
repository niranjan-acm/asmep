"""Generic create/update/remove for simple master data (company, department, shift, ...)."""

from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError


def _jsonable(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(getattr(value, "pk", value))


def _entity(model) -> str:
    return f"hrms.{model.__name__}"


@transaction.atomic
def create(model, *, actor, **data):
    try:
        with transaction.atomic():
            obj = model.objects.create(**data)
    except IntegrityError as exc:
        raise DomainError("A record with these values already exists.") from exc
    record_audit(
        action="create",
        entity_type=_entity(model),
        entity_id=obj.pk,
        actor=actor,
        changes={k: _jsonable(v) for k, v in data.items()},
    )
    return obj


@transaction.atomic
def update(obj, *, actor, **data):
    changes = {}
    for field, value in data.items():
        if getattr(obj, field) != value:
            changes[field] = _jsonable(value)
            setattr(obj, field, value)
    if changes:
        try:
            with transaction.atomic():
                obj.save()
        except IntegrityError as exc:
            raise DomainError("A record with these values already exists.") from exc
        record_audit(
            action="update",
            entity_type=_entity(type(obj)),
            entity_id=obj.pk,
            actor=actor,
            changes=changes,
        )
    return obj


@transaction.atomic
def remove(obj, *, actor):
    """Deactivate when the model supports it; otherwise delete (blocked if referenced)."""
    pk, entity = obj.pk, _entity(type(obj))
    if hasattr(obj, "is_active"):
        obj.is_active = False
        obj.save(update_fields=["is_active", "updated_at"])
        record_audit(action="deactivate", entity_type=entity, entity_id=pk, actor=actor)
        return
    try:
        with transaction.atomic():
            obj.delete()
    except ProtectedError as exc:
        raise DomainError("This record is in use and cannot be deleted.") from exc
    record_audit(action="delete", entity_type=entity, entity_id=pk, actor=actor)
