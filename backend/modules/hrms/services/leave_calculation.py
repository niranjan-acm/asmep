from collections import defaultdict
from datetime import date
from decimal import Decimal

from kernel.common.exceptions import DomainError, PermissionDeniedError
from modules.hrms.access import can_act_for
from modules.hrms.models import CompOffRequest, LeaveBalance, LeavePeriod, LeavePolicy, LeaveRequest
from modules.hrms.services.attendance_period import ensure_open
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.calendar import daterange, working_days
from modules.hrms.services.leave_allocation import prorate
from modules.hrms.services.leave_policy import HALF, ZERO, rule_for


def calculate(*, actor, employee, leave_type, start_date: date, end_date: date, part="full", **kwargs):
    if not can_act_for(actor, employee) or leave_type.tenant_id != employee.tenant_id:
        raise PermissionDeniedError("Leave is outside your scope.")
    if (
        employee.is_deleted
        or employee.profile_status != "active"
        or employee.status not in ("active", "probation", "on_notice")
    ):
        raise DomainError("Employee must be active.")
    if (
        not leave_type.is_active
        or not 0 <= (end_date - start_date).days <= 365
        or start_date.year < 2000
        or end_date.year > 2100
    ):
        raise DomainError("Select an active leave type and up to 366 days.")
    if part not in ("full", "am", "pm") or (
        part != "full" and (start_date != end_date or not leave_type.allow_half_day)
    ):
        raise DomainError("Select a valid half day on a single date.")
    ensure_open(employee, start_date, end_date)
    overlaps = LeaveRequest.objects.filter(
        employee=employee, status__in=["pending", "approved"], start_date__lte=end_date, end_date__gte=start_date
    )
    if part != "full":
        overlaps = overlaps.exclude(part="pm" if part == "am" else "am")
    if overlaps.exists():
        raise DomainError("Leave overlaps another request.")
    rule = rule_for(employee, leave_type, start_date)
    if LeavePolicy.objects.filter(
        company=employee.company, leave_type=leave_type, effective__gt=start_date, effective__lte=end_date
    ).exists():
        raise DomainError("Split the request at the policy change.")
    rules = rule.rules if rule else {}
    if (
        rules.get("comp_minutes")
        and CompOffRequest.objects.filter(
            employee=employee, balance__leave_type=leave_type, status="approved", expiry__lt=today(employee.company)
        ).exists()
    ):
        raise DomainError("Ask HR to process expired comp-off credits before applying.")
    dates = working_days(employee.company, start_date, end_date)
    if not dates:
        raise DomainError("Select at least one working day.")
    if rules.get("sandwich"):
        dates = list(daterange(dates[0], dates[-1]))
    if rules.get("count_off"):
        dates = list(daterange(start_date, end_date))
    each = HALF if part != "full" else Decimal("1.0")
    total = each * len(dates)
    if rule:
        delta = (start_date - today(employee.company)).days
        if delta < -rules["backdate"] or (delta >= 0 and delta < rules["notice"]):
            raise DomainError("Outside the policy notice or backdate window.")
        if not Decimal(rules["minimum"]) <= total <= Decimal(rules["maximum"]):
            raise DomainError("Duration outside policy limits.")
        if employee.status == "probation" and not rules["probation"]:
            raise DomainError("Not eligible during probation.")
        if part != "full" and not rules["half_day"]:
            raise DomainError("Half days are disabled for this policy.")
    grouped = defaultdict(list)
    periods = list(LeavePeriod.objects.filter(company=employee.company, start__lte=end_date, end__gte=start_date))
    if (
        not periods
        and LeavePeriod.objects.filter(
            company=employee.company, start__year__in=[start_date.year, end_date.year]
        ).exists()
    ):
        raise DomainError("No open period covers these dates.")
    for day in dates:
        period = next((p for p in periods if p.start <= day <= p.end), None)
        if (period and period.closed) or (not period and (periods or rule)):
            raise DomainError("Every charged date needs an open period.")
        grouped[period].append(day)
    allocations = []
    limit = Decimal(rules.get("negative", 0))
    for period, selected in grouped.items():
        for year in sorted({period.start.year if period else d.year for d in selected}):
            days = [d for d in selected if period or d.year == year]
            quantity = each * len(days)
            if leave_type.is_paid:
                existing = LeaveBalance.objects.filter(employee=employee, leave_type=leave_type, year=year).first()
                available = leave_type.annual_quota
                if rule:
                    available = rule.quota if rule.frequency == "annual" else ZERO
                    if rules["prorate"]:
                        available = prorate(available, period.start, period.end, employee.date_of_joining)
                if existing:
                    available = existing.available
                elif (
                    not rule
                    and not period
                    and leave_type.carry_forward
                    and not LeavePeriod.objects.filter(company=employee.company, start__year=year - 1).exists()
                ):
                    previous = LeaveBalance.objects.filter(
                        employee=employee, leave_type=leave_type, year=year - 1
                    ).first()
                    if previous:
                        available += min(max(previous.available, ZERO), leave_type.max_carry_forward)
                if available + limit < quantity:
                    raise DomainError(
                        f"Insufficient {leave_type.name} balance: {available} available, {quantity} requested."
                    )
            allocations.append((period, days, quantity))
    return {
        "days": total,
        "each": each,
        "groups": allocations,
        "limit": limit,
        "rule": rule,
        "stages": rule.stages if rule else ["approver"],
        "document": bool(rule and rules["document_after"] and total >= rules["document_after"]),
    }
