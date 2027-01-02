from django.conf import settings
from django.db import models

from kernel.common.models import TenantOwnedModel


class BiometricDevice(TenantOwnedModel):
    name = models.CharField(max_length=120)
    serial_number = models.CharField(max_length=64, blank=True)
    location = models.ForeignKey(
        "hrms.Location", null=True, blank=True, on_delete=models.SET_NULL, related_name="devices"
    )
    key_hash = models.CharField(max_length=64, unique=True)  # sha256 of the device API key
    is_active = models.BooleanField(default=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["name"]


class AttendancePunch(TenantOwnedModel):
    """Raw, immutable punch log (from biometric devices or web check-in)."""

    class Source(models.TextChoices):
        BIOMETRIC = "biometric", "Biometric"
        WEB = "web", "Web"
        IMPORT = "import", "Excel"

    employee = models.ForeignKey("hrms.Employee", on_delete=models.PROTECT, related_name="punches")
    device = models.ForeignKey(
        BiometricDevice, null=True, blank=True, on_delete=models.SET_NULL, related_name="punches"
    )
    punched_at = models.DateTimeField()
    source = models.CharField(max_length=10, choices=Source.choices)

    class Meta:
        ordering = ["punched_at"]
        constraints = [models.UniqueConstraint(fields=["tenant", "employee", "punched_at"], name="uniq_punch")]


class Attendance(TenantOwnedModel):
    """One row per employee per day, derived from punches, leave or an approved regularization."""

    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        HALF_DAY = "half_day", "Half day"
        ABSENT = "absent", "Absent"
        INCOMPLETE = "incomplete", "Incomplete (missing punch)"
        ON_LEAVE = "on_leave", "On leave"

    class Source(models.TextChoices):
        PUNCH = "punch", "Punches"
        MANUAL = "manual", "Regularization"
        LEAVE = "leave", "Leave"

    employee = models.ForeignKey("hrms.Employee", on_delete=models.PROTECT, related_name="attendance")
    date = models.DateField()
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    work_minutes = models.PositiveIntegerField(default=0)
    break_minutes = models.PositiveIntegerField(default=0)
    early_minutes = models.PositiveIntegerField(default=0)
    overtime_minutes = models.PositiveIntegerField(default=0)
    approved_overtime = models.PositiveIntegerField(default=0)
    work_mode = models.CharField(max_length=8, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices)
    is_late = models.BooleanField(default=False)
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.PUNCH)
    is_regularized = models.BooleanField(default=False)
    leave_request = models.ForeignKey(
        "hrms.LeaveRequest",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="attendance_days",
    )
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-date"]
        constraints = [models.UniqueConstraint(fields=["tenant", "employee", "date"], name="uniq_attendance_day")]


class AttendanceRegularization(TenantOwnedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    employee = models.ForeignKey("hrms.Employee", on_delete=models.PROTECT, related_name="regularizations")
    date = models.DateField()
    requested_check_in = models.DateTimeField()
    requested_check_out = models.DateTimeField()
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
