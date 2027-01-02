from datetime import timedelta
from decimal import Decimal

from django.db import transaction

from kernel.common.exceptions import DomainError
from modules.hrms.models import CompOffRequest, LeaveBalance, LeavePeriod, LeavePeriodProcessing, LeaveRequest
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.leave_ledger import post
from modules.hrms.services.leave_policy import ZERO, audit, lock_company, require_hr, rule_for


@transaction.atomic
def close(*, actor, period, confirmed):
    require_hr(actor)
    company = period.company
    lock_company(company)
    period = LeavePeriod.objects.select_for_update().get(pk=period.pk)
    following = LeavePeriod.objects.filter(company=company, start=period.end + timedelta(days=1), closed=False).first()
    if period.closed or period.end >= today(company) or not following:
        raise DomainError("Choose a completed open period and create its successor first.")
    if LeavePeriod.objects.filter(company=company, end__lt=period.start, closed=False).exists():
        raise DomainError("Close earlier periods first.")
    if LeaveRequest.objects.filter(
        employee__company=company, start_date__lte=period.end, end_date__gte=period.start, status="pending"
    ).exists():
        raise DomainError("Resolve pending applications first.")
    if CompOffRequest.objects.filter(
        employee__company=company, worked__range=(period.start, period.end), status__in=["pending", "reviewed"]
    ).exists():
        raise DomainError("Resolve comp-off claims first.")
    if following.start.year == period.start.year:
        raise DomainError("Separate opening years are required.")
    balances = LeaveBalance.objects.select_for_update().filter(employee__company=company, year=period.start.year)
    summary = {"accounts": 0, "carry": ZERO, "lapse": ZERO}
    for balance in balances:
        if balance.pending or balance.available < 0:
            raise DomainError("Resolve pending or negative balances before closing.")
        kind = balance.leave_type
        rule = rule_for(balance.employee, kind, period.end, strict=False)
        cap = Decimal(rule.rules["carry"]) if rule else kind.max_carry_forward if kind.carry_forward else ZERO
        carry = max(ZERO, min(cap, balance.available))
        if (
            carry
            and LeaveBalance.objects.filter(
                employee=balance.employee, leave_type=kind, year=following.start.year, carried_forward__gt=0
            ).exists()
        ):
            raise DomainError("Reconcile previously carried balances before closing.")
        lapse = balance.available - carry
        summary["accounts"] += 1
        summary["carry"] += carry
        summary["lapse"] += lapse
        if not confirmed:
            continue
        if carry:
            from modules.hrms.services.leave_allocation import allocate_one

            target, _ = allocate_one(balance.employee, kind, following.start, actor)
            if not target or target.carried_forward:
                raise DomainError("Review next-period eligibility or existing carry-forward.")
            post(balance=target, actor=actor, key=f"carry:{period.pk}", kind="carry_in", carry=carry)
            post(balance=balance, actor=actor, key=f"transfer:{period.pk}", kind="carry_out", credit=-carry)
        if lapse:
            post(balance=balance, actor=actor, key=f"lapse:{period.pk}", kind="lapse", credit=-lapse)
    if confirmed:
        period.closed = True
        period.save()
        audit(period, actor, "close")
        result = LeavePeriodProcessing.objects.create(
            period=period,
            kind="close",
            reference="final",
            actor=actor.pk,
            summary={k: str(v) for k, v in summary.items()},
        )
        audit(result, actor, "close")
    return summary
