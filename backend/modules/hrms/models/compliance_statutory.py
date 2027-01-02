from django.db import models

from kernel.common.models import TenantOwnedModel


class StatutorySubmission(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    form = models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)
    joining = models.ForeignKey("hrms.JoiningForm", models.PROTECT, related_name="+", null=True)
    number = models.PositiveIntegerField()
    reference = models.CharField(max_length=180, blank=True)
    receipt = models.TextField(blank=True)
    content = models.BinaryField(default=bytes)
    status = models.CharField(max_length=180, blank=True)
    author = models.UUIDField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "company", "form", "reference", "number"], name="hr_pol_statutorysubmission"
            )
        ]
