from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.rbac.permissions import IsTenantMember
from kernel.rbac.policy import HasRolePermission
from kernel.tenancy.context import clear_current_tenant, set_current_tenant


class TenantScopedMixin:
    """Put FIRST in the MRO of every business API view. Binds the user's tenant for the request."""

    permission_classes = [IsAuthenticated, IsTenantMember, HasRolePermission]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        set_current_tenant(request.user.tenant_id)

    def finalize_response(self, request, response, *args, **kwargs):
        clear_current_tenant()
        return super().finalize_response(request, response, *args, **kwargs)


def exception_handler(exc, context):
    """Map domain exceptions to clean HTTP errors so views never need try/except."""
    if isinstance(exc, DomainError):
        return Response({"detail": str(exc)}, status=400)
    if isinstance(exc, PermissionDeniedError):
        return Response({"detail": str(exc)}, status=403)
    return drf_exception_handler(exc, context)
