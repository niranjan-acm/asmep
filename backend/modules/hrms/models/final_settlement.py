from django.db import models

from kernel.common.models import TenantOwnedModel


class FinalSettlement(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    case = models.ForeignKey("hrms.EmployeeSeparation", models.PROTECT, related_name="+")
    version = models.PositiveIntegerField(default=0)
    author = models.UUIDField()
    status = models.CharField(max_length=180, blank=True)
    gross = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    recovery = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    net = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    snapshot = models.JSONField(default=dict)
    reviewer = models.UUIDField(null=True)
    verifier = models.UUIDField(null=True)
    approver = models.UUIDField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "company", "case", "version"], name="hr_x_21"),
            models.UniqueConstraint(
                fields=["tenant", "case"], condition=~models.Q(status="superseded"), name="hr_x_current"
            ),
        ]


class SettlementComponent(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    settlement = models.ForeignKey("hrms.FinalSettlement", models.PROTECT, related_name="+")
    title = models.CharField(max_length=180, blank=True)
    direction = models.CharField(max_length=180, blank=True)
    value = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    source = models.CharField(max_length=180, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "settlement", "source"], name="hr_x_22")]


class SettlementSource(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    case = models.ForeignKey("hrms.EmployeeSeparation", models.PROTECT, related_name="+")
    reference = models.CharField(max_length=180, blank=True)
    title = models.CharField(max_length=180, blank=True)
    direction = models.CharField(max_length=180, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    author = models.UUIDField()
    status = models.CharField(max_length=180, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "case", "reference"], name="hr_x_23")]


class SettlementPayment(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    settlement = models.ForeignKey("hrms.FinalSettlement", models.PROTECT, related_name="+")
    reference = models.CharField(max_length=180, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    paid = models.DateField()
    mode = models.CharField(max_length=180, blank=True)
    details = models.TextField(blank=True)
    author = models.UUIDField()
    status = models.CharField(max_length=180, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "company", "reference"], name="hr_x_24")]
