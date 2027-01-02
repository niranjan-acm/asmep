from django.db import models

from kernel.common.models import TenantOwnedModel


class SeparationType(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    settings = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=0)
    author = models.UUIDField()
    approved = models.UUIDField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code", "version"], name="hr_x_1")]


class SeparationReason(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    settings = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=0)
    author = models.UUIDField()
    approved = models.UUIDField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code", "version"], name="hr_x_2")]


class NoticePeriodPolicy(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    settings = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=0)
    author = models.UUIDField()
    approved = models.UUIDField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code", "version"], name="hr_x_3")]


class ExitChecklistMaster(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    settings = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=0)
    author = models.UUIDField()
    approved = models.UUIDField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code", "version"], name="hr_x_4")]


class ClearanceDepartment(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    settings = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=0)
    author = models.UUIDField()
    approved = models.UUIDField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code", "version"], name="hr_x_5")]


class ExitInterviewQuestion(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    settings = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=0)
    author = models.UUIDField()
    approved = models.UUIDField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code", "version"], name="hr_x_6")]


class SettlementPolicy(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    settings = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=0)
    author = models.UUIDField()
    approved = models.UUIDField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code", "version"], name="hr_x_7")]


class GratuityConfiguration(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    settings = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=0)
    author = models.UUIDField()
    approved = models.UUIDField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code", "version"], name="hr_x_8")]


class ExitDocumentTemplate(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    code = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    settings = models.JSONField(default=dict)
    version = models.PositiveIntegerField(default=0)
    author = models.UUIDField()
    approved = models.UUIDField(null=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "code", "version"], name="hr_x_9")]
