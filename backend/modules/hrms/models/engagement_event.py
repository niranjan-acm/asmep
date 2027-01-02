from django.db import models

from kernel.common.models import TenantOwnedModel


class EngagementEvent(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    line = models.ForeignKey("hrms.EngagementBudgetLine", models.PROTECT, related_name="+")
    kind = models.ForeignKey("hrms.EngagementEventType", models.PROTECT, related_name="+")
    festival = models.BooleanField(default=False)
    start = models.DateTimeField()
    end = models.DateTimeField()
    deadline = models.DateTimeField()
    venue = models.CharField(max_length=180, blank=True)
    organizer = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    capacity = models.PositiveIntegerField(default=0)
    estimate = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    scope = models.CharField(max_length=180, blank=True)
    value = models.CharField(max_length=180, blank=True)
    status = models.CharField(max_length=180, blank=True)
    author = models.UUIDField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code"], name="hr_eng_event")]


class EngagementEventParticipant(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    event = models.ForeignKey("hrms.EngagementEvent", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    status = models.CharField(max_length=180, blank=True)
    attendance = models.CharField(max_length=180, blank=True)
    score = models.PositiveIntegerField(default=0)
    feedback = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "event", "employee"], name="hr_eng_eventparticipant")
        ]
