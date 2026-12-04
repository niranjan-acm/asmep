from rest_framework import viewsets
from rest_framework.exceptions import NotFound

from kernel.common.api import TenantScopedMixin
from kernel.common.exceptions import DomainError
from kernel.rbac.permissions import IsHROrAdmin, ReadOnlyOrHR
from modules.hrms.access import get_employee
from modules.hrms.services import master_data


class HRActionsMixin:
    """Actions listed in `hr_actions` additionally require the Admin/HR role."""

    hr_actions: tuple[str, ...] = ()

    def get_permissions(self):
        perms = super().get_permissions()
        if self.action in self.hr_actions:
            perms.append(IsHROrAdmin())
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
