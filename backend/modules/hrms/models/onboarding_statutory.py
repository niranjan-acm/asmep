from django.db import models

from kernel.common.models import TenantOwnedModel


class JoiningForm(TenantOwnedModel):
    case = models.ForeignKey("hrms.OnboardingCase", models.PROTECT)
    kind = models.CharField(max_length=8)
    version = models.PositiveIntegerField()
    completed = models.BooleanField(default=False)
    payload = models.TextField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["case", "kind", "version"], name="hr_onboarding_statutory_key")]
