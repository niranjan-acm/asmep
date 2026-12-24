"""Generic create/update/remove for simple master data (company, department, shift, ...)."""

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils.module_loading import import_string

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from kernel.common.models import MasterRecord
from kernel.tenancy.context import get_current_tenant_id
from modules.hrms.models import Department, DocumentType, Location
from modules.hrms.models.core import Company, InterviewType, RecruitmentSource


def validate_master(model, data, actor, obj=None):
    if not issubclass(model, MasterRecord):
        return
    tenant = get_current_tenant_id()
    if not tenant or actor.tenant_id != tenant or (obj and obj.tenant_id != tenant):
        raise DomainError("Invalid organization.")

    if model in (RecruitmentSource, InterviewType):
        prefix = "source" if model is RecruitmentSource else "type"
        for suffix in ("code", "name"):
            key = f"{prefix}_{suffix}"
            if obj is not None and key not in data:
                continue
            value = data.get(key)
            if not isinstance(value, str) or not value.strip():
                raise DomainError(f"Enter a {suffix}.")
            data[key] = value.strip()
            if len(data[key]) > model._meta.get_field(key).max_length:
                raise DomainError(f"Master {suffix} is too long.")

    def get(field):
        return data.get(field, getattr(obj, field, None))

    if obj and "company" in data and getattr(obj, "company_id", None) and data["company"] != obj.company:
        raise DomainError("Company cannot be reassigned.")
    company = get("company")
    if company:
        if not Company.objects.select_for_update().filter(pk=company.pk, is_active=True).exists():
            if not (obj and set(data) == {"is_active"} and not data["is_active"]):
                raise DomainError("Select an active company.")
    for key in ("branch", "parent", "head", "branch_head"):
        ref = get(key)
        if not ref:
            continue
        if ref.tenant_id != tenant or ref.company_id != getattr(company, "pk", None):
            raise DomainError("Select a record from the same company.")
        if (key in data or data.get("is_active")) and (
            not getattr(ref, "is_active", True)
            or getattr(ref, "is_deleted", False)
            or getattr(ref, "status", "") in ("resigned", "terminated")
        ):
            raise DomainError("The selected record is inactive.")
    for key in list(data):
        if key == "code" or key.endswith("_code") and key != "postal_code":
            val = (data[key] or "").strip().upper()
            field = model._meta.get_field(key)
            if len(val) > field.max_length or not val and not field.null:
                raise DomainError("Invalid master code.")
            data[key] = val or None
    if model is Department:
        if obj and "parent" in data and data["parent"]:
            data["parent"] = Department.objects.get(pk=data["parent"].pk)
        if (
            "code" in data
            and Department.objects.filter(company=company, code__iexact=data["code"])
            .exclude(pk=getattr(obj, "pk", None))
            .exists()
        ):
            raise DomainError("Department code already exists in this company.")
        node = get("parent")
        seen = {obj.pk} if obj else set()
        while node:
            if node.pk in seen:
                raise DomainError("Department hierarchy contains a cycle.")
            seen.add(node.pk)
            node = node.parent
    if model is Location:
        try:
            ZoneInfo(get("timezone") or "Asia/Kolkata")
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise DomainError("Invalid time zone.") from exc
        lat, lon = get("latitude"), get("longitude")
        if (lat is None) != (lon is None) or get("geofence_enabled") and (lat is None or not get("geofence_radius")):
            raise DomainError("Provide both coordinates and a positive radius for geofencing.")
        if get("project_id") and (
            not obj or {"project_id", "branch", "company"}.intersection(data) or data.get("is_active")
        ):
            if not import_string(settings.MASTER_PROJECT_VALID)(
                get("project_id"), company.pk, getattr(get("branch"), "pk", None)
            ):
                raise DomainError("Select an active project for this company and branch.")
    if model is DocumentType and "allowed_file_types" in data:
        types = data["allowed_file_types"]
        if not isinstance(types, list) or any(
            not isinstance(x, str) or not x.strip().lstrip(".").isalnum() for x in types
        ):
            raise DomainError("Enter file extensions such as pdf and jpg.")
        data["allowed_file_types"] = sorted({x.strip().lower().lstrip(".") for x in types})


def _audit_value(model, field, value):
    if model is Company and field in {"pan", "tan", "cin", "gstin", "registration_number", "tax_id"}:
        return "[redacted]"
    return _jsonable(value)


def _jsonable(value):
    if value is None or isinstance(value, str | int | float | bool):
        return value
    return str(getattr(value, "pk", value))


def _entity(model) -> str:
    return f"hrms.{model.__name__}"


@transaction.atomic
def create(model, *, actor, **data):
    validate_master(model, data, actor)
    if issubclass(model, MasterRecord):
        data.update(created_by=actor, updated_by=actor)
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
        changes={k: _audit_value(model, k, v) for k, v in data.items()},
    )
    return obj


@transaction.atomic
def update(obj, *, actor, **data):
    if isinstance(obj, MasterRecord):
        obj = type(obj).objects.select_for_update().get(pk=obj.pk)
    validate_master(type(obj), data, actor, obj)
    changes = {}
    for field, value in data.items():
        if getattr(obj, field) != value:
            changes[field] = _audit_value(type(obj), field, value)
            setattr(obj, field, value)
    if changes:
        try:
            with transaction.atomic():
                if isinstance(obj, MasterRecord):
                    obj.updated_by = actor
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
        fields = ["is_active", "updated_at"]
        if isinstance(obj, MasterRecord):
            obj.updated_by = actor
            fields.append("updated_by")
        obj.save(update_fields=fields)
        record_audit(action="deactivate", entity_type=entity, entity_id=pk, actor=actor)
        return
    try:
        with transaction.atomic():
            obj.delete()
    except ProtectedError as exc:
        raise DomainError("This record is in use and cannot be deleted.") from exc
    record_audit(action="delete", entity_type=entity, entity_id=pk, actor=actor)
