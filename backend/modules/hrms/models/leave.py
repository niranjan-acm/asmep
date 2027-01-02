from decimal import Decimal

from django.conf import settings
from django.db import models

from kernel.common.models import TenantOwnedModel


class LeaveType(TenantOwnedModel):
    name = models.CharField(max_length=80)
    code = models.CharField(max_length=10)
    annual_quota = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal("0"))
    is_paid = models.BooleanField(default=True)  # unpaid types (LWP) have no balance limit
    allow_half_day = models.BooleanField(default=True)
    carry_forward = models.BooleanField(default=False)
    max_carry_forward = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal("0"))
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["tenant", "code"], name="uniq_leave_code_per_tenant")]

    def __str__(self) -> str:
        return self.name


class LeaveBalance(TenantOwnedModel):
    employee = models.ForeignKey("hrms.Employee", on_delete=models.PROTECT, related_name="leave_balances")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name="balances")
    year = models.PositiveSmallIntegerField()
    allocated = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal("0"))
    carried_forward = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal("0"))
    used = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal("0"))
    pending = models.DecimalField(max_digits=5, decimal_places=1, default=Decimal("0"))

    class Meta:
        ordering = ["year", "leave_type__name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "employee", "leave_type", "year"], name="uniq_leave_balance")
        ]

    @property
    def available(self) -> Decimal:
        return self.allocated + self.carried_forward - self.used - self.pending


class LeaveRequest(TenantOwnedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    employee = models.ForeignKey("hrms.Employee", on_delete=models.PROTECT, related_name="leave_requests")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name="requests")
    start_date = models.DateField()
    end_date = models.DateField()
    is_half_day = models.BooleanField(default=False)
    days = models.DecimalField(max_digits=5, decimal_places=1)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.TextField(blank=True)
    part = models.CharField(max_length=8, default="full")
    stages = models.JSONField(default=list)
    level = models.PositiveSmallIntegerField(default=0)
    returned = models.BooleanField(default=False)
    contact = models.CharField(max_length=120, blank=True)
    handover = models.TextField(blank=True)
    paid = models.BooleanField(null=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["employee", "start_date"])]


class Holiday(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", on_delete=models.CASCADE, related_name="holidays")
    date = models.DateField()
    name = models.CharField(max_length=120)
    is_optional = models.BooleanField(default=False)

    class Meta:
        ordering = ["date"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "date"], name="uniq_holiday_per_company_date")
        ]
