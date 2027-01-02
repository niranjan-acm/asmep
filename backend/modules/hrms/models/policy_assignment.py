from django.db import models

from kernel.common.models import TenantOwnedModel


class PolicyAudience(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    version = models.ForeignKey("hrms.PolicyVersion", models.PROTECT, related_name="+")
    scope = models.CharField(max_length=180, blank=True)
    value = models.CharField(max_length=180, blank=True)
    days = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "version", "scope", "value"], name="hr_pol_policyaudience")
        ]


class PolicyAssignment(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    version = models.ForeignKey("hrms.PolicyVersion", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    deadline = models.DateField()
    opened = models.DateTimeField(null=True)
    acknowledged = models.DateTimeField(null=True)
    digest = models.CharField(max_length=180, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "version", "employee"], name="hr_pol_policyassignment")
        ]
