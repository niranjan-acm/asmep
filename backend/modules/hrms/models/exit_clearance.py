from django.db import models

from kernel.common.models import TenantOwnedModel


class ExitChecklist(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    case = models.ForeignKey("hrms.EmployeeSeparation", models.PROTECT, related_name="+")
    title = models.CharField(max_length=180, blank=True)
    mandatory = models.BooleanField(default=False)
    owner = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)
    due = models.DateField()
    status = models.CharField(max_length=180, blank=True)
    note = models.TextField(blank=True)


class ExitClearance(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    case = models.ForeignKey("hrms.EmployeeSeparation", models.PROTECT, related_name="+")
    title = models.CharField(max_length=180, blank=True)
    category = models.CharField(max_length=180, blank=True)
    owner = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)
    mandatory = models.BooleanField(default=False)
    due = models.DateField()
    status = models.CharField(max_length=180, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    note = models.TextField(blank=True)
