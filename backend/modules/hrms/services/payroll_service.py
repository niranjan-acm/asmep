from calendar import monthrange
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from kernel.events.publisher import publish
from modules.hrms.models import (
    Attendance,
    Employee,
    LeaveRequest,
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
    *, actor, employee: Employee, effective_from: date, basic: Decimal, components: list[dict]
) -> SalaryStructure:
    if basic <= 0:
        raise DomainError("Basic salary must be positive.")
    if SalaryStructure.objects.filter(employee=employee, effective_from=effective_from).exists():
        raise DomainError("A salary structure already exists for this effective date.")
    structure = SalaryStructure.objects.create(employee=employee, effective_from=effective_from, basic=basic)
    for c in components:
        if c["value"] < 0:
            raise DomainError(f"Component '{c['name']}' cannot be negative.")
        SalaryComponent.objects.create(structure=structure, **c)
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
    half_leave = set(
        LeaveRequest.objects.filter(
            employee=employee,
            status=LeaveRequest.Status.APPROVED,
            is_half_day=True,
            leave_type__is_paid=True,
            start_date__range=(first, last),
        ).values_list("start_date", flat=True)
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
                row.status == Attendance.Status.ON_LEAVE and row.leave_request and row.leave_request.leave_type.is_paid
            ):
                credit = Decimal(1)
        if day in half_leave:
            credit = min(Decimal(1), credit + HALF)
        paid += credit
    return paid


def compute(employee: Employee, year: int, month: int) -> dict:
    total_days = monthrange(year, month)[1]
    first, last = date(year, month, 1), date(year, month, total_days)
    structure = (
        SalaryStructure.objects.filter(employee=employee, effective_from__lte=last)
        .prefetch_related("components")
        .first()
    )
    if structure is None:
        raise DomainError("No salary structure effective for this period.")

    paid = _paid_days(employee, first, last)
    factor = paid / Decimal(total_days)
    basic = money(structure.basic * factor)
    earnings = [{"name": "Basic", "amount": basic}]
    deductions = []
    for c in structure.components.all():
        if c.kind == SalaryComponent.Kind.EARNING:
            full = c.value if c.calc_type == "fixed" else structure.basic * c.value / 100
            earnings.append({"name": c.name, "amount": money(full * factor)})
        elif paid > 0:
            amount = c.value if c.calc_type == "fixed" else basic * c.value / 100
            deductions.append({"name": c.name, "amount": money(amount)})
    gross = sum((e["amount"] for e in earnings), ZERO)
    total_ded = sum((d["amount"] for d in deductions), ZERO)
    if gross - total_ded < 0:
        raise DomainError("Deductions exceed earnings (negative net pay).")
    return {
        "salary_structure": structure,
        "total_days": total_days,
        "paid_days": paid,
        "lop_days": Decimal(total_days) - paid,
        "gross_earnings": gross,
        "total_deductions": total_ded,
        "net_pay": gross - total_ded,
        "breakdown": {
            "earnings": [{"name": e["name"], "amount": str(e["amount"])} for e in earnings],
            "deductions": [{"name": d["name"], "amount": str(d["amount"])} for d in deductions],
        },
    }


def generate_payslips(*, actor, year: int, month: int, employee_ids=None) -> dict:
    """Create/refresh DRAFT payslips. Published payslips are never touched."""
    first, last = date(year, month, 1), date(year, month, monthrange(year, month)[1])
    employees = (
        Employee.objects.filter(profile_status="active")
        .select_related("company")
        .filter(is_deleted=False, date_of_joining__lte=last)
        .filter(Q(date_of_leaving__isnull=True) | Q(date_of_leaving__gte=first))
    )
    if employee_ids:
        employees = employees.filter(id__in=employee_ids)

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
    drafts = list(
        Payslip.objects.select_for_update().filter(period_year=year, period_month=month, status=Payslip.Status.DRAFT)
    )
    now = timezone.now()
    for slip in drafts:
        slip.status, slip.published_at = Payslip.Status.PUBLISHED, now
        slip.save(update_fields=["status", "published_at", "updated_at"])
        publish(
            "hrms.payslip.published.v1",
            {"payslip_id": str(slip.id), "employee_id": str(slip.employee_id)},
        )
    record_audit(
        action="publish_payslips",
        entity_type="hrms.Payslip",
        entity_id=f"{year}-{month:02d}",
        actor=actor,
        changes={"count": len(drafts)},
    )
    return len(drafts)
