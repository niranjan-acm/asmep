from django.db import models

from kernel.common.models import TenantOwnedModel


class JoiningReview(TenantOwnedModel):
    case = models.ForeignKey("hrms.OnboardingCase", models.PROTECT)
    stage = models.CharField(max_length=24, default="editing")
    revision = models.PositiveIntegerField(default=0)
    settings_ciphertext = models.TextField(blank=True)
    acceptance_ciphertext = models.TextField(blank=True)
    joined_on = models.DateField(null=True, blank=True)
    reviewer = models.UUIDField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["case"], name="hr_onboarding_review_key")]
