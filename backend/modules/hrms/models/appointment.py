from django.db import models

from kernel.common.models import TenantOwnedModel


class AppointmentLetter(TenantOwnedModel):
    case = models.ForeignKey("hrms.OnboardingCase", models.PROTECT)
    reference = models.CharField(max_length=128, unique=True)
    revision = models.PositiveIntegerField()
    status = models.CharField(max_length=16, default="draft")
    word = models.BinaryField()
    pdf = models.BinaryField()
    signed = models.BinaryField(null=True, blank=True)
    previewed_by = models.UUIDField(null=True, blank=True)
    issued_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["case", "revision"], name="hr_appointment_key")]
