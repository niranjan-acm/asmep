from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as PasswordError
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.module_loading import import_string
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from kernel.accounts.models import AccessRole, User, UserRole, UserRoleSession
from kernel.audit.services import record_audit
from kernel.rbac.policy import Policy, administrator
from kernel.tenancy.context import get_current_tenant_id


def protected(user):
    return user.is_superuser or user.is_staff or user.role == "admin"


@transaction.atomic
def save_account(*, actor, values, user_id=None):
    if (
        not administrator(actor)
        or actor.tenant_id != get_current_tenant_id()
        or not getattr(actor, "role_session", None)
    ):
        raise PermissionDenied()
    policy = Policy(actor.active_assignment)
    if not policy.permits("GLOBAL", "users", "edit" if user_id else "add"):
        raise PermissionDenied()
    if user_id:
        user = User.objects.select_for_update().filter(pk=user_id, tenant_id=actor.tenant_id).first()
        if not user:
            raise NotFound()
        if user.pk == actor.pk or protected(user):
            raise PermissionDenied("This account is protected.")
    else:
        user = User(tenant_id=actor.tenant_id)
    fields = {"username", "first_name", "last_name", "email", "is_active"}
    for key in fields.intersection(values):
        setattr(user, key, values[key])
    user.username = User.normalize_username(user.username)
    if (
        not user.username
        or len(user.username) > 150
        or User.objects.filter(username__iexact=user.username).exclude(pk=user.pk).exists()
    ):
        raise ValidationError({"username": "Choose another username."})
    password = values.get("password")
    if password:
        try:
            validate_password(password, user=user)
        except PasswordError as exc:
            raise ValidationError({"password": exc.messages}) from exc
        user.set_password(password)
    elif not user_id:
        raise ValidationError({"password": "Password required."})
    employee = values.get("employee_id")
    try:
        user.save()
        import_string(settings.ACCOUNT_EMPLOYEE_LINK)(actor, user, employee)
        if employee:
            if not policy.permits("GLOBAL", "user-role-mapping", "add"):
                raise PermissionDenied()
            baseline = AccessRole.objects.filter(code="EMPLOYEE", is_system=True, is_active=True).first()
            if not baseline:
                raise ValidationError("Employee role unavailable.")
            grant = UserRole.objects.create(user=user, role=baseline, scope_type="self", assigned_by=actor)
            record_audit(
                actor=actor,
                action="create",
                entity_type="accounts.UserRole",
                entity_id=grant.pk,
                target_user_id=user.pk,
            )
    except IntegrityError as exc:
        raise ValidationError("Username or employee link already in use.") from exc
    if user_id and (password or not user.is_active or employee):
        UserRoleSession.objects.filter(user=user, is_active=True).update(is_active=False, revoked_at=timezone.now())
    action = "create_user" if not user_id else "reset_password" if password else "update_user"
    record_audit(
        actor=actor,
        action=action,
        entity_type="accounts.User",
        entity_id=user.pk,
        target_user_id=user.pk,
        changes={"fields": sorted(fields.intersection(values))},
    )
    return user
