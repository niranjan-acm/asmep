from django.db import models

from kernel.common.models import TenantOwnedModel


class AccessRole(TenantOwnedModel):
    name = models.CharField(max_length=80)
    permissions = models.JSONField(default=list)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "name"], name="unique_hr_access_role")]


class EmployeeAccess(TenantOwnedModel):
    employee = models.OneToOneField("hrms.Employee", on_delete=models.CASCADE)
    roles = models.ManyToManyField(AccessRole, blank=True)
    permissions = models.JSONField(default=list)
    expires_at = models.DateTimeField(null=True, blank=True)
