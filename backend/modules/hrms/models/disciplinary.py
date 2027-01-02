from django.db import models

from kernel.common.models import TenantOwnedModel


class DisciplinaryIncident(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    category = models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    incident = models.DateField()
    author = models.UUIDField()
    details = models.TextField(blank=True)
    status = models.CharField(max_length=180, blank=True)


class EmployeeNotice(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    incident = models.ForeignKey("hrms.DisciplinaryIncident", models.PROTECT, related_name="+")
    template = models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")
    kind = models.CharField(max_length=180, blank=True)
    status = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    author = models.UUIDField()
    due = models.DateField()
    content = models.BinaryField(default=bytes)
