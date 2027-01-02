from calendar import monthrange

from django.db.models import Sum

from kernel.common.exceptions import PermissionDeniedError
from modules.hrms import models as m
from modules.hrms.access import payroll_access
from modules.hrms.selectors.payroll_reports import REPORTS, register
from modules.hrms.services.attendance_period import bounds
from modules.hrms.services.calendar import daterange, holiday_dates
from modules.hrms.services.payroll_master import CATEGORIES, INPUTS, MASTERS, item, plain, require, rules
from modules.hrms.services.payroll_period import employees
from modules.hrms.services.payroll_service import _paid_days

PAGES = (
    "payroll-dashboard",
    "ctc",
    "salary-revisions",
    "payroll-period",
    "attendance-summary",
    "leave-lop",
    "overtime",
    "variable-earnings",
    "bonus-incentives",
    "loans-advances",
    "reimbursement",
    "other-deductions",
    "payroll-encashment",
    "arrears",
    "monthly-salary",
    "payroll-verification",
    "payroll-approval",
    "statutory-deductions",
    "bank-payment",
    "payment-reconciliation",
    "payroll-closing",
    "payroll-reports",
)


def people(company):
    return m.Employee.objects.filter(company=company, is_deleted=False, profile_status="active").order_by(
        "employee_code"
    )


def attendance_summary(company, month, menu):
    first, last = bounds(month)
    holidays = holiday_dates(company, first, last)
    result = []
    for employee in employees(company, month):
        start = max(employee.date_of_joining, first)
        end = min(employee.date_of_leaving or last, last)
        entries = m.Attendance.objects.filter(employee=employee, date__range=(start, end))
        identity = {"employee": str(employee)}
        if menu == "overtime":
            for entry in entries.filter(overtime_minutes__gt=0):
                result.append(
                    dict(identity, day=entry.date, minutes=entry.overtime_minutes, approved=entry.approved_overtime)
                )
            continue
        paid = _paid_days(employee, start, end)
        eligible = (end - start).days + 1
        if menu == "leave-lop":
            leave = m.LeaveRequest.objects.filter(employee=employee, start_date__lte=end, end_date__gte=start)
            result.append(
                dict(
                    identity,
                    eligible=eligible,
                    payable=paid,
                    lop=eligible - paid,
                    approved_requests=leave.filter(status="approved").count(),
                    pending_requests=leave.filter(status="pending").count(),
                )
            )
            continue
        by_date = {a.date: a.status for a in entries}
        counts = dict.fromkeys(
            ("present", "half_day", "absent", "on_leave", "incomplete", "missing", "off", "holiday"), 0
        )
        for day in daterange(start, end):
            if day.weekday() in company.weekly_off_days:
                counts["off"] += 1
            elif day in holidays:
                counts["holiday"] += 1
            else:
                counts[by_date.get(day, "missing")] += 1
        result.append(dict(identity, eligible=eligible, paid=paid, **counts))
    return result


def rows_for(company, period, month, menu, data):
    if menu in ("attendance-summary", "leave-lop", "overtime"):
        return attendance_summary(company, month, menu)
    if menu in MASTERS:
        rows = m.PayrollRule.objects.filter(company=company, category=menu).order_by("-effective")
        return [
            {
                "id": r.pk,
                "name": r.name,
                "code": r.code,
                "effective": r.effective,
                "active": r.active,
                "status": "rejected" if r.settings.get("rejected") else "approved" if r.approver else "pending",
                **r.settings,
            }
            for r in rows
        ]
    if menu in ("ctc", "salary-revisions"):
        revisions = m.SalaryRevision.objects.filter(employee__company=company).select_related("employee")
        rows = [
            {
                "id": r.pk,
                "employee": str(r.employee),
                "effective": r.effective,
                "basic": r.basic,
                "components": r.components,
                "reason": r.reason,
                "status": r.status,
            }
            for r in revisions.order_by("-effective")
        ]
        if menu == "ctc":
            for row in m.SalaryStructure.objects.filter(employee__company=company).select_related("employee"):
                lines = list(row.components.values("name", "kind", "calc_type", "value"))
                rows.append(
                    dict(
                        employee=str(row.employee),
                        effective=row.effective_from,
                        basic=row.basic,
                        components=lines,
                        status="assigned",
                    )
                )
        return rows
    selected = data.get("employee")
    report = data["report"]
    if menu == "payroll-reports":
        menu = {
            "Loans outstanding": "loans-advances",
            "Bank payments": "bank-payment",
            "Reconciliation": "payment-reconciliation",
            "Reimbursements": "reimbursement",
            "Leave encashment": "payroll-encashment",
            "Arrears": "arrears",
        }.get(report, menu)
    if menu == "loans-advances":
        rows = []
        loans = m.EmployeeLoan.objects.filter(employee__company=company).select_related("employee")
        for loan in loans:
            if selected and loan.employee_id != selected:
                continue
            paid = m.LoanInstallment.objects.filter(loan=loan).aggregate(total=Sum("amount"))["total"] or 0
            rows.append(
                dict(
                    id=loan.pk,
                    employee=str(loan.employee),
                    reference=loan.reference,
                    first=loan.first,
                    principal=loan.principal,
                    installment=loan.installment,
                    outstanding=loan.principal - paid,
                    status=loan.status,
                )
            )
        return rows
    if menu in INPUTS:
        return [
            dict(
                id=r.pk, employee=str(r.employee), name=r.name, reference=r.reference, amount=r.amount, status=r.status
            )
            for r in m.PayrollInput.objects.filter(period=period, kind=menu).select_related("employee")
            if not selected or r.employee_id == selected
        ]
    if menu in ("bank-payment", "payment-reconciliation"):
        if not period:
            return []
        rows = m.PayrollPayment.objects.filter(batch__period=period).select_related("batch", "slip__employee")
        return [
            dict(
                id=r.pk,
                batch=r.batch.reference,
                employee=str(r.slip.employee),
                amount=r.amount,
                reference=r.reference,
                status=r.status,
            )
            for r in rows
            if not selected or r.slip.employee_id == selected
        ]
    if menu in ("payroll-period", "payroll-closing"):
        return list(m.PayrollPeriod.objects.filter(company=company).values("month", "version", "status", "blockers"))
    if menu == "payroll-verification" and period:
        lines = m.PayrollRunEmployee.objects.filter(run__period=period, run__version=period.version)
        return [
            dict(employee=str(line.employee), issues=line.issues, **line.snapshot)
            for line in lines.select_related("employee")
        ]
    view = {
        "statutory-deductions": "Deductions",
        "payroll-reports": report,
    }.get(menu, "Monthly salary")
    return register(company, month, view, data.get("employee"))


def workspace(actor, data):
    menu, month = data["menu"], data["month"]
    require(menu in (*MASTERS, *PAGES), "Unknown payroll screen.")
    if not payroll_access(actor, menu=menu):
        raise PermissionDeniedError("Payroll access required.")
    companies = m.Company.objects.order_by("name")
    result = {"companies": list(companies.values("id", "name")), "rows": [], "reports": REPORTS}
    if not data.get("company"):
        return result
    company = item(companies, data["company"])
    period = m.PayrollPeriod.objects.filter(company=company, month=month).first()
    run = m.PayrollRun.objects.filter(period=period, version=period.version).first() if period else None
    result.update(
        status=period.status if period else "unopened",
        version=period.version if period else 0,
        blockers=period.blockers if period else [],
        totals=run.totals if run else {},
        add=payroll_access(actor, menu=menu, action="add"),
        approve=payroll_access(actor, menu=menu, action="approve"),
        rows=rows_for(company, period, month, menu, data),
    )
    categories = ("statutory-configuration", "tax-configuration", "deduction-rules")
    active = rules(company, month)
    calendar = next((r for r in active if r.category == "payroll-calendar"), None)
    if calendar:
        result["cutoff"] = month.replace(day=min(calendar.settings["cutoff"], monthrange(month.year, month.month)[1]))
    if menu in (*INPUTS, *categories, "ctc", "salary-revisions", "loans-advances", "payroll-reports"):
        result["people"] = [{"id": e.pk, "name": str(e)} for e in people(company)]
    if menu in CATEGORIES:
        result["templates"] = [
            {"id": r.pk, "name": r.name, "category": r.category} for r in active if r.category == CATEGORIES[menu]
        ]
    if menu in ("ctc", "salary-revisions", "salary-structure-template"):
        result["templates"] = [
            {"id": r.pk, "name": r.name, "category": r.category, **r.settings}
            for r in active
            if r.category in ("salary-component-master", "salary-structure-template")
        ]
    if menu == "payroll-encashment":
        comp = m.CompOffRequest.objects.filter(employee__company=company, status="approved")
        paid = m.PayrollInput.objects.filter(comp__isnull=False).exclude(status="rejected")
        result["comp"] = list(comp.exclude(pk__in=paid.values("comp")).values("id", "employee_id", "worked", "days"))
        cash = m.LeaveEncashment.objects.filter(employee__company=company, status="approved")
        linked = m.PayrollInput.objects.filter(cash__isnull=False).exclude(status="rejected")
        result["cash"] = list(cash.exclude(pk__in=linked.values("cash")).values("id", "employee_id", "amount", "days"))
    if period and menu in ("payroll-approval", "payroll-closing"):
        result["history"] = list(
            m.PayrollApprovalHistory.objects.filter(period=period).values("action", "reason", "version", "created_at")
        )
    return plain(result)
