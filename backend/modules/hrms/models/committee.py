from django.db import models

from kernel.common.models import TenantOwnedModel


class CommitteeMember(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    committee = models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    start = models.DateField()
    end = models.DateField()
    chair = models.BooleanField(default=False)
    status = models.CharField(max_length=180, blank=True)
    proposed_by = models.UUIDField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "committee", "employee", "start"], name="hr_pol_committeemember")
        ]
