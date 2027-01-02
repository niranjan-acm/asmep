from django.db import models

from kernel.common.models import TenantOwnedModel


class ComplianceEntry(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    title = models.CharField(max_length=180, blank=True)
    category = models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")
    kind = models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")
    frequency = models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")
    officer = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    due = models.DateField()
    status = models.CharField(max_length=180, blank=True)
    previous = models.ForeignKey("hrms.ComplianceEntry", models.PROTECT, related_name="+", null=True)
    receipt = models.TextField(blank=True)
    content = models.BinaryField(default=bytes)
    submitted_by = models.UUIDField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "previous"], name="hr_pol_complianceentry")]


class ComplianceReminder(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    entry = models.ForeignKey("hrms.ComplianceEntry", models.PROTECT, related_name="+")
    due = models.DateField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "entry", "due"], name="hr_pol_compliancereminder")]
