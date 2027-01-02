from django.db import models

from kernel.common.models import TenantOwnedModel


class EmployeeSeparation(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    kind = models.CharField(max_length=180, blank=True)
    reason = models.ForeignKey("hrms.SeparationReason", models.PROTECT, related_name="+")
    policy = models.ForeignKey("hrms.NoticePeriodPolicy", models.PROTECT, related_name="+")
    notice_start = models.DateField()
    days = models.PositiveIntegerField(default=0)
    expected = models.DateField()
    requested = models.DateField()
    last = models.DateField(null=True)
    waived = models.PositiveIntegerField(default=0)
    previous = models.CharField(max_length=180, blank=True)
    status = models.CharField(max_length=180, blank=True)
    prior = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    author = models.UUIDField()
    rules = models.JSONField(default=dict)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "code"], name="hr_x_10"),
            models.UniqueConstraint(
                fields=["tenant", "employee"],
                condition=~models.Q(status__in=["withdrawn", "rejected", "closed"]),
                name="hr_x_one_open",
            ),
        ]


class ExitApprovalHistory(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    target = models.UUIDField()
    action = models.CharField(max_length=180, blank=True)
    actor = models.UUIDField()
    before = models.CharField(max_length=180, blank=True)
    after = models.CharField(max_length=180, blank=True)
    note = models.TextField(blank=True)
