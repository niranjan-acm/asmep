from django.db import models

from .context import get_current_tenant_id


class TenantManager(models.Manager):
    """Default manager for tenant-owned models. Fail-closed when no tenant is set."""

    def get_queryset(self):
        qs = super().get_queryset()
        tenant_id = get_current_tenant_id()
        if tenant_id is None:
            return qs.none()
        return qs.filter(tenant_id=tenant_id)
