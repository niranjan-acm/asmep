from django.db import models

from kernel.common.models import TenantOwnedModel


class PayrollRule(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    category = models.CharField(max_length=120)
    code = models.CharField(max_length=120)
    name = models.CharField(max_length=120)
    effective = models.DateField()
    active = models.BooleanField(default=True)
    settings = models.JSONField(default=dict)
    author = models.UUIDField()
    approver = models.UUIDField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["company", "category", "code", "effective"], name="pr_key_1"),
        ]


class SalaryRevision(TenantOwnedModel):
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    effective = models.DateField()
    basic = models.DecimalField(max_digits=16, decimal_places=2)
    components = models.JSONField(default=list)
    proposal = models.ForeignKey("hrms.CTCProposal", models.PROTECT, related_name="+", null=True)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=120)
    author = models.UUIDField()
    approver = models.UUIDField(null=True)
    structure = models.ForeignKey("hrms.SalaryStructure", models.PROTECT, related_name="+", null=True)


class PayrollPeriod(TenantOwnedModel):
    company = models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")
    month = models.DateField()
    status = models.CharField(max_length=120)
    maker = models.UUIDField(null=True)
    reviewer = models.UUIDField(null=True)
    approver = models.UUIDField(null=True)
    version = models.PositiveIntegerField(default=0)
    blockers = models.JSONField(default=list)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["company", "month"], name="pr_key_2"),
        ]


class PayrollInput(TenantOwnedModel):
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    period = models.ForeignKey("hrms.PayrollPeriod", models.PROTECT, related_name="+")
    kind = models.CharField(max_length=120)
    name = models.CharField(max_length=120)
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    reference = models.CharField(max_length=120)
    status = models.CharField(max_length=120)
    author = models.UUIDField()
    reviewer = models.UUIDField(null=True)
    cash = models.ForeignKey("hrms.LeaveEncashment", models.PROTECT, related_name="+", null=True)
    comp = models.ForeignKey("hrms.CompOffRequest", models.PROTECT, related_name="+", null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["employee", "reference"], name="pr_key_3"),
        ]


class EmployeeLoan(TenantOwnedModel):
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    reference = models.CharField(max_length=120)
    principal = models.DecimalField(max_digits=16, decimal_places=2)
    installment = models.DecimalField(max_digits=16, decimal_places=2)
    first = models.DateField()
    author = models.UUIDField()
    reviewer = models.UUIDField(null=True)
    status = models.CharField(max_length=120)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["employee", "reference"], name="pr_key_4"),
        ]


class PayrollRun(TenantOwnedModel):
    period = models.ForeignKey("hrms.PayrollPeriod", models.PROTECT, related_name="+")
    version = models.PositiveIntegerField(default=0)
    actor = models.UUIDField()
    status = models.CharField(max_length=120)
    totals = models.JSONField(default=dict)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["period", "version"], name="pr_key_5"),
        ]


class PayrollRunEmployee(TenantOwnedModel):
    run = models.ForeignKey("hrms.PayrollRun", models.PROTECT, related_name="+")
    employee = models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")
    slip = models.ForeignKey("hrms.Payslip", models.PROTECT, related_name="+", null=True)
    snapshot = models.JSONField(default=dict)
    issues = models.JSONField(default=list)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["run", "employee"], name="pr_key_6"),
        ]


class LoanInstallment(TenantOwnedModel):
    loan = models.ForeignKey("hrms.EmployeeLoan", models.PROTECT, related_name="+")
    period = models.ForeignKey("hrms.PayrollPeriod", models.PROTECT, related_name="+")
    amount = models.DecimalField(max_digits=16, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["loan", "period"], name="pr_key_7"),
        ]


class PayrollApprovalHistory(TenantOwnedModel):
    period = models.ForeignKey("hrms.PayrollPeriod", models.PROTECT, related_name="+")
    actor = models.UUIDField()
    action = models.CharField(max_length=120)
    reason = models.TextField(blank=True)
    version = models.PositiveIntegerField(default=0)


class PaymentBatch(TenantOwnedModel):
    period = models.ForeignKey("hrms.PayrollPeriod", models.PROTECT, related_name="+")
    reference = models.CharField(max_length=120)
    author = models.UUIDField()
    total = models.DecimalField(max_digits=16, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["period"], name="pr_key_8"),
            models.UniqueConstraint(fields=["tenant", "reference"], name="pr_key_9"),
        ]


class PayrollPayment(TenantOwnedModel):
    batch = models.ForeignKey("hrms.PaymentBatch", models.PROTECT, related_name="+")
    slip = models.ForeignKey("hrms.Payslip", models.PROTECT, related_name="+")
    bank = models.ForeignKey("hrms.BankDetail", models.PROTECT, related_name="+")
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    reference = models.CharField(max_length=120)
    status = models.CharField(max_length=120)
    reviewer = models.UUIDField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["slip"], name="pr_key_10"),
            models.UniqueConstraint(
                fields=["tenant", "reference"], condition=models.Q(status="matched"), name="pr_matched_ref"
            ),
        ]
