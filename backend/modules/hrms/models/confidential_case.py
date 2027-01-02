from django.db import models

from kernel.common.models import TenantOwnedModel


class ConfidentialCase(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    committee = models.ForeignKey("hrms.ComplianceMaster", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    respondent = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    status = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)


class CaseAssignment(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    case = models.ForeignKey("hrms.ConfidentialCase", models.PROTECT, related_name="+")
    member = models.ForeignKey("hrms.CommitteeMember", models.PROTECT, related_name="+")
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "case", "member"], name="hr_pol_caseassignment")]


class ConfidentialEvidence(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    case = models.ForeignKey("hrms.ConfidentialCase", models.PROTECT, related_name="+")
    owner = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    content = models.BinaryField(default=bytes)
