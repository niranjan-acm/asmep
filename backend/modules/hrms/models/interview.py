from django.db import models

from kernel.common.models import TenantOwnedModel


class ApplicationHistory(TenantOwnedModel):
    application = models.ForeignKey("hrms.Applicant", models.PROTECT, related_name="history")
    actor_id = models.UUIDField()
    event = models.CharField(max_length=40)
    stage = models.CharField(max_length=12)
    reason = models.TextField(blank=True)


class InterviewRound(TenantOwnedModel):
    application = models.ForeignKey("hrms.Applicant", models.PROTECT, related_name="rounds")
    number = models.PositiveIntegerField()
    kind = models.ForeignKey("hrms.InterviewType", models.PROTECT, related_name="+")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "application", "number"], name="uniq_interviewround"),
        ]


class InterviewSchedule(TenantOwnedModel):
    round = models.ForeignKey("hrms.InterviewRound", models.PROTECT, related_name="schedules")
    revision = models.PositiveIntegerField()
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    mode = models.CharField(max_length=12)
    venue = models.CharField(max_length=500)
    coordinator = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    instructions = models.TextField(blank=True)
    status = models.CharField(max_length=15, default="scheduled")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "round", "revision"], name="uniq_interviewschedule"),
        ]


class InterviewPanel(TenantOwnedModel):
    schedule = models.ForeignKey("hrms.InterviewSchedule", models.PROTECT, related_name="panel")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "schedule", "employee"], name="uniq_interviewpanel"),
        ]


class InterviewFeedback(TenantOwnedModel):
    member = models.OneToOneField("hrms.InterviewPanel", models.PROTECT, related_name="feedback")
    technical = models.PositiveSmallIntegerField()
    communication = models.PositiveSmallIntegerField()
    experience = models.PositiveSmallIntegerField()
    problem_solving = models.PositiveSmallIntegerField()
    overall = models.PositiveSmallIntegerField()
    recommendation = models.CharField(max_length=12)
    remarks = models.TextField()


class InterviewInvitation(TenantOwnedModel):
    schedule = models.ForeignKey("hrms.InterviewSchedule", models.PROTECT, related_name="invitations")
    attempt = models.PositiveIntegerField()
    status = models.CharField(max_length=15, default="pending")
    message = models.TextField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "schedule", "attempt"], name="uniq_interviewinvitation"),
        ]
