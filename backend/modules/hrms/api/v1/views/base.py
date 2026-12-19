from rest_framework import viewsets
from rest_framework.exceptions import NotFound
from rest_framework.permissions import SAFE_METHODS, BasePermission

from kernel.audit.services import record_audit
from kernel.common.api import TenantScopedMixin
from kernel.common.exceptions import DomainError
from kernel.rbac.permissions import ReadOnlyOrHR
from modules.hrms.access import allowed, get_employee, is_admin, is_hr
from modules.hrms.services import master_data


class AdminOnly(BasePermission):
    def has_permission(self, request, view):
        return is_admin(request.user)


class RecruitmentAccess(BasePermission):
    def has_permission(self, request, view):
        if getattr(view, "public_jobs", False) and request.method in SAFE_METHODS:
            return True
        return allowed(request.user, "recruitment.manage")


class ActionAccess(BasePermission):
    def has_permission(self, request, view):
        if view.action in ("create_login", "set_role"):
            return is_admin(request.user)
        right = view.action_rights.get(view.action)
        return allowed(request.user, right) if right else is_hr(request.user)


class HRActionsMixin:
    """Require HR unless the action has an explicit delegated right."""

    action_rights: dict[str, str] = {}
    hr_actions: tuple[str, ...] = ()

    def get_permissions(self):
        perms = super().get_permissions()
        if self.action in self.hr_actions:
            perms.append(ActionAccess())
        return perms


def own_employee(user):
    employee = get_employee(user)
    if employee is None:
        raise DomainError("Your login is not linked to an employee profile.")
    return employee


class MasterDataViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    """Simple master data: anyone in the tenant can read, only HR/Admin can write."""

    permission_classes = [*TenantScopedMixin.permission_classes, ReadOnlyOrHR]
    filter_fields: tuple[str, ...] = ()
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = self.queryset.model.objects.all()
        for field in self.filter_fields:
            value = self.request.query_params.get(field)
            if value not in (None, ""):
                qs = qs.filter(**{field: value})
        return qs

    def perform_create(self, serializer):
        serializer.instance = master_data.create(
            self.queryset.model, actor=self.request.user, **serializer.validated_data
        )

    def perform_update(self, serializer):
        serializer.instance = master_data.update(
            serializer.instance, actor=self.request.user, **serializer.validated_data
        )

    def perform_destroy(self, instance):
        master_data.remove(instance, actor=self.request.user)


__all__ = ["HRActionsMixin", "MasterDataViewSet", "NotFound", "own_employee"]


class SensitiveReadMixin:
    """Record successful reads without copying financial values to audit metadata."""

    audit_action: str

    def finalize_response(self, request, response, *args, **kwargs):
        if request.method == "GET" and response.status_code == 200:
            record_audit(
                actor=request.user,
                action=self.audit_action,
                entity_type=self.queryset.model._meta.label,
                entity_id=kwargs.get("pk", "list"),
            )
            response["Cache-Control"] = "private, no-store"
        return super().finalize_response(request, response, *args, **kwargs)
