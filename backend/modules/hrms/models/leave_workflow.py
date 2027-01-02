from django.db import models

from kernel.common.models import TenantOwnedModel


class LeaveApplicationDay(TenantOwnedModel):
    request = models.ForeignKey("hrms.LeaveRequest", models.PROTECT, related_name="+")
    date = models.DateField()
    part = models.CharField(max_length=64)
    days = models.DecimalField(max_digits=7, decimal_places=1, default=0)
    balance = models.ForeignKey("hrms.LeaveBalance", models.PROTECT, null=True, related_name="+")
    policy = models.ForeignKey("hrms.LeavePolicy", models.PROTECT, null=True, related_name="+")
    period = models.ForeignKey("hrms.LeavePeriod", models.PROTECT, null=True, related_name="+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["request", "date"], name="lv_leaveapplicationday")]


class LeaveApprovalHistory(TenantOwnedModel):
    request = models.ForeignKey("hrms.LeaveRequest", models.PROTECT, related_name="+")
    stage = models.CharField(max_length=64)
    action = models.CharField(max_length=64)
    actor = models.UUIDField(null=True)
    note = models.TextField(blank=True)


class LeaveAttachment(TenantOwnedModel):
    request = models.ForeignKey("hrms.LeaveRequest", models.PROTECT, related_name="+")
    content = models.BinaryField()
    mime = models.CharField(max_length=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["request"], name="lv_leaveattachment")]


class AttendanceLeaveImpact(TenantOwnedModel):
    day = models.ForeignKey("hrms.LeaveApplicationDay", models.PROTECT, related_name="+")
    action = models.CharField(max_length=64)
    actor = models.UUIDField(null=True)
    snapshot = models.JSONField(default=dict)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["day", "action"], name="lv_attendanceleaveimpact")]
