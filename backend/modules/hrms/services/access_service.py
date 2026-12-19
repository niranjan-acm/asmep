from datetime import datetime
from uuid import UUID

from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from kernel.accounts.models import User
from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.tenancy.context import get_current_tenant_id, tenant_context
from modules.hrms.access import RIGHTS, SCOPED_RIGHTS, is_admin
from modules.hrms.models import AccessRole, Company, Department, Employee, EmployeeAccess, ScopedRole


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
        if not role or role.is_system:
            raise DomainError("Unknown or protected role.")
    else:
        role = AccessRole()
    if not name.strip() or AccessRole.objects.filter(name__iexact=name.strip()).exclude(pk=role.pk).exists():
        raise DomainError("Choose a unique role name.")
    if (
        id
        and set(rights) - SCOPED_RIGHTS
        and ScopedRole.objects.filter(role=role, revoked_at=None)
        .filter(Q(expires_at=None) | Q(expires_at__gt=timezone.now()))
        .exists()
    ):
        raise DomainError("Revoke scoped assignments before adding tenant-wide permissions.")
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
        target_user_id=target.user_id,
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
    record_audit(
        actor=user, action="change_password", target_user_id=user.id, entity_type="accounts.User", entity_id=user.id
    )


@transaction.atomic
def assign_scope(
    *,
    actor: User,
    employee: Employee,
    role: UUID,
    scope: str,
    company: UUID | None = None,
    department: UUID | None = None,
    valid_from: datetime | None = None,
    expires_at: datetime | None = None,
) -> ScopedRole:
    _validate(actor, [])
    target = (
        Employee.objects.select_for_update()
        .filter(pk=employee.pk, is_deleted=False, user__tenant_id=actor.tenant_id, user__is_active=True)
        .exclude(status__in=["resigned", "terminated"])
        .first()
    )
    if not target or target.user_id == actor.pk:
        raise PermissionDeniedError("Choose another employee with an active login.")
    selected = AccessRole.objects.select_for_update().filter(pk=role).first()
    if not selected or not selected.permissions or set(selected.permissions) - SCOPED_RIGHTS:
        raise DomainError("Use a role with only directory, leave approval or attendance approval permissions.")
    if (
        scope not in ScopedRole.Scope.values
        or bool(company) != (scope in ("company", "department"))
        or bool(department) != (scope == "department")
    ):
        raise DomainError("Provide exactly the fields required by this scope.")
    if company and not Company.objects.filter(pk=company, is_active=True).exists():
        raise DomainError("Unknown or inactive company.")
    if department and not Department.objects.filter(pk=department, company_id=company, is_active=True).exists():
        raise DomainError("Choose an active department in that company.")
    now = timezone.now()
    start = valid_from or now
    if expires_at and expires_at <= max(now, start):
        raise DomainError("Expiry must be in the future and after the start.")
    fields = dict(employee=target, role=selected, scope=scope, company_id=company, department_id=department)
    existing = ScopedRole.objects.filter(**fields, revoked_at=None, is_active=True).filter(
        Q(expires_at=None) | Q(expires_at__gt=start)
    )
    if expires_at:
        existing = existing.filter(valid_from__lt=expires_at)
    if existing.exists():
        raise DomainError("This assignment overlaps an existing grant.")
    grant = ScopedRole.objects.create(
        **fields, user_id=target.user_id, assigned_by=actor, valid_from=start, expires_at=expires_at
    )
    record_audit(
        actor=actor,
        action="grant_scope",
        target_user_id=target.user_id,
        entity_type="hrms.Employee",
        entity_id=target.pk,
        changes={"grant": str(grant.pk), "scope": scope, "role": str(role)},
    )
    return grant


@transaction.atomic
def revoke_scope(*, actor: User, employee: Employee, grant_id: UUID) -> None:
    _validate(actor, [])
    grant = ScopedRole.objects.select_for_update().filter(employee=employee, pk=grant_id, revoked_at=None).first()
    if not grant or employee.user_id == actor.id:
        raise DomainError("Unknown active assignment.")
    grant.revoked_at = timezone.now()
    grant.is_active = False
    grant.save(update_fields=["is_active", "revoked_at", "updated_at"])
    record_audit(
        actor=actor,
        action="revoke_scope",
        target_user_id=grant.user_id or employee.user_id,
        entity_type="hrms.Employee",
        entity_id=employee.pk,
        changes={"grant": str(grant.pk)},
    )


@transaction.atomic
def issue_reset(*, actor: User, employee: Employee) -> str:
    _validate(actor, [])
    target = (
        Employee.objects.select_for_update()
        .filter(pk=employee.pk, is_deleted=False)
        .exclude(status__in=["resigned", "terminated"])
        .first()
    )
    user = (
        User.objects.select_for_update().filter(pk=target.user_id, tenant_id=actor.tenant_id, is_active=True).first()
        if target
        else None
    )
    if not user or user.pk == actor.pk or user.is_superuser or user.is_staff:
        raise PermissionDeniedError("Choose another active employee login.")
    user.set_unusable_password()
    user.save(update_fields=["password"])
    record_audit(
        actor=actor, action="issue_reset", target_user_id=user.id, entity_type="hrms.Employee", entity_id=target.pk
    )
    return default_token_generator.make_token(user)


@transaction.atomic
def redeem_reset(*, username: str, token: str, new_password: str) -> None:
    user = User.objects.select_for_update().filter(username=username, is_active=True, tenant__isnull=False).first()
    if not user or user.has_usable_password() or not default_token_generator.check_token(user, token):
        raise DomainError("Invalid or expired reset code.")
    with tenant_context(user.tenant_id):
        if (
            not Employee.objects.filter(user=user, is_deleted=False)
            .exclude(status__in=["resigned", "terminated"])
            .exists()
        ):
            raise DomainError("Invalid or expired reset code.")
        try:
            validate_password(new_password, user)
        except ValidationError as exc:
            raise DomainError(" ".join(exc.messages)) from exc
        user.set_password(new_password)
        user.save(update_fields=["password"])
        record_audit(
            actor=user, action="complete_reset", target_user_id=user.id, entity_type="accounts.User", entity_id=user.id
        )
