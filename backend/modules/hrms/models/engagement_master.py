from django.db import models

from kernel.common.models import TenantOwnedModel


class EngagementCategory(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code"], name="hr_eng_category")]


class EngagementEventType(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code"], name="hr_eng_eventtype")]


class EngagementExpenseCategory(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code"], name="hr_eng_expensecategory")]


class EngagementRewardType(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code"], name="hr_eng_rewardtype")]


class EngagementPolicy(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    ceiling = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    month = models.PositiveIntegerField(default=0)
    minimum = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code"], name="hr_eng_policy")]
