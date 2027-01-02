from django.db import models

from kernel.common.models import TenantOwnedModel


class ExitInterview(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    case = models.ForeignKey("hrms.EmployeeSeparation", models.PROTECT, related_name="+")
    status = models.CharField(max_length=180, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "case"], name="hr_x_16")]


class ExitInterviewResponse(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    interview = models.ForeignKey("hrms.ExitInterview", models.PROTECT, related_name="+")
    question = models.ForeignKey("hrms.ExitInterviewQuestion", models.PROTECT, related_name="+")
    answer = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "interview", "question"], name="hr_x_17")]
