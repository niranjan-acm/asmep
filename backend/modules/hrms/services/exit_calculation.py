from decimal import Decimal

from django.db.models import Exists, OuterRef

from modules.hrms import models as m
from modules.hrms.services import payroll_adjustment, payroll_service, salary_calculation
from modules.hrms.services.exit_clearance import cleared
from modules.hrms.services.exit_master import check
from modules.hrms.services.exit_separation import shortfall
from modules.hrms.services.payroll_master import rules


def salary_owner(case):
    return m.Payslip.objects.filter(
        employee=case.employee, period_year=case.last.year, period_month=case.last.month
    ).first()


def reserved(company, month):
    return (
        m.FinalSettlement.objects.filter(
            company=company, case__last__year=month.year, case__last__month=month.month, snapshot__salary=True
        )
        .exclude(status="superseded")
        .values("case__employee_id")
    )


def cutoff(case):
    employee = case.employee
    last = case.last
    first = max(last.replace(day=1), employee.date_of_joining)
    check(
        not m.AttendanceRegularization.objects.filter(employee=employee, date__lte=last, status="pending").exists(),
        "Resolve pending attendance corrections.",
    )
    check(not m.LeaveRequest.objects.filter(employee=employee, start_date__lte=last, status="pending").exists())
    check(not m.SalaryRevision.objects.filter(employee=employee, effective__lte=last, status="pending").exists())
    holidays = payroll_service.holiday_dates(employee.company, first, last)
    entries = {r.date: r for r in m.Attendance.objects.filter(employee=employee, date__range=(first, last))}
    for day in payroll_service.daterange(first, last):
        row = entries.get(day)
        if not row and (day.weekday() in employee.company.weekly_off_days or day in holidays):
            continue
        check(row and row.status != "incomplete", f"Resolve attendance for {day:%d-%m-%Y}.")
    check(not any(r.overtime_minutes > r.approved_overtime for r in entries.values()), "Resolve pending overtime.")
    return [[str(day), row.status, row.approved_overtime, str(row.updated_at)] for day, row in sorted(entries.items())]


def gratuity_amount(basic, days, settings):
    if days < int(settings["service_days"]):
        return Decimal(0)
    years = days // 365
    raw = basic * years * Decimal(settings["factor"]) / Decimal(settings["divisor"])
    ceiling = Decimal(settings["ceiling"])
    return payroll_service.money(min(raw, ceiling) if ceiling else raw)


def check_salary_payments(*, employee: m.Employee) -> None:
    slips = m.Payslip.objects.filter(employee=employee)
    check(not slips.filter(status="draft").exists(), "Resolve draft payslips.")
    published = slips.filter(status="published")
    closed = m.PayrollPeriod.objects.filter(
        company_id=employee.company_id,
        status="closed",
        month__year=OuterRef("period_year"),
        month__month=OuterRef("period_month"),
    )
    check(not published.filter(~Exists(closed)).exists(), "Close the payroll period first.")
    # A closed zero-net slip has no bank transaction to match.
    matched = m.PayrollPayment.objects.filter(slip_id=OuterRef("pk"), status="matched")
    check(
        not published.exclude(net_pay=0).filter(~Exists(matched)).exists(),
        "Reconcile published salary payments before final settlement.",
    )


def final_salary(*, case, period):
    employee = case.employee
    month = case.last.replace(day=1)
    if period is None:
        period = m.PayrollPeriod(company=case.company, month=month, status="open")
    check(period.month == month and period.company_id == employee.company_id)
    check(
        not m.PayrollRule.objects.filter(company=case.company, effective__lte=month, approver=None).exists(),
        "Review pending payroll rules.",
    )
    entries = m.PayrollInput.objects.filter(employee=employee, period_id=period.pk, status="approved")
    for entry in entries.select_related("cash", "comp"):
        if entry.cash_id:
            check(
                entry.cash.employee_id == employee.pk
                and entry.cash.status == "approved"
                and entry.amount == entry.cash.amount,
                "Review changed leave encashments.",
            )
        if entry.comp_id:
            check(entry.comp.employee_id == employee.pk and entry.comp.worked <= case.last)
            _, amount = payroll_adjustment.check_comp(entry.comp, period)
            check(amount == entry.amount, "Review the comp-off rate.")
    values, issues = salary_calculation.calculate(
        employee=employee, period=period, policies=rules(case.company, month), final=True
    )
    check(not issues, " / ".join(issues))
    return values["breakdown"]


def calculate(ctx, case, policy, gratuity):
    emp = case.employee
    check(case.status == "departed" and emp.date_of_leaving == case.last, "Complete effective offboarding first.")
    check(cleared(ctx, case), "Resolve mandatory clearance and handovers.")
    check(not ctx.rows(m.ExitClearance).filter(case=case, status="outstanding").exists())
    check(not ctx.rows(m.NoticeAdjustment).filter(case=case, status="pending").exists())
    check(not ctx.rows(m.SettlementSource).filter(case=case, status="pending").exists())
    last = case.last
    month = last.replace(day=1)
    items = []

    def add(title, key, value, direction="earning"):
        amount = payroll_service.money(value)
        check(0 <= amount < 10**16)
        if amount:
            items.append([title, key, str(amount), direction])

    slip = salary_owner(case)
    snapshot = {
        "policy": str(policy.pk),
        "gratuity": str(gratuity.pk) if gratuity else None,
        "last": str(last),
        "salary": not slip,
        "attendance": cutoff(case),
    }
    inputs = m.PayrollInput.objects.filter(employee=emp).exclude(status="rejected")
    check(not inputs.filter(status="pending").exists(), "Resolve payroll inputs first.")
    check_salary_payments(employee=emp)
    outstanding = inputs.exclude(period__status="closed")
    if slip:
        check(not outstanding.exists(), "Reconcile outstanding payroll inputs first.")
        snapshot["paid_slip"] = str(slip.pk)
    else:
        period = ctx.rows(m.PayrollPeriod).filter(month=month).first()
        owns_salary = ctx.rows(m.FinalSettlement).filter(case=case, snapshot__salary=True).exists()
        check(
            owns_salary or not period or period.status == "open",
            "Resolve the existing payroll run before allocating final salary.",
        )
        check(
            not outstanding.exclude(period__company=ctx.company, period__month=month, status="approved").exists(),
            "Reconcile outstanding payroll inputs first.",
        )
        detail = final_salary(case=case, period=period)
        snapshot["segments"] = detail["segments"]
        snapshot["payroll"] = detail
        for group, direction in (("earnings", "earning"), ("deductions", "recovery")):
            for index, line in enumerate(detail[group]):
                key = line.get("source", f"salary:{group}:{index}")
                add(line["name"], key, Decimal(line["amount"]), direction)
        add("Reimbursement", "salary:reimbursement", Decimal(detail["reimbursement"]))
    salary = (
        m.SalaryStructure.objects.filter(employee=emp, effective_from__lte=last).order_by("-effective_from").first()
    )
    check(salary, "Confirm final salary structure.")
    rate = salary.basic
    if case.rules["basis"] == "gross":
        for part in salary.components.filter(kind="earning"):
            rate += part.value if part.calc_type == "fixed" else salary.basic * part.value / 100
    add("Notice recovery", "notice", rate * shortfall(case) / Decimal(case.rules["divisor"]), "recovery")
    if policy.settings["gratuity"] == "Yes":
        check(gratuity, "Select an independently approved gratuity rule.")
        add(
            "Gratuity",
            "gratuity",
            gratuity_amount(salary.basic, (last - emp.date_of_joining).days + 1, gratuity.settings),
        )
    claims = m.LeaveEncashment.objects.filter(employee=emp)
    check(
        not claims.filter(status__in=("pending", "reviewed")).exists(),
        "Resolve leave encashments awaiting manager or HR approval.",
    )
    for claim in claims.filter(status="approved").exclude(pk__in=inputs.filter(cash__isnull=False).values("cash_id")):
        add("Leave encashment", "leave:" + str(claim.pk), claim.amount)
    loans = m.EmployeeLoan.objects.filter(employee=emp)
    check(not loans.filter(status="pending").exists(), "Resolve pending loans.")
    for loan in loans.filter(status="approved"):
        installments = m.LoanInstallment.objects.filter(loan=loan)
        add(
            "Outstanding loan", "loan:" + str(loan.pk), loan.principal - sum(r.amount for r in installments), "recovery"
        )
    for debt in ctx.rows(m.ExitClearance).filter(case=case, status="approved"):
        add(debt.title, "clearance:" + str(debt.pk), debt.amount, "recovery")
    for source in ctx.rows(m.SettlementSource).filter(case=case, status="approved"):
        check(not inputs.filter(reference__iexact=source.reference).exists(), "Duplicate payroll reference.")
        add(source.title, "manual:" + str(source.pk), source.amount, source.direction)
    items.sort(key=lambda x: x[1])
    snapshot["items"] = items
    return snapshot
