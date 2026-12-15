from datetime import datetime
from uuid import UUID

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from kernel.accounts.models import User
from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.tenancy.context import get_current_tenant_id
from modules.hrms.access import RIGHTS, is_admin
from modules.hrms.models import AccessRole, Employee, EmployeeAccess


def _validate(actor: User, permissions: list[str]) -> list[str]:
    if not is_admin(actor) or actor.tenant_id != get_current_tenant_id():
        raise PermissionDeniedError("Only the tenant admin can manage access.")
    if set(permissions) - RIGHTS.keys():
        raise DomainError("Unknown permission.")
    return sorted(set(permissions))


@transaction.atomic
def save_role(*, actor: User, name: str, permissions: list[str], id: UUID | None = None) -> AccessRole:
    rights = _validate(actor, permissions)
    if id:
        role = AccessRole.objects.select_for_update().filter(pk=id).first()
        if not role:
            raise DomainError("Unknown role.")
    else:
        role = AccessRole()
    if not name.strip() or AccessRole.objects.filter(name__iexact=name.strip()).exclude(pk=role.pk).exists():
        raise DomainError("Choose a unique role name.")
    role.name, role.permissions = name.strip(), rights
    try:
        role.save()
    except IntegrityError as exc:
        raise DomainError("Choose a unique role name.") from exc
    record_audit(
        actor=actor,
        action="update" if id else "create",
        entity_type="hrms.AccessRole",
        entity_id=role.pk,
        changes={"name": role.name, "permissions": rights},
    )
    return role


@transaction.atomic
def set_access(
    *, actor: User, employee: Employee, roles: list[UUID], permissions: list[str], expires_at: datetime | None = None
) -> EmployeeAccess:
    rights = _validate(actor, permissions)
    target = (
        Employee.objects.select_for_update()
        .filter(pk=employee.pk, is_deleted=False, user__tenant_id=actor.tenant_id, user__is_active=True)
        .first()
    )
    if not target or target.user_id == actor.id:
        raise PermissionDeniedError("Choose another employee with an active login.")
    selected = list(AccessRole.objects.filter(pk__in=roles))
    if len(selected) != len(set(roles)):
        raise DomainError("Unknown role.")
    if expires_at and expires_at <= timezone.now():
        raise DomainError("Choose a future expiry.")
    grant, _ = EmployeeAccess.objects.update_or_create(
        employee=target, defaults={"permissions": rights, "expires_at": expires_at}
    )
    grant.roles.set(selected)
    record_audit(
        actor=actor,
        action="set_access",
        entity_type="hrms.Employee",
        entity_id=target.id,
        changes={
            "roles": [str(r.id) for r in selected],
            "permissions": rights,
            "expires_at": expires_at.isoformat() if expires_at else None,
        },
    )
    return grant


@transaction.atomic
def change_password(*, actor: User, current_password: str, new_password: str) -> None:
    user = User.objects.select_for_update().get(pk=actor.pk, tenant_id=get_current_tenant_id(), is_active=True)
    if not user.check_password(current_password):
        raise DomainError("Current password is incorrect.")
    if current_password == new_password:
        raise DomainError("Choose a different password.")
    try:
        validate_password(new_password, user)
    except ValidationError as exc:
        raise DomainError(" ".join(exc.messages)) from exc
    user.set_password(new_password)
    user.save(update_fields=["password"])
    record_audit(actor=user, action="change_password", entity_type="accounts.User", entity_id=user.id)
