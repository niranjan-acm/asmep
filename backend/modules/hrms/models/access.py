from django.db import models

from kernel.accounts.models import AccessRole
from kernel.common.models import TenantOwnedModel


class EmployeeAccess(TenantOwnedModel):
    employee = models.OneToOneField("hrms.Employee", on_delete=models.CASCADE)
    roles = models.ManyToManyField(AccessRole, blank=True)
    permissions = models.JSONField(default=list)
    expires_at = models.DateTimeField(null=True, blank=True)


class ScopedRole(TenantOwnedModel):
    class Scope(models.TextChoices):
        SELF = "self", "Self"
        TEAM = "team", "Reporting team"
        COMPANY = "company", "Company"
        DEPARTMENT = "department", "Department"

    employee = models.ForeignKey("hrms.Employee", on_delete=models.PROTECT)
    role = models.ForeignKey(AccessRole, on_delete=models.PROTECT)
    scope = models.CharField(max_length=16, choices=Scope)
    company = models.ForeignKey("hrms.Company", on_delete=models.PROTECT, null=True)
    department = models.ForeignKey("hrms.Department", on_delete=models.PROTECT, null=True)
    valid_from = models.DateTimeField()
    expires_at = models.DateTimeField(null=True)
    assigned_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    revoked_at = models.DateTimeField(null=True)
    # Existing grants may lack a login snapshot. AccessRole remains the authority.
    user = models.ForeignKey("accounts.User", on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    group = models.ForeignKey("auth.Group", on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    branch_id = models.UUIDField(null=True, blank=True)
    project_id = models.UUIDField(null=True, blank=True)
    is_active = models.BooleanField(default=True, db_default=True)

    class Meta:
        indexes = [models.Index(fields=["tenant", "employee", "revoked_at", "valid_from"])]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(expires_at=None) | models.Q(expires_at__gt=models.F("valid_from")),
                name="hrms_grant_interval",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(scope__in=["self", "team"], company=None, department=None)
                    | models.Q(scope="company", company__isnull=False, department=None)
                    | models.Q(scope="department", company__isnull=False, department__isnull=False)
                ),
                name="hrms_grant_scope",
            ),
        ]
