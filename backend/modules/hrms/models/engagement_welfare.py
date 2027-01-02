from django.db import models

from kernel.common.models import TenantOwnedModel


class EngagementWelfare(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    title = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    scope = models.CharField(max_length=180, blank=True)
    value = models.CharField(max_length=180, blank=True)
    start = models.DateField()
    end = models.DateField()
    parent = models.ForeignKey("hrms.EngagementWelfare", models.PROTECT, related_name="+", null=True)
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)
    status = models.CharField(max_length=180, blank=True)
    response = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "parent", "employee"], name="hr_eng_welfare")
        ]
