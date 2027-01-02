from calendar import monthrange
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Q

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import (
    Attendance,
    Company,
    Employee,
    LeaveRequest,
    PayrollPeriod,
    PayrollRule,
    Payslip,
    SalaryComponent,
    SalaryStructure,
)
from modules.hrms.services.calendar import daterange, holiday_dates

ZERO = Decimal("0")
HALF = Decimal("0.5")


def money(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@transaction.atomic
def set_salary_structure(
    *, actor, employee: Employee, effective_from: date, basic: Decimal, components: list[dict], approved=False
) -> SalaryStructure:
    Company.objects.select_for_update().get(pk=employee.company_id)
    if not approved and (
        PayrollPeriod.objects.filter(company=employee.company).exists()
        or PayrollRule.objects.filter(
            company=employee.company, category="payroll-policy", approver__isnull=False
        ).exists()
    ):
        raise DomainError("Use Employee Salary to submit a revision for approval.")
    if (
        PayrollPeriod.objects.filter(company=employee.company, month__gte=effective_from.replace(day=1))
        .exclude(status="open")
        .exists()
    ):
        raise DomainError("Reopen unpublished runs or post a separate arrear.")
    if basic <= 0:
        raise DomainError("Basic salary must be positive.")
    if SalaryStructure.objects.filter(employee=employee, effective_from=effective_from).exists():
        raise DomainError("A salary structure already exists for this effective date.")
    structure = SalaryStructure.objects.create(employee=employee, effective_from=effective_from, basic=basic)
    for c in components:
        if c["value"] < 0:
            raise DomainError(f"Component '{c['name']}' cannot be negative.")
        line = SalaryComponent.objects.create(structure=structure, **c)
        record_audit(action="create", entity_type=line._meta.label, entity_id=line.pk, actor=actor)
    record_audit(
        action="create",
        entity_type="hrms.SalaryStructure",
        entity_id=structure.id,
        actor=actor,
        changes={"employee": str(employee.id), "effective_from": str(effective_from)},
    )
    return structure


def _paid_days(employee: Employee, first: date, last: date) -> Decimal:
    off = set(employee.company.weekly_off_days)
    holidays = holiday_dates(employee.company, first, last)
    att = {
        a.date: a
        for a in Attendance.objects.filter(employee=employee, date__range=(first, last)).select_related(
            "leave_request__leave_type"
        )
    }
    from collections import Counter

    half_leave = Counter(
        LeaveRequest.objects.filter(
            employee=employee,
            status=LeaveRequest.Status.APPROVED,
            is_half_day=True,
            start_date__range=(first, last),
        )
        .filter(Q(paid=True) | Q(paid__isnull=True, leave_type__is_paid=True))
        .values_list("start_date", flat=True)
    )
    paid = ZERO
    for day in daterange(first, last):
        if day < employee.date_of_joining or (employee.date_of_leaving and day > employee.date_of_leaving):
            continue
        if day.weekday() in off or day in holidays:
            paid += 1
            continue
        credit, row = ZERO, att.get(day)
        if row:
            if row.status == Attendance.Status.PRESENT:
                credit = Decimal(1)
            elif row.status == Attendance.Status.HALF_DAY:
                credit = HALF
            elif (
                row.status == Attendance.Status.ON_LEAVE
                and row.leave_request
                and (
                    row.leave_request.paid
                    if row.leave_request.paid is not None
                    else row.leave_request.leave_type.is_paid
                )
            ):
                credit = Decimal(1)
        if day in half_leave:
            credit = min(Decimal(1), credit + HALF * half_leave[day])
        paid += credit
    return paid


def compute(employee: Employee, year: int, month: int, *, allow_recovery: bool = False) -> dict:
    total_days = monthrange(year, month)[1]
    first, last = date(year, month, 1), date(year, month, total_days)
    start = max(first, employee.date_of_joining)
    end = min(last, employee.date_of_leaving or last)
    history = list(
        SalaryStructure.objects.filter(employee=employee, effective_from__lte=end)
        .prefetch_related("components")
        .order_by("effective_from")
    )
    if start > end or not history or history[0].effective_from > start:
        raise DomainError("No salary structure covering the full employment period.")

    paid = ZERO
    credits, debits, segments = {}, {}, []
    for index, structure in enumerate(history):
        stop = history[index + 1].effective_from - timedelta(days=1) if index + 1 < len(history) else end
        begin = max(start, structure.effective_from)
        if begin > stop:
            continue
        days = _paid_days(employee, begin, stop)
        paid += days
        factor = days / total_days
        segments.append({"from": str(begin), "to": str(stop), "structure": str(structure.pk), "paid": str(days)})
        credits["Basic"] = credits.get("Basic", ZERO) + structure.basic * factor
        for component in structure.components.all():
            earning = component.kind == SalaryComponent.Kind.EARNING
            amounts = credits if earning else debits
            if component.calc_type == "fixed":
                value = component.value * factor
                if not earning:
                    value = component.value * ((stop - begin).days + 1) / ((end - start).days + 1) if days else ZERO
            else:
                value = structure.basic * factor * component.value / 100
            amounts[component.name] = amounts.get(component.name, ZERO) + value
    earnings = [{"name": k, "amount": money(v)} for k, v in credits.items()]
    deductions = [{"name": k, "amount": money(v)} for k, v in debits.items()]
    gross = sum((e["amount"] for e in earnings), ZERO)
    total_ded = sum((d["amount"] for d in deductions), ZERO)
    if gross - total_ded < 0 and not allow_recovery:
        raise DomainError("Deductions exceed earnings (negative net pay).")
    return {
        "salary_structure": structure,
        "total_days": total_days,
        "paid_days": paid,
        "lop_days": Decimal((end - start).days + 1) - paid,
        "gross_earnings": gross,
        "total_deductions": total_ded,
        "net_pay": gross - total_ded,
        "breakdown": {
            "segments": segments,
            "outside_employment": total_days - (end - start).days - 1,
            "earnings": [{"name": e["name"], "amount": str(e["amount"])} for e in earnings],
            "deductions": [{"name": d["name"], "amount": str(d["amount"])} for d in deductions],
        },
    }


@transaction.atomic
def generate_payslips(*, actor, year: int, month: int, employee_ids=None) -> dict:
    """Create/refresh DRAFT payslips. Published payslips are never touched."""
    first, last = date(year, month, 1), date(year, month, monthrange(year, month)[1])
    employees = (
        Employee.objects.filter(profile_status="active")
        .select_related("company")
        .filter(is_deleted=False, date_of_joining__lte=last)
        .filter(Q(date_of_leaving__isnull=True) | Q(date_of_leaving__gte=first))
    )
    from modules.hrms.services.exit_calculation import reserved

    companies = list(Company.objects.select_for_update().order_by("pk"))
    for company in companies:
        employees = employees.exclude(pk__in=reserved(company, first))
    if employee_ids:
        employees = employees.filter(id__in=employee_ids)
    published = Payslip.objects.filter(period_year=year, period_month=month, status="published")
    if not employees.exclude(pk__in=published.values("employee")).exists():
        return {"generated": 0, "skipped_published": employees.count(), "errors": []}
    for company in companies:
        if (
            PayrollPeriod.objects.filter(company=company, month=first).exists()
            or PayrollRule.objects.filter(
                company=company, category="payroll-policy", approver__isnull=False, effective__lte=last
            ).exists()
        ):
            raise DomainError("Select a company and generate drafts from Monthly Salary.")

    result = {"generated": 0, "skipped_published": 0, "errors": []}
    for emp in employees:
        existing = Payslip.objects.filter(employee=emp, period_year=year, period_month=month).first()
        if existing and existing.status == Payslip.Status.PUBLISHED:
            result["skipped_published"] += 1
            continue
        try:
            with transaction.atomic():
                values = compute(emp, year, month)
                Payslip.objects.update_or_create(
                    employee=emp,
                    period_year=year,
                    period_month=month,
                    defaults={**values, "status": Payslip.Status.DRAFT},
                )
            result["generated"] += 1
        except DomainError as exc:
            result["errors"].append({"employee_code": emp.employee_code, "error": str(exc)})
    record_audit(
        action="generate_payslips",
        entity_type="hrms.Payslip",
        entity_id=f"{year}-{month:02d}",
        actor=actor,
        changes={"generated": result["generated"], "errors": len(result["errors"])},
    )
    return result


@transaction.atomic
def publish_payslips(*, actor, year: int, month: int) -> int:
    from modules.hrms.services.payroll_approval import advance

    periods = list(PayrollPeriod.objects.filter(month=date(year, month, 1), status="approved"))
    if len(periods) != 1 or Company.objects.count() != 1:
        raise DomainError("Use Payroll Approval for an approved company run.")
    period = periods[0]
    advance(actor=actor, period=period, op="publish", version=period.version, reason="")
    return Payslip.objects.filter(
        employee__company=period.company, period_year=year, period_month=month, status="published"
    ).count()
