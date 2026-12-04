from datetime import time

from django.db import models

from kernel.common.models import TenantOwnedModel


def default_weekly_off() -> list[int]:
    return [6]  # Sunday. Monday=0 ... Sunday=6


class Company(TenantOwnedModel):
    """A legal entity. One tenant (customer) can own several companies."""

    name = models.CharField(max_length=200)
    legal_name = models.CharField(max_length=200, blank=True)
    registration_number = models.CharField(max_length=64, blank=True)
    tax_id = models.CharField(max_length=64, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    address = models.TextField(blank=True)
    country = models.CharField(max_length=2, default="IN")
    currency = models.CharField(max_length=3, default="INR")
    timezone = models.CharField(max_length=64, default="Asia/Kolkata")
    weekly_off_days = models.JSONField(default=default_weekly_off)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "companies"
        constraints = [models.UniqueConstraint(fields=["tenant", "name"], name="uniq_company_name_per_tenant")]

    def __str__(self) -> str:
        return self.name


class Department(TenantOwnedModel):
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="departments")
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="children")
    head = models.ForeignKey("hrms.Employee", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "code"], name="uniq_department_code_per_company")
        ]

    def __str__(self) -> str:
        return self.name


class Designation(TenantOwnedModel):
    name = models.CharField(max_length=120)
    level = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["level", "name"]
        constraints = [models.UniqueConstraint(fields=["tenant", "name"], name="uniq_designation_per_tenant")]

    def __str__(self) -> str:
        return self.name


class Location(TenantOwnedModel):
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="locations")
    name = models.CharField(max_length=120)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=80, blank=True)
    state = models.CharField(max_length=80, blank=True)
    country = models.CharField(max_length=2, default="IN")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "name"], name="uniq_location_per_company")]

    def __str__(self) -> str:
        return self.name


class Shift(TenantOwnedModel):
    name = models.CharField(max_length=80)
    start_time = models.TimeField(default=time(9, 0))
    end_time = models.TimeField(default=time(18, 0))
    grace_minutes = models.PositiveSmallIntegerField(default=10)
    full_day_minutes = models.PositiveSmallIntegerField(default=480)
    half_day_minutes = models.PositiveSmallIntegerField(default=240)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["tenant", "name"], name="uniq_shift_name_per_tenant")]

    def __str__(self) -> str:
        return self.name
