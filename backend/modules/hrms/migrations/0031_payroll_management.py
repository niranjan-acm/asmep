"""Use the historical payslip's shared tenant fields without importing runtime models."""

from django.db import migrations, models


class CreatePayrollModel(migrations.CreateModel):
    def state_forwards(self, app_label, state):
        base = state.models[app_label, "payslip"]
        inherited = ("id", "tenant", "created_at", "updated_at")
        fields = [(name, base.fields[name].clone()) for name in inherited]
        operation = migrations.CreateModel(self.name, fields + self.fields, options=self.options)
        operation.state_forwards(app_label, state)


class Migration(migrations.Migration):
    dependencies = [("hrms", "0030_leave_management")]
    operations = [
        CreatePayrollModel(
            name="PayrollRule",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("category", models.CharField(max_length=120)),
                ("code", models.CharField(max_length=120)),
                ("name", models.CharField(max_length=120)),
                ("effective", models.DateField()),
                ("active", models.BooleanField(default=True)),
                ("settings", models.JSONField(default=dict)),
                ("author", models.UUIDField()),
                ("approver", models.UUIDField(null=True)),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=["company", "category", "code", "effective"], name="pr_key_1"),
            ]},
        ),
        CreatePayrollModel(
            name="SalaryRevision",
            fields=[
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("effective", models.DateField()),
                ("basic", models.DecimalField(max_digits=16, decimal_places=2)),
                ("components", models.JSONField(default=list)),
                ("proposal", models.ForeignKey("hrms.CTCProposal", models.PROTECT, related_name="+", null=True)),
                ("reason", models.TextField(blank=True)),
                ("status", models.CharField(max_length=120)),
                ("author", models.UUIDField()),
                ("approver", models.UUIDField(null=True)),
                ("structure", models.ForeignKey("hrms.SalaryStructure", models.PROTECT, related_name="+", null=True)),
            ],
        ),
        CreatePayrollModel(
            name="PayrollPeriod",
            fields=[
                ("company", models.ForeignKey("hrms.Company", models.PROTECT, related_name="+")),
                ("month", models.DateField()),
                ("status", models.CharField(max_length=120)),
                ("maker", models.UUIDField(null=True)),
                ("reviewer", models.UUIDField(null=True)),
                ("approver", models.UUIDField(null=True)),
                ("version", models.PositiveIntegerField(default=0)),
                ("blockers", models.JSONField(default=list)),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=["company", "month"], name="pr_key_2"),
            ]},
        ),
        CreatePayrollModel(
            name="PayrollInput",
            fields=[
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("period", models.ForeignKey("hrms.PayrollPeriod", models.PROTECT, related_name="+")),
                ("kind", models.CharField(max_length=120)),
                ("name", models.CharField(max_length=120)),
                ("amount", models.DecimalField(max_digits=16, decimal_places=2)),
                ("reference", models.CharField(max_length=120)),
                ("status", models.CharField(max_length=120)),
                ("author", models.UUIDField()),
                ("reviewer", models.UUIDField(null=True)),
                ("cash", models.ForeignKey("hrms.LeaveEncashment", models.PROTECT, related_name="+", null=True)),
                ("comp", models.ForeignKey("hrms.CompOffRequest", models.PROTECT, related_name="+", null=True)),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=["employee", "reference"], name="pr_key_3"),
            ]},
        ),
        CreatePayrollModel(
            name="EmployeeLoan",
            fields=[
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("reference", models.CharField(max_length=120)),
                ("principal", models.DecimalField(max_digits=16, decimal_places=2)),
                ("installment", models.DecimalField(max_digits=16, decimal_places=2)),
                ("first", models.DateField()),
                ("author", models.UUIDField()),
                ("reviewer", models.UUIDField(null=True)),
                ("status", models.CharField(max_length=120)),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=["employee", "reference"], name="pr_key_4"),
            ]},
        ),
        CreatePayrollModel(
            name="PayrollRun",
            fields=[
                ("period", models.ForeignKey("hrms.PayrollPeriod", models.PROTECT, related_name="+")),
                ("version", models.PositiveIntegerField(default=0)),
                ("actor", models.UUIDField()),
                ("status", models.CharField(max_length=120)),
                ("totals", models.JSONField(default=dict)),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=["period", "version"], name="pr_key_5"),
            ]},
        ),
        CreatePayrollModel(
            name="PayrollRunEmployee",
            fields=[
                ("run", models.ForeignKey("hrms.PayrollRun", models.PROTECT, related_name="+")),
                ("employee", models.ForeignKey("hrms.Employee", models.PROTECT, related_name="+")),
                ("slip", models.ForeignKey("hrms.Payslip", models.PROTECT, related_name="+", null=True)),
                ("snapshot", models.JSONField(default=dict)),
                ("issues", models.JSONField(default=list)),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=["run", "employee"], name="pr_key_6"),
            ]},
        ),
        CreatePayrollModel(
            name="LoanInstallment",
            fields=[
                ("loan", models.ForeignKey("hrms.EmployeeLoan", models.PROTECT, related_name="+")),
                ("period", models.ForeignKey("hrms.PayrollPeriod", models.PROTECT, related_name="+")),
                ("amount", models.DecimalField(max_digits=16, decimal_places=2)),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=["loan", "period"], name="pr_key_7"),
            ]},
        ),
        CreatePayrollModel(
            name="PayrollApprovalHistory",
            fields=[
                ("period", models.ForeignKey("hrms.PayrollPeriod", models.PROTECT, related_name="+")),
                ("actor", models.UUIDField()),
                ("action", models.CharField(max_length=120)),
                ("reason", models.TextField(blank=True)),
                ("version", models.PositiveIntegerField(default=0)),
            ],
        ),
        CreatePayrollModel(
            name="PaymentBatch",
            fields=[
                ("period", models.ForeignKey("hrms.PayrollPeriod", models.PROTECT, related_name="+")),
                ("reference", models.CharField(max_length=120)),
                ("author", models.UUIDField()),
                ("total", models.DecimalField(max_digits=16, decimal_places=2)),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=["period"], name="pr_key_8"),
                models.UniqueConstraint(fields=["tenant", "reference"], name="pr_key_9"),
            ]},
        ),
        CreatePayrollModel(
            name="PayrollPayment",
            fields=[
                ("batch", models.ForeignKey("hrms.PaymentBatch", models.PROTECT, related_name="+")),
                ("slip", models.ForeignKey("hrms.Payslip", models.PROTECT, related_name="+")),
                ("bank", models.ForeignKey("hrms.BankDetail", models.PROTECT, related_name="+")),
                ("amount", models.DecimalField(max_digits=16, decimal_places=2)),
                ("reference", models.CharField(max_length=120)),
                ("status", models.CharField(max_length=120)),
                ("reviewer", models.UUIDField(null=True)),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=["slip"], name="pr_key_10"),
                models.UniqueConstraint(
                    fields=["tenant", "reference"], condition=models.Q(status="matched"), name="pr_matched_ref"
                ),
            ]},
        ),
    ]
