from django.db import models

from kernel.common.models import TenantOwnedModel


class ComplianceMaster(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    kind = models.CharField(max_length=180, blank=True)
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    template = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "kind", "code"], name="hr_pol_compliancemaster")
        ]


class ComplianceEvent(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    resource = models.CharField(max_length=180, blank=True)
    target = models.UUIDField()
    actor = models.UUIDField()
    action = models.CharField(max_length=180, blank=True)
    note = models.TextField(blank=True)
