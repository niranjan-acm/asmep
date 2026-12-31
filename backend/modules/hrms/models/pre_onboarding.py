from django.db import models

from kernel.common.models import TenantOwnedModel


class EmployeeCodeSequence(TenantOwnedModel):
    prefix = models.CharField(max_length=12, default="AS")
    next_number = models.PositiveBigIntegerField(default=1)
    width = models.PositiveSmallIntegerField(default=4)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant"], name="hr_employee_sequence_tenant")]


class EmployeeCodeReservation(TenantOwnedModel):
    code = models.CharField(max_length=32)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "code"], name="hr_employee_code_reserved")]


class OnboardingCase(TenantOwnedModel):
    application = models.OneToOneField("hrms.Applicant", models.PROTECT, related_name="onboarding_case")
    employee = models.OneToOneField("hrms.Employee", models.PROTECT, related_name="onboarding_case")
    offer = models.OneToOneField("hrms.OfferLetter", models.PROTECT)
    proposal = models.ForeignKey("hrms.CTCProposal", models.PROTECT)
    reservation = models.OneToOneField(EmployeeCodeReservation, models.PROTECT)
    expected_joining = models.DateField()
    status = models.CharField(max_length=24, default="initiated")
    candidate_revision = models.PositiveIntegerField(null=True)
    candidate = models.ForeignKey("hrms.Candidate", models.PROTECT, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "candidate"],
                condition=~models.Q(status__in=["cancelled", "no_show"]),
                name="hr_active_candidate_case",
            )
        ]


class OnboardingHistory(TenantOwnedModel):
    case = models.ForeignKey(OnboardingCase, models.PROTECT, related_name="events")
    actor_id = models.UUIDField()
    event = models.CharField(max_length=24)
    reason = models.CharField(max_length=500, blank=True)
