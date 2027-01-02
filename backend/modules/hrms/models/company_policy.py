from django.db import models

from kernel.common.models import TenantOwnedModel


class CompanyPolicy(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    title = models.CharField(max_length=180, blank=True)
    category = models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")
    kind = models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "title"], name="hr_pol_companypolicy")]


class PolicyVersion(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    policy = models.ForeignKey("hrms.CompanyPolicy", models.PROTECT, related_name="+")
    number = models.PositiveIntegerField()
    author = models.UUIDField()
    status = models.CharField(max_length=180, blank=True)
    effective = models.DateField()
    content = models.BinaryField(default=bytes)
    digest = models.CharField(max_length=180, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "policy", "number"], name="hr_pol_policyversion")]
