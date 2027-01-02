from django.db import models

from kernel.common.models import TenantOwnedModel


class EmployeeGrievance(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    category = models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    officer = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+", null=True)
    status = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    content = models.BinaryField(default=bytes)
