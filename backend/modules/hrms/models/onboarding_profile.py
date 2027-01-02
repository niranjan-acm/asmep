from django.db import models

from kernel.common.models import TenantOwnedModel


class OnboardingSectionProgress(TenantOwnedModel):
    case = models.ForeignKey("hrms.OnboardingCase", models.PROTECT)
    section = models.CharField(max_length=32)
    status = models.CharField(max_length=24, default="in_progress")
    revision = models.PositiveIntegerField(default=1)
    draft_ciphertext = models.TextField(blank=True, editable=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["case", "section"], name="hr_case_section")]


class OnboardingSubmission(TenantOwnedModel):
    case = models.ForeignKey("hrms.OnboardingCase", models.PROTECT)
    revision = models.PositiveIntegerField()
    section_versions = models.JSONField(default=dict)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["case", "revision"], name="hr_case_submission")]


class OnboardingCorrection(TenantOwnedModel):
    submission = models.ForeignKey("hrms.OnboardingSubmission", models.PROTECT)
    section = models.CharField(max_length=32)
    reason_ciphertext = models.TextField(editable=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
