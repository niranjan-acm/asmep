from decimal import Decimal

from django.db import models

from kernel.common.models import TenantOwnedModel


class SalaryStructure(TenantOwnedModel):
    """Immutable history: a salary change = a new structure with a later effective_from."""

    employee = models.ForeignKey("hrms.Employee", on_delete=models.PROTECT, related_name="salary_structures")
    effective_from = models.DateField()
    basic = models.DecimalField(max_digits=12, decimal_places=2)  # monthly

    class Meta:
        ordering = ["-effective_from"]
        constraints = [
            models.UniqueConstraint(fields=["tenant", "employee", "effective_from"], name="uniq_structure_per_date")
        ]


class SalaryComponent(TenantOwnedModel):
    class Kind(models.TextChoices):
        EARNING = "earning", "Earning"
        DEDUCTION = "deduction", "Deduction"

    class CalcType(models.TextChoices):
        FIXED = "fixed", "Fixed monthly amount"
        PERCENT_OF_BASIC = "percent_of_basic", "Percent of basic"

    structure = models.ForeignKey(SalaryStructure, on_delete=models.CASCADE, related_name="components")
    name = models.CharField(max_length=80)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    calc_type = models.CharField(max_length=20, choices=CalcType.choices, default=CalcType.FIXED)
    value = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))

    class Meta:
        ordering = ["kind", "name"]


class Payslip(TenantOwnedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    employee = models.ForeignKey("hrms.Employee", on_delete=models.PROTECT, related_name="payslips")
    salary_structure = models.ForeignKey(SalaryStructure, null=True, on_delete=models.SET_NULL, related_name="+")
    period_year = models.PositiveSmallIntegerField()
    period_month = models.PositiveSmallIntegerField()
    total_days = models.PositiveSmallIntegerField()
    paid_days = models.DecimalField(max_digits=5, decimal_places=1)
    lop_days = models.DecimalField(max_digits=5, decimal_places=1)
    gross_earnings = models.DecimalField(max_digits=12, decimal_places=2)
    total_deductions = models.DecimalField(max_digits=12, decimal_places=2)
    net_pay = models.DecimalField(max_digits=12, decimal_places=2)
    breakdown = models.JSONField(default=dict)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-period_year", "-period_month"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant", "employee", "period_year", "period_month"],
                name="uniq_payslip_period",
            )
        ]
