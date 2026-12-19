from django.db import models, transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from kernel.accounts.models import AccessRole, MenuMaster, ModuleMaster, RolePermission, UserRole, UserRoleSession
from kernel.audit.services import record_audit
from kernel.rbac.policy import administrator, valid_scope
from kernel.tenancy.context import get_current_tenant_id


@transaction.atomic
def save_resource(*, actor, serializer, child=False, deactivate=False):
    if not administrator(actor) or actor.tenant_id != get_current_tenant_id():
        raise PermissionDenied()
    model = serializer.Meta.model
    obj = serializer.instance
    if obj:
        obj = model.objects.select_for_update().get(pk=obj.pk)
        serializer.instance = obj
    data = serializer.validated_data

    def value(key):
        return data.get(key, getattr(obj, key, None))

    for key in ("role", "module", "menu", "parent", "user"):
        related = value(key)
        if related and related.tenant_id != actor.tenant_id:
            raise ValidationError("Invalid tenant.")
    updates = {"is_active": False} if deactivate else {}
    if model is AccessRole:
        if obj and obj.is_system:
            raise PermissionDenied("System roles are protected.")
        if not value("code"):
            raise ValidationError("Role code is required.")
        if obj and value("code") != obj.code and obj.code:
            raise ValidationError("Role code is immutable.")
    if model is ModuleMaster and obj and value("module_code") != obj.module_code:
        raise ValidationError("Module code is immutable.")
    if model is ModuleMaster and obj and obj.module_code == "GLOBAL" and (deactivate or not value("is_active")):
        raise PermissionDenied("Keep Global enabled for access administration.")
    if model is MenuMaster:
        if obj and obj.module.module_code == "GLOBAL" and (deactivate or not value("is_active")):
            raise PermissionDenied("Keep administration menus enabled.")
        parent = value("parent")
        if bool(parent) != child or (
            parent and (parent.parent_id or parent.module_id != value("module").pk or parent == obj)
        ):
            raise ValidationError("Select a top-level menu in the same module.")
        if not value("menu_code"):
            raise ValidationError("Menu code is required.")
        if obj and (
            obj.module_id != value("module").pk
            or (obj.menu_code and value("menu_code") != obj.menu_code)
            or obj.parent_id != getattr(parent, "pk", None)
        ):
            raise ValidationError("Menu identifiers and hierarchy are immutable.")
    if model is RolePermission:
        menu = value("menu")
        if menu and menu.module_id != value("module").pk:
            raise ValidationError("Invalid menu for module.")
        if value("role").code == "SUPER_ADMIN" or (obj and obj.role.code == "SUPER_ADMIN"):
            raise PermissionDenied("Administrator rules are protected.")
    if model is UserRole:
        if obj and any(
            key in data and data[key] != getattr(obj, key) for key in ("user", "role", "scope_id", "scope_type")
        ):
            raise ValidationError("Revoke this assignment and create a new one.")
        user = value("user")
        role = value("role")
        if user == actor or (role.is_system and role.code == "SUPER_ADMIN"):
            raise PermissionDenied("Administrator and own assignments are protected.")
        if not deactivate and value("is_active") is not False:
            type(user).objects.select_for_update().get(pk=user.pk)
            matching = UserRole.objects.filter(
                user=user,
                role=role,
                scope_type=value("scope_type"),
                scope_id=value("scope_id"),
                revoked_at=None,
                is_active=True,
            ).exclude(pk=getattr(obj, "pk", None))
            if value("expires_at"):
                matching = matching.filter(valid_from__lt=value("expires_at"))
            if matching.filter(
                models.Q(expires_at=None) | models.Q(expires_at__gt=value("valid_from") or timezone.now())
            ).exists():
                raise ValidationError("This role and scope already have an overlapping assignment.")
        if obj and obj.revoked_at:
            raise ValidationError("Assignment is revoked.")
        if not obj:
            updates["assigned_by"] = actor
        if deactivate:
            updates.update(revoked_at=timezone.now(), is_default=False)
        if not deactivate:
            candidate = UserRole(user=user, role=role, scope_type=value("scope_type"), scope_id=value("scope_id"))
            if not role.is_active or not user.is_active or not valid_scope(candidate):
                raise ValidationError("Invalid assignment scope or inactive principal.")
            if role.is_system and role.code == "EMPLOYEE" and candidate.scope_type != "self":
                raise ValidationError("Employee requires self scope.")
            if value("expires_at") and value("expires_at") <= (value("valid_from") or timezone.now()):
                raise ValidationError("Invalid expiry.")
            if value("is_default") and value("is_active") is not False:
                for previous in (
                    UserRole.objects.select_for_update()
                    .filter(user=user, is_default=True)
                    .exclude(pk=getattr(obj, "pk", None))
                ):
                    previous.is_default = False
                    previous.save(update_fields=["is_default", "updated_at"])
                    record_audit(
                        actor=actor,
                        action="clear_default",
                        entity_type="accounts.UserRole",
                        entity_id=previous.pk,
                        target_user_id=user.pk,
                    )
    saved = serializer.save(**updates)
    if not saved.is_active and model in (AccessRole, UserRole):
        filters = {"role_assignment": saved} if model is UserRole else {"role_assignment__role": saved}
        UserRoleSession.objects.filter(**filters, is_active=True).update(is_active=False, revoked_at=timezone.now())
    record_audit(
        actor=actor,
        action="deactivate" if deactivate else ("update" if obj else "create"),
        entity_type=saved._meta.label,
        entity_id=saved.pk,
        target_user_id=getattr(saved, "user_id", None),
        changes={"fields": sorted(data)},
    )
    return saved


@transaction.atomic
def revoke_session(*, actor, session_id):
    from rest_framework.exceptions import NotFound

    from kernel.rbac.policy import Policy

    if (
        not administrator(actor)
        or actor.tenant_id != get_current_tenant_id()
        or not getattr(actor, "role_session", None)
        or not Policy(actor.active_assignment).permits("GLOBAL", "users", "edit")
    ):
        raise PermissionDenied()
    if actor.role_session.pk == session_id:
        raise ValidationError("Use Sign out for your current session.")
    session = (
        UserRoleSession.objects.select_for_update()
        .filter(
            pk=session_id,
            tenant_id=actor.tenant_id,
            user__tenant_id=actor.tenant_id,
            is_active=True,
            revoked_at=None,
            expires_at__gt=timezone.now(),
        )
        .first()
    )
    if not session:
        raise NotFound()
    session.revoked_at = timezone.now()
    session.is_active = False
    session.session_version += 1
    session.save(update_fields=["revoked_at", "is_active", "session_version", "updated_at"])
    record_audit(
        actor=actor,
        action="revoke_session",
        entity_type="accounts.UserRoleSession",
        entity_id=session.pk,
        target_user_id=session.user_id,
    )
