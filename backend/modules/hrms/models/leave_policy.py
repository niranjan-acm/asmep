from django.db import models

from kernel.common.models import TenantOwnedModel


class LeavePeriod(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    start = models.DateField()
    end = models.DateField()
    closed = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "start"], name="lv_leaveperiod")]


class LeavePolicy(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    leave_type = models.ForeignKey("hrms.LeaveType", models.PROTECT, related_name="+")
    effective = models.DateField()
    version = models.PositiveIntegerField()
    name = models.CharField(max_length=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "leave_type", "version"], name="lv_leavepolicy")]


class LeavePolicyRule(TenantOwnedModel):
    policy = models.ForeignKey("hrms.LeavePolicy", models.PROTECT, related_name="+")
    quota = models.DecimalField(max_digits=7, decimal_places=1, default=0)
    frequency = models.CharField(max_length=64)
    stages = models.JSONField(default=list)
    rules = models.JSONField(default=dict)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["policy"], name="lv_leavepolicyrule")]


class LeavePolicyAssignment(TenantOwnedModel):
    policy = models.ForeignKey("hrms.LeavePolicy", models.PROTECT, related_name="+")
    branch = models.ForeignKey("hrms.Branch", models.PROTECT, null=True, related_name="+")
    department = models.ForeignKey("hrms.Department", models.PROTECT, null=True, related_name="+")
    grade = models.ForeignKey("hrms.Grade", models.PROTECT, null=True, related_name="+")
    employment = models.CharField(max_length=32, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["policy"], name="lv_leavepolicyassignment")]
