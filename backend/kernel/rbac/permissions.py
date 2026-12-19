from rest_framework.permissions import SAFE_METHODS, BasePermission

from kernel.rbac.policy import current_role
from kernel.rbac.roles import HR_ROLES


class IsTenantMember(BasePermission):
    message = "User is not attached to a tenant."

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.tenant_id)


class IsHROrAdmin(BasePermission):
    message = "Only HR or Admin can perform this action."

    def has_permission(self, request, view) -> bool:
        return bool(request.user.is_authenticated and current_role(request.user) in HR_ROLES)


class ReadOnlyOrHR(BasePermission):
    """Any tenant member may read; only HR/Admin may write. For master data (departments, shifts...)."""

    message = "Only HR or Admin can modify this resource."

    def has_permission(self, request, view) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user.is_authenticated and current_role(request.user) in HR_ROLES)
