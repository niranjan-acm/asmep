from django.db import transaction

from kernel.common.exceptions import DomainError
from modules.hrms.models import LeaveAdjustment
from modules.hrms.services.leave_ledger import account, post
from modules.hrms.services.leave_policy import HALF, audit, lock_company, period_for, require_hr


@transaction.atomic
def adjust(*, actor, employee, leave_type, day, days, reason, reference, kind="adjust"):
    require_hr(actor)
    lock_company(employee.company)
    period = period_for(employee.company, day)
    if not leave_type.is_active or employee.is_deleted or employee.profile_status != "active":
        raise DomainError("Select an active employee and leave type.")
    if not leave_type.is_paid or not days or days % HALF or employee.user_id == actor.pk:
        raise DomainError("Adjust another employee's paid balance in half-day units.")
    if kind == "el" and (leave_type.code.upper() != "EL" or days >= 0):
        raise DomainError("Choose EL and enter a negative deduction.")
    balance, _ = account(
        employee=employee, kind=leave_type, year=period.start.year if period else day.year, actor=actor
    )
    if LeaveAdjustment.objects.filter(balance=balance, reference=reference).exists():
        raise DomainError("Adjustment reference already posted.")
    item = LeaveAdjustment.objects.create(
        balance=balance, days=days, actor=actor.pk, reason=reason, reference=reference
    )
    audit(item, actor, kind)
    post(balance=balance, actor=actor, key=f"adjust:{reference}", kind=kind, credit=days, remarks=reason)
