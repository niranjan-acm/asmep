from django.db import models

from kernel.common.models import TenantOwnedModel


class ExitHandover(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    case = models.ForeignKey("hrms.EmployeeSeparation", models.PROTECT, related_name="+")
    kind = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    recipient = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    project = models.UUIDField(null=True)
    details = models.TextField(blank=True)
    due = models.DateField()
    status = models.CharField(max_length=180, blank=True)
