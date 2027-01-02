from datetime import date
from decimal import Decimal
from uuid import UUID

from django.core.serializers.json import DjangoJSONEncoder

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import PayrollRule

MASTERS = (
    "salary-component-master",
    "salary-structure-template",
    "payroll-policy",
    "payroll-calendar",
    "statutory-configuration",
    "tax-configuration",
    "overtime-rate-master",
    "deduction-rules",
    "loan-advance-type",
    "reimbursement-category",
    "bonus-incentive-type",
    "bank-payment-configuration",
)
INPUTS = (
    "variable-earnings",
    "bonus-incentives",
    "reimbursement",
    "other-deductions",
    "payroll-encashment",
    "arrears",
)
CATEGORIES = {
    "loans-advances": "loan-advance-type",
    "bonus-incentives": "bonus-incentive-type",
    "reimbursement": "reimbursement-category",
}
ZERO = Decimal("0")


def require(condition, message):
    if not condition:
        raise DomainError(message)


def audit(actor, obj, action):
    record_audit(actor=actor, action=action, entity_type=obj._meta.label, entity_id=obj.pk)


def item(query, pk):
    obj = query.filter(pk=pk).first()
    require(obj, "Select an available record in this company.")
    return obj


def plain(value):
    if isinstance(value, Decimal | UUID | date):
        return DjangoJSONEncoder().default(value)
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return value


def rules(company, day):
    latest = {}
    rows = PayrollRule.objects.filter(company=company, effective__lte=day, approver__isnull=False)
    for row in rows.order_by("effective", "pk"):
        latest[row.category, row.code] = row
    return [r for r in latest.values() if r.active]


def propose_rule(actor, company, data):
    category = data["menu"]
    name, code = data["name"], data["reference"].upper()
    effective = data["effective"]
    require(category in MASTERS and name and code, "Select a master, name and code.")
    require(effective.day == 1, "Use the first day of the payroll month.")
    if category in ("payroll-policy", "payroll-calendar", "overtime-rate-master", "bank-payment-configuration"):
        code = "DEFAULT"
    if category == "payroll-policy":
        require(data["reason"], "Record Finance sign-off before submitting a payroll policy.")
    if category == "salary-structure-template":
        require(data["amount"] > ZERO, "Enter a positive basic salary.")
    if category in ("statutory-configuration", "tax-configuration"):
        require(data["reason"], "Record the verified source and applicability.")
        require(data["basis"] == "fixed" or data["amount"] <= 100, "Rate cannot exceed 100 percent.")
    if category == "payroll-calendar":
        require(1 <= data["cutoff"] <= 31, "Choose a cutoff day.")
    require(
        not PayrollRule.objects.filter(company=company, category=category, code=code, effective=effective).exists(),
        "A version already exists for this code and date.",
    )
    keys = ("amount", "basis", "kind", "limit", "floor", "ceiling", "reason", "components", "cutoff", "employees")
    if data["employees"]:
        from modules.hrms.models import Employee

        count = Employee.objects.filter(company=company, pk__in=data["employees"], is_deleted=False).count()
        require(count == len(data["employees"]), "Select distinct employees from this company.")
    rule = PayrollRule.objects.create(
        company=company,
        category=category,
        name=name,
        code=code,
        effective=effective,
        author=actor.pk,
        active=data["active"],
        settings=plain({k: data[k] for k in keys}),
    )
    audit(actor, rule, "propose_payroll_rule")


def approve_rule(actor, company, data):
    row = item(PayrollRule.objects.filter(company=company, category=data["menu"]), data["id"])
    require(not row.approver and actor.pk != row.author, "A different approver must review this version.")
    if data["op"] == "reject_rule":
        row.settings = dict(row.settings, rejected=True, original_code=row.code)
        row.code = f"rejected:{row.pk}"
        row.active = False
    row.approver = actor.pk
    row.save()
    audit(actor, row, data["op"])
