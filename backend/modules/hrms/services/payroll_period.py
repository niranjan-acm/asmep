from decimal import Decimal

from django.db.models import Q

from modules.hrms.models import (
    AttendancePeriod,
    AttendanceRegularization,
    Employee,
    EmployeeLoan,
    LeaveRequest,
    PayrollInput,
    PayrollPeriod,
    PayrollRule,
    PayrollRun,
    PayrollRunEmployee,
    Payslip,
    SalaryRevision,
)
from modules.hrms.services.attendance_period import bounds
from modules.hrms.services.payroll_calculation import preview
from modules.hrms.services.payroll_master import ZERO, audit, require, rules


def employees(company, month):
    from modules.hrms.services.exit_calculation import reserved

    first, last = bounds(month)
    return (
        Employee.objects.filter(company=company, is_deleted=False, profile_status="active", date_of_joining__lte=last)
        .filter(Q(date_of_leaving__isnull=True) | Q(date_of_leaving__gte=first))
        .exclude(pk__in=reserved(company, month))
        .select_related("company")
        .order_by("employee_code")
    )


def slips(period):
    return Payslip.objects.filter(
        employee__company=period.company, period_year=period.month.year, period_month=period.month.month
    )


def payroll_inputs(period):
    from modules.hrms.services.exit_calculation import reserved

    return PayrollInput.objects.filter(period=period).exclude(employee_id__in=reserved(period.company, period.month))


def checks(period, policies):
    company = period.company
    first, last = bounds(period.month)
    staff = employees(company, first)
    inputs = payroll_inputs(period)
    scope = {"employee__company": company, "status": "pending"}
    issues = []
    if not AttendancePeriod.objects.filter(company=company, month=first, locked=True).exists():
        issues.append("Lock attendance")
    if not any(r.category == "payroll-policy" and r.settings["reason"] for r in policies):
        issues.append("Approve the payroll policy and record Finance sign-off on rates and eligibility")
    if PayrollRule.objects.filter(company=company, effective__lte=first, approver=None).exists():
        issues.append("Review pending rules")
    if AttendanceRegularization.objects.filter(**scope, date__range=(first, last)).exists():
        issues.append("Resolve attendance corrections")
    if LeaveRequest.objects.filter(**scope, start_date__lte=last, end_date__gte=first).exists():
        issues.append("Resolve pending leave")
    if SalaryRevision.objects.filter(**scope, effective__lte=last).exists():
        issues.append("Review salary revisions")
    if inputs.filter(cash__isnull=False, status="approved").exclude(cash__status="approved").exists():
        issues.append("Review changed leave encashments")
    if inputs.filter(status="pending").exists():
        issues.append("Review pending adjustments")
    if inputs.filter(status="approved").exclude(employee__in=staff).exists():
        issues.append("An input belongs to an ineligible employee")
    if EmployeeLoan.objects.filter(**scope, first__lte=first).exists():
        issues.append("Review pending loans")
    if PayrollPeriod.objects.filter(company=company, month__lt=first).exclude(status="closed").exists():
        issues.append("Close previous payroll periods")
    return issues


def generate(actor, period):
    require(period.status in ("open", "draft"), "Return the run for correction first.")
    require(not slips(period).filter(status="published").exists(), "Published payslips cannot be changed.")
    period.version += 1
    period.maker = actor.pk
    period.reviewer = period.approver = None
    policies = rules(period.company, period.month)
    period.blockers = checks(period, policies)
    run = PayrollRun.objects.create(period=period, version=period.version, actor=actor.pk, status="draft")
    total = ZERO
    count = 0
    for emp in employees(period.company, period.month):
        values, snapshot, issues = preview(emp, period, policies)
        slip = None
        if values:
            slip, _ = Payslip.objects.update_or_create(
                employee=emp, period_year=period.month.year, period_month=period.month.month, defaults=values
            )
            audit(actor, slip, "calculate_pay")
            total += Decimal(snapshot["net_pay"])
        line = PayrollRunEmployee.objects.create(run=run, employee=emp, slip=slip, snapshot=snapshot, issues=issues)
        audit(actor, line, "snapshot_pay")
        count += 1
        if issues:
            period.blockers.append(emp.employee_code + ": " + " / ".join(issues))
    require(count, "No eligible employees.")
    run.totals = {"employees": count, "net": str(total)}
    run.save()
    audit(actor, run, "calculate_payroll")
    period.status = "draft"


def verify(period, run):
    policies = rules(period.company, period.month)
    problems = checks(period, policies)
    require(not problems and not period.blockers, "Resolve the exceptions and regenerate this run.")
    rows = PayrollRunEmployee.objects.filter(run=run).select_related("slip")
    lines = {row.employee_id: row for row in rows}
    staff = list(employees(period.company, period.month))
    require(lines and set(lines) == {e.pk for e in staff}, "Employee eligibility changed. Regenerate.")
    require(slips(period).count() == len(lines), "Reconcile unmatched drafts.")
    for emp in staff:
        row = lines[emp.pk]
        values, snapshot, issues = preview(emp, period, policies)
        require(values and not issues and snapshot == row.snapshot, "Inputs changed. Return and regenerate.")
        require(row.slip and row.slip.status == "draft", "A draft is missing.")
        require(all(getattr(row.slip, k) == v for k, v in values.items()), "A draft changed. Regenerate.")
