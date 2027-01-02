from django.db import models

from kernel.common.models import TenantOwnedModel


class NoticeAdjustment(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    case = models.ForeignKey("hrms.EmployeeSeparation", models.PROTECT, related_name="+")
    requested = models.DateField()
    waiver = models.PositiveIntegerField(default=0)
    author = models.UUIDField()
    status = models.CharField(max_length=180, blank=True)
    note = models.TextField(blank=True)
