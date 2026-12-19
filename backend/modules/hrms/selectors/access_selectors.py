from django.db.models import Q
from django.utils import timezone

from kernel.accounts.models import User
from kernel.audit.models import AuditLog
from kernel.tenancy.context import get_current_tenant_id
from modules.hrms.access import RIGHTS, SCOPED_RIGHTS
from modules.hrms.models import AccessRole, Employee, EmployeeAccess, ScopedRole


def catalog() -> dict:
    return {
        "roles": AccessRole.objects.order_by("name"),
        "permissions": RIGHTS,
        "scoped_permissions": sorted(SCOPED_RIGHTS),
    }


def assignment(employee: Employee) -> dict:
    grant = EmployeeAccess.objects.filter(employee=employee).first()
    if not grant:
        return {"permissions": [], "roles": [], "expires_at": None}
    return {
        "permissions": grant.permissions,
        "roles": list(grant.roles.values_list("id", flat=True)),
        "expires_at": grant.expires_at,
    }


def scoped_roles(employee: Employee):
    return (
        ScopedRole.objects.filter(employee=employee, revoked_at=None, is_active=True)
        .select_related("role", "company", "department")
        .order_by("-valid_from")
    )


def dashboard() -> dict:
    employees = Employee.objects.filter(is_deleted=False).exclude(status__in=["resigned", "terminated"])
    now = timezone.now()
    events = (
        AuditLog.objects.filter(tenant_id=get_current_tenant_id())
        .filter(
            Q(entity_type="hrms.AccessRole")
            | Q(
                action__in=[
                    "set_access",
                    "set_role",
                    "create_login",
                    "change_password",
                    "grant_scope",
                    "revoke_scope",
                    "issue_reset",
                    "complete_reset",
                    "download_document",
                    "download_resume",
                    "download_photo",
                    "read_bank",
                    "read_payslip",
                    "offboard",
                    "bootstrap_admin",
                ]
            )
        )
        .order_by("-created_at")[:50]
    )
    names = dict(
        User.objects.filter(tenant_id=get_current_tenant_id(), id__in=events.values("actor_id")).values_list(
            "pk", "username"
        )
    )
    return {
        "active_logins": employees.filter(user__is_active=True).count(),
        "missing_logins": employees.filter(user=None).count(),
        "roles": AccessRole.objects.count(),
        "scoped_grants": ScopedRole.objects.filter(revoked_at=None, is_active=True, valid_from__lte=now)
        .filter(Q(expires_at=None) | Q(expires_at__gt=now))
        .count(),
        "events": [
            dict(
                id=e.pk,
                actor=names.get(e.actor_id, "System or unavailable"),
                action=e.action,
                entity=e.entity_type,
                target=e.entity_id,
                created_at=e.created_at,
            )
            for e in events
        ],
    }
