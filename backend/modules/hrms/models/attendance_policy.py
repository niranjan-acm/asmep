from django.db import models

from kernel.common.models import TenantOwnedModel


class AttendancePolicy(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", on_delete=models.PROTECT)
    location = models.ForeignKey("hrms.Location", on_delete=models.PROTECT, null=True)
    effective = models.DateField()
    start = models.TimeField()
    end = models.TimeField()
    full = models.PositiveSmallIntegerField()
    half = models.PositiveSmallIntegerField()
    grace = models.PositiveSmallIntegerField()
    window = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["company", "location", "effective"], name="hr_att_site"),
            models.UniqueConstraint(
                fields=["company", "effective"], condition=models.Q(location=None), name="hr_att_company"
            ),
        ]
