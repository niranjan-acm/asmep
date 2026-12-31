from django.db import models

from kernel.common.models import TenantOwnedModel


class OnboardingInvitation(TenantOwnedModel):
    case = models.ForeignKey("hrms.OnboardingCase", models.PROTECT, related_name="invitations")
    digest = models.CharField(max_length=64, unique=True)
    recipient = models.EmailField()
    status = models.CharField(max_length=16, default="pending")
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True)
    revoked_at = models.DateTimeField(null=True)
    issued_by = models.ForeignKey("accounts.User", models.PROTECT, related_name="+")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["case"], condition=models.Q(revoked_at=None), name="hr_current_invitation")
        ]


class OnboardingCredential(TenantOwnedModel):
    invitation = models.OneToOneField(OnboardingInvitation, models.PROTECT)
    password_hash = models.CharField(max_length=256)


class OnboardingSession(TenantOwnedModel):
    credential = models.ForeignKey(OnboardingCredential, models.PROTECT)
    digest = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True)
