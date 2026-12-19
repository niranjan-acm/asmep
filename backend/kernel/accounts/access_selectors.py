from django.conf import settings
from django.db.models import Exists, OuterRef, Prefetch, Q, Subquery
from django.utils import timezone
from django.utils.module_loading import import_string

from kernel.accounts.models import User, UserRole, UserRoleSession
from kernel.audit.models import AuditLog


def open_sessions(tenant_id):
    return (
        UserRoleSession.objects.filter(
            tenant_id=tenant_id,
            user__tenant_id=tenant_id,
            role_assignment__tenant_id=tenant_id,
            role_assignment__role__tenant_id=tenant_id,
            is_active=True,
            revoked_at=None,
            expires_at__gt=timezone.now(),
        )
        .select_related("user", "role_assignment__role")
        .order_by("-login_at", "pk")
    )


def directory(tenant_id):
    now = timezone.now()
    grants = (
        UserRole.objects.filter(
            tenant_id=tenant_id,
            is_active=True,
            revoked_at=None,
            role__tenant_id=tenant_id,
            role__is_active=True,
            valid_from__lte=now,
        )
        .filter(Q(expires_at=None) | Q(expires_at__gt=now))
        .select_related("role")
    )

    return (
        User.objects.filter(tenant_id=tenant_id)
        .prefetch_related(Prefetch("role_assignments", queryset=grants, to_attr="directory_grants"))
        .annotate(
            employee_code=import_string(settings.ACCOUNT_EMPLOYEE_CODE)(tenant_id),
            signed_in=Exists(open_sessions(tenant_id).filter(user_id=OuterRef("pk"))),
        )
        .order_by("username", "pk")
    )


def history(tenant_id):
    actors = User.objects.filter(tenant_id=tenant_id, pk=OuterRef("actor_id"))
    return (
        AuditLog.objects.filter(
            tenant_id=tenant_id,
            entity_type__in=[
                "accounts." + name
                for name in (
                    "User",
                    "UserRole",
                    "UserRoleSession",
                    "AccessRole",
                    "RolePermission",
                    "MenuMaster",
                    "ModuleMaster",
                )
            ],
        )
        .annotate(actor=Subquery(actors.values("username")[:1]))
        .order_by("-created_at", "-pk")
    )
