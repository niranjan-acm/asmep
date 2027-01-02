from decimal import Decimal

from django.db.models import Sum

from modules.hrms.models import Attendance, CompOffRequest, EmployeeLoan, LoanInstallment, PayrollInput
from modules.hrms.services.attendance_period import bounds
from modules.hrms.services.calendar import working_days
from modules.hrms.services.payroll_master import ZERO, require
from modules.hrms.services.payroll_service import compute, money


def charge(rule, basic, gross):
    settings = rule.settings
    low, high = Decimal(settings["floor"]), Decimal(settings["ceiling"])
    if gross < low or (high and gross > high):
        return ZERO
    amount = Decimal(settings["amount"])
    if settings["basis"] != "fixed":
        base = basic if settings["basis"] == "basic" else gross
        amount = base * amount / 100
    cap = Decimal(settings["limit"])
    return money(min(amount, cap) if cap else amount)


def calculate(*, employee, period, policies, final: bool = False):
    """Apply the same monthly rates and inputs before exit-specific recoveries."""
    require(employee.company_id == period.company_id, "Check the salary company.")

    first, last = bounds(period.month)
    start = max(first, employee.date_of_joining)
    end = min(last, employee.date_of_leaving or last)
    result = compute(employee, first.year, first.month, allow_recovery=final)
    detail = result["breakdown"]
    issues = []
    rows = {r.date: r for r in Attendance.objects.filter(employee=employee, date__range=(start, end))}
    missing = [str(d) for d in working_days(employee.company, start, end) if d not in rows]
    if missing:
        issues.append("Missing attendance on " + ", ".join(missing))
    if any(r.status == "incomplete" or r.overtime_minutes > r.approved_overtime for r in rows.values()):
        issues.append("Unresolved punch or overtime")
    minutes = sum(r.approved_overtime for r in rows.values())
    detail["overtime_minutes"] = minutes
    detail["attendance"] = {str(d): row.status for d, row in sorted(rows.items())}
    detail["employer"] = []
    detail["loans"] = {}
    detail["employee"] = employee.full_name
    detail["employee_code"] = employee.employee_code
    detail["company"] = period.company.name
    detail["department"] = str(employee.department or "")
    detail["branch"] = str(employee.branch or "")
    detail["rules"] = [
        str(r.pk) for r in policies if r.category not in ("bank-payment-configuration", "payroll-calendar")
    ]
    detail["inputs"] = []
    detail["reimbursement"] = "0.00"

    def add(group, name, amount):
        if amount:
            detail[group].append({"name": name, "amount": str(money(amount))})

    if minutes:
        rate = next((Decimal(r.settings["amount"]) for r in policies if r.category == "overtime-rate-master"), ZERO)
        if not rate:
            issues.append("Approve a positive hourly overtime rate")
        if (
            CompOffRequest.objects.filter(
                employee=employee, worked__in=[d for d, r in rows.items() if r.approved_overtime]
            )
            .exclude(status="rejected")
            .exists()
        ):
            issues.append("Resolve overlapping overtime and comp-off")
        add("earnings", "Overtime", rate * minutes / 60)
    reimbursement = ZERO
    entries = PayrollInput.objects.filter(employee=employee, period_id=period.pk, status="approved").order_by("pk")
    if final:
        detail["sources"] = []
    for row in entries:
        if final:
            detail["sources"].append(
                {
                    "id": str(row.pk),
                    "kind": row.kind,
                    "amount": str(row.amount),
                    "reference": row.reference,
                    "cash": str(row.cash_id or ""),
                    "comp": str(row.comp_id or ""),
                }
            )
        detail["inputs"].append(str(row.pk))
        if row.kind == "reimbursement":
            reimbursement += row.amount
        else:
            group = "deductions" if row.kind == "other-deductions" else "earnings"
            add(group, row.name, row.amount)
            if final and row.amount:
                detail[group][-1]["source"] = f"leave:{row.cash_id}" if row.cash_id else f"salary:input:{row.pk}"
    detail["reimbursement"] = str(money(reimbursement))
    # Exit recovers the full outstanding principal separately, including this month.
    if not final:
        loans = EmployeeLoan.objects.filter(employee=employee, first__lte=first, status="approved").order_by("pk")
        for loan in loans:
            paid = LoanInstallment.objects.filter(loan=loan).aggregate(total=Sum("amount"))["total"] or ZERO
            amount = min(loan.installment, loan.principal - paid)
            if amount > ZERO:
                add("deductions", "EMI " + loan.reference, amount)
                detail["loans"][str(loan.pk)] = str(amount)
    gross = sum(Decimal(line["amount"]) for line in detail["earnings"])
    basic = Decimal(detail["earnings"][0]["amount"])
    for rule in policies:
        if rule.category not in ("statutory-configuration", "tax-configuration", "deduction-rules"):
            continue
        eligible = rule.settings.get("employees", [])
        if eligible and str(employee.pk) not in eligible:
            continue
        group = "employer" if rule.settings["kind"] == "employer" else "deductions"
        if any(line["name"].casefold() == rule.name.casefold() for line in detail[group]):
            issues.append("Duplicate component " + rule.name)
            continue
        if gross:
            add(group, rule.name, charge(rule, basic, gross))
    deducted = sum((Decimal(line["amount"]) for line in detail["deductions"]), ZERO)
    require(final or gross >= deducted, "Deductions exceed earnings.")
    result.update(gross_earnings=gross, total_deductions=deducted, net_pay=gross - deducted + reimbursement)
    return result, issues
