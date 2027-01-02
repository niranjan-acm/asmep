from django.db import models

from kernel.common.models import TenantOwnedModel


class LeaveTransaction(TenantOwnedModel):
    balance = models.ForeignKey("hrms.LeaveBalance", models.PROTECT, related_name="+")
    source_key = models.CharField(max_length=180)
    kind = models.CharField(max_length=64)
    posted = models.DecimalField(max_digits=7, decimal_places=1, default=0)
    reserved = models.DecimalField(max_digits=7, decimal_places=1, default=0)
    available = models.DecimalField(max_digits=7, decimal_places=1, default=0)
    actor = models.UUIDField(null=True)
    remarks = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["balance", "source_key"], name="lv_leavetransaction")]


class LeaveAdjustment(TenantOwnedModel):
    balance = models.ForeignKey("hrms.LeaveBalance", models.PROTECT, related_name="+")
    days = models.DecimalField(max_digits=7, decimal_places=1, default=0)
    reason = models.TextField(blank=True)
    actor = models.UUIDField(null=True)
    reference = models.CharField(max_length=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["balance", "reference"], name="lv_leaveadjustment")]


class LeavePeriodProcessing(TenantOwnedModel):
    period = models.ForeignKey("hrms.LeavePeriod", models.PROTECT, related_name="+")
    kind = models.CharField(max_length=64)
    reference = models.CharField(max_length=64)
    actor = models.UUIDField(null=True)
    summary = models.JSONField(default=dict)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["period", "kind", "reference"], name="lv_leaveperiodprocessing")]
