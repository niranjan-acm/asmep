from django.db import models

from kernel.common.models import TenantOwnedModel


class EngagementRecognition(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    kind = models.ForeignKey("hrms.EngagementRewardType", models.PROTECT, related_name="+")
    author = models.UUIDField()
    details = models.TextField(blank=True)
    status = models.CharField(max_length=180, blank=True)


class EngagementAppreciation(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    author = models.UUIDField()
    details = models.TextField(blank=True)
    status = models.CharField(max_length=180, blank=True)
