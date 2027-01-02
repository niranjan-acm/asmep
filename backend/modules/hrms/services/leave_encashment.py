from decimal import Decimal
from uuid import UUID

from django.db import transaction

from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.events.publisher import publish
from modules.hrms.access import can_act_for, can_review_leave, is_hr
from modules.hrms.models import FinalSettlement, LeaveBalance, LeaveEncashment, SettlementPayment
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.leave_ledger import post
from modules.hrms.services.leave_policy import HALF, ZERO, audit, lock_company, period_for, rule_for


def _check_settlement(*, employee_id: UUID) -> None:
    settlements = FinalSettlement.objects.filter(case__employee_id=employee_id).exclude(status="superseded")
    payments = SettlementPayment.objects.filter(settlement__in=settlements).exclude(status="voided")
    if settlements.filter(status__in=("partial", "closed")).exists() or payments.exists():
        raise DomainError("Final settlement payment has started or settlement is closed.")


@transaction.atomic
def request_cash(*, actor, employee, leave_type, days, reason, confirmed):
    if not can_act_for(actor, employee):
        raise PermissionDeniedError("Outside employee scope.")
    lock_company(employee.company)
    if confirmed:
        _check_settlement(employee_id=employee.pk)
    day = today(employee.company)
    rule = rule_for(employee, leave_type, day)
    if not rule or days <= 0 or days % HALF or not leave_type.is_paid or not leave_type.is_active:
        raise DomainError("Choose an eligible paid leave type and positive half-day units.")
    rate = Decimal(rule.rules["rate"])
    period = period_for(employee.company, day)
    if not period:
        raise DomainError("Open the current leave period before requesting encashment.")
    balance = (
        LeaveBalance.objects.select_for_update()
        .filter(employee=employee, leave_type=leave_type, year=period.start.year if period else day.year)
        .first()
    )
    if not balance:
        raise DomainError("Allocate the balance before encashment.")
    used = sum(x.days for x in LeaveEncashment.objects.filter(balance=balance).exclude(status="rejected"))
    if (
        rate <= 0
        or used + days > Decimal(rule.rules["cash_limit"])
        or balance.available - days < Decimal(rule.rules["retain"])
    ):
        raise DomainError("Check rate, encashment limit and minimum retained balance.")
    amount = (rate * days).quantize(Decimal("0.01"))
    if confirmed:
        obj = LeaveEncashment.objects.create(
            employee=employee, balance=balance, days=days, reason=reason, rate=rate, amount=amount
        )
        post(balance=balance, actor=actor, key=f"cash:{obj.pk}", kind="reserve_cash", reserve=days)
        audit(obj, actor, "request")
    return {"amount": amount, "rate": rate, "submitted": confirmed}


@transaction.atomic
def decide_cash(*, actor, cash, approve, note):
    lock_company(cash.employee.company)
    item = LeaveEncashment.objects.select_for_update().get(pk=cash.pk)
    if item.status not in ("pending", "reviewed") or not can_review_leave(actor, item.employee, "approver"):
        raise PermissionDeniedError("Cannot review this request.")
    if item.status == "reviewed" and not is_hr(actor):
        raise PermissionDeniedError("HR approval required.")
    if approve:
        _check_settlement(employee_id=item.employee_id)
    from zoneinfo import ZoneInfo

    period_for(item.employee.company, item.created_at.astimezone(ZoneInfo(item.employee.company.timezone)).date())
    item.status = ("approved" if is_hr(actor) else "reviewed") if approve else "rejected"
    if item.status != "reviewed":
        post(
            balance=item.balance,
            actor=actor,
            key=f"cash_decide:{item.pk}",
            kind=item.status + "_cash",
            reserve=-item.days,
            use=item.days if approve else ZERO,
        )
        if approve:
            publish(
                "hrms.encashment.approved.v1",
                {"id": str(item.pk), "employee_id": str(item.employee_id), "amount": str(item.amount)},
            )
    item.note = note
    item.reviewer = actor.pk
    item.save()
    audit(item, actor, item.status)
