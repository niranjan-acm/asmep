from django.db import models

from kernel.common.models import TenantOwnedModel


class CompOffRequest(TenantOwnedModel):
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    balance = models.ForeignKey("hrms.LeaveBalance", models.PROTECT, related_name="+")
    days = models.DecimalField(max_digits=7, decimal_places=1, default=0)
    status = models.CharField(max_length=16, default="pending")
    reason = models.TextField(blank=True)
    reviewer = models.UUIDField(null=True)
    note = models.TextField(blank=True)
    worked = models.DateField()
    expiry = models.DateField(null=True)
    expired = models.DecimalField(max_digits=7, decimal_places=1, default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["employee", "worked"], name="lv_compoffrequest")]


class LeaveEncashment(TenantOwnedModel):
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    balance = models.ForeignKey("hrms.LeaveBalance", models.PROTECT, related_name="+")
    days = models.DecimalField(max_digits=7, decimal_places=1, default=0)
    status = models.CharField(max_length=16, default="pending")
    reason = models.TextField(blank=True)
    reviewer = models.UUIDField(null=True)
    note = models.TextField(blank=True)
    rate = models.DecimalField(max_digits=12, decimal_places=2)
    amount = models.DecimalField(max_digits=16, decimal_places=2)
