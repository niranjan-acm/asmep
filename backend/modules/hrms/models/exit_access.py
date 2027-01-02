from django.db import models

from kernel.common.models import TenantOwnedModel


class ExitAccessClosure(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    case = models.ForeignKey("hrms.EmployeeSeparation", models.PROTECT, related_name="+")
    due = models.DateField()
    status = models.CharField(max_length=180, blank=True)
    actor = models.UUIDField()
    grant = models.UUIDField(null=True)
    completed = models.DateTimeField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "case"], name="hr_x_20")]
