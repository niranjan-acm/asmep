from django.db import models

from kernel.common.models import TenantOwnedModel


class EngagementBudget(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    start = models.DateField()
    version = models.PositiveIntegerField(default=0)
    root = models.UUIDField()
    author = models.UUIDField()
    policy = models.ForeignKey("hrms.EngagementPolicy", models.PROTECT, related_name="+")
    headcount = models.PositiveIntegerField(default=0)
    payroll = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    rate = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    reserve = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    base = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    status = models.CharField(max_length=180, blank=True)
    approver = models.UUIDField(null=True)
    approved_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "root", "version"], name="hr_eng_budget")]


class EngagementBudgetLine(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    budget = models.ForeignKey("hrms.EngagementBudget", models.PROTECT, related_name="+")
    category = models.ForeignKey("hrms.EngagementCategory", models.PROTECT, related_name="+")
    key = models.UUIDField()
    title = models.CharField(max_length=180, blank=True)
    basis = models.CharField(max_length=180, blank=True)
    quantity = models.PositiveIntegerField(default=0)
    price = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    frequency = models.PositiveIntegerField(default=0)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    note = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "budget", "key"], name="hr_eng_budgetline")]


class EngagementBudgetPhasing(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    line = models.ForeignKey("hrms.EngagementBudgetLine", models.PROTECT, related_name="+")
    month = models.DateField()
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "line", "month"], name="hr_eng_budgetphasing")
        ]


class EngagementApprovalHistory(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    target = models.UUIDField()
    actor = models.UUIDField()
    action = models.CharField(max_length=180, blank=True)
    note = models.TextField(blank=True)
