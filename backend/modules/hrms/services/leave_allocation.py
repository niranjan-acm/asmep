from datetime import date
from decimal import ROUND_DOWN, Decimal

from django.db import transaction

from kernel.common.exceptions import DomainError
from modules.hrms.models import Employee, LeaveBalance, LeavePeriod, LeavePolicy, LeaveType
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.leave_ledger import account, post
from modules.hrms.services.leave_policy import HALF, ZERO, lock_company, period_for, require_hr, rule_for


def prorate(quota: Decimal, start: date, end: date, join: date) -> Decimal:
    days = max(0, (end - max(start, join)).days + 1)
    return (quota * days / ((end - start).days + 1) / HALF).to_integral_value(rounding=ROUND_DOWN) * HALF


def allocate_one(employee, kind, day, actor=None, *, scheduled=False):
    period = period_for(employee.company, day)
    rule = rule_for(employee, kind, day, strict=False)
    if not rule and LeavePolicy.objects.filter(company=employee.company, leave_type=kind, effective__lte=day).exists():
        return None, False
    if rule and employee.status == "probation" and not rule.rules["probation"]:
        return None, False
    if rule and not period:
        raise DomainError("Create the leave period before processing this policy.")
    year = period.start.year if period else day.year
    carry = ZERO
    if (
        not rule
        and not period
        and kind.carry_forward
        and not LeavePeriod.objects.filter(company=employee.company, start__year=year - 1).exists()
    ):
        prev = LeaveBalance.objects.filter(employee=employee, leave_type=kind, year=year - 1).first()
        if prev:
            carry = min(max(prev.available, ZERO), kind.max_carry_forward)
    amount = kind.annual_quota
    if rule:
        amount = rule.quota if rule.frequency == "annual" else ZERO
        if rule.rules["prorate"]:
            amount = prorate(amount, period.start, period.end, employee.date_of_joining)
    balance, created = account(employee=employee, kind=kind, year=year, actor=actor, allocation=amount, carry=carry)
    if rule and scheduled and rule.frequency == "monthly":
        if day > today(employee.company):
            raise DomainError("Future accrual is not allowed.")
        first = max(period.start, employee.date_of_joining, rule.policy.effective)
        if day >= first:
            # Cumulative rounding keeps twelve credits equal to the annual quota.
            months = (day.year - period.start.year) * 12 + day.month - period.start.month + 1
            if months <= 12:

                def cumulative(n):
                    return (rule.quota * n / 12 / HALF).to_integral_value(rounding=ROUND_DOWN) * HALF

                amount = cumulative(months) - cumulative(months - 1)
                if amount:
                    credited = post(
                        balance=balance, actor=actor, key=f"accrual:{day:%Y-%m}", kind="accrual", credit=amount
                    )
                    balance.refresh_from_db()
                    return balance, created or credited
    return balance, created


@transaction.atomic
def allocate(*, actor, company, leave_type, day, employee=None, department=None):
    require_hr(actor)
    lock_company(company)
    people = Employee.objects.filter(
        company=company, is_deleted=False, profile_status="active", date_of_joining__lte=day
    ).exclude(status__in=["resigned", "terminated"])
    if employee:
        people = people.filter(pk=employee.pk)
    if department:
        people = people.filter(department=department)
    if not leave_type.is_active or not leave_type.is_paid:
        raise DomainError("Choose an active paid leave type.")
    if employee and employee.company_id != company.pk or department and department.company_id != company.pk:
        raise DomainError("Choose the allocation scope within this company.")
    return sum(allocate_one(emp, leave_type, day, actor, scheduled=True)[1] for emp in people)


@transaction.atomic
def allocate_balances(*, year: int, employee: Employee | None = None, actor=None) -> int:
    employees = (
        Employee.objects.filter(is_deleted=False, profile_status="active")
        .exclude(status__in=["resigned", "terminated"])
        .select_related("company")
        .order_by("company_id", "id")
    )
    count = 0
    for emp in [employee] if employee else employees:
        lock_company(emp.company)
        current = today(emp.company)
        opening = LeavePeriod.objects.filter(company=emp.company, start__year=year).first()
        day = current if current.year == year else date(year, 1, 1)
        if opening and not period_for(emp.company, day, writable=False):
            day = opening.start
        if employee and emp.date_of_joining.year == year:
            day = max(day, emp.date_of_joining)
        if not employee and opening:
            day = opening.start
        for kind in LeaveType.objects.filter(is_active=True, is_paid=True):
            count += int(allocate_one(emp, kind, day, actor)[1])
    return count
