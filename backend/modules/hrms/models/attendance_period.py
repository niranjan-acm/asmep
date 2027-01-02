from django.db import models

from kernel.common.models import TenantOwnedModel


class AttendancePeriod(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", on_delete=models.PROTECT)
    month = models.DateField()
    locked = models.BooleanField(default=False)
    reason = models.CharField(max_length=255)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "month"], name="hr_att_month")]
