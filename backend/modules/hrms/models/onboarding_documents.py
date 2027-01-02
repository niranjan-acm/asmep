from django.db import models

from kernel.common.models import TenantOwnedModel


class JoiningEvidence(TenantOwnedModel):
    case = models.ForeignKey("hrms.OnboardingCase", models.PROTECT)
    slot = models.CharField(max_length=100)
    code = models.CharField(max_length=30)
    version = models.PositiveIntegerField()
    extension = models.CharField(max_length=6)
    content = models.BinaryField()
    digest = models.CharField(max_length=64)
    status = models.CharField(max_length=20, default="pending")
    original_seen = models.BooleanField(default=False)
    reviewer = models.UUIDField(null=True, blank=True)
    reason = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["case", "slot", "version"], name="hr_onboarding_documents_key")]
