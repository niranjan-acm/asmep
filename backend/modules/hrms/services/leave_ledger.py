from decimal import Decimal

from django.db import transaction

from kernel.common.exceptions import DomainError
from modules.hrms.models import Employee, LeaveBalance, LeaveTransaction, LeaveType
from modules.hrms.services.leave_policy import ZERO, audit


def entry(balance, actor, key, kind, posted, reserved, remarks=""):
    row = LeaveTransaction.objects.create(
        balance=balance,
        actor=getattr(actor, "pk", None),
        source_key=key,
        kind=kind,
        posted=posted,
        reserved=reserved,
        available=balance.available,
        remarks=remarks,
    )
    audit(row, actor, "post", kind=kind)
    return row


@transaction.atomic
def account(*, employee: Employee, kind: LeaveType, year: int, actor=None, allocation=ZERO, carry=ZERO):
    balance, created = LeaveBalance.objects.select_for_update().get_or_create(
        employee=employee, leave_type=kind, year=year, defaults={"allocated": allocation, "carried_forward": carry}
    )
    if created:
        audit(balance, actor, "create")
    if not LeaveTransaction.objects.filter(balance=balance).exists():
        entry(balance, actor, "opening", "opening", balance.available + balance.pending, balance.pending)
    return balance, created


@transaction.atomic
def post(
    *,
    balance: LeaveBalance,
    actor,
    key: str,
    kind: str,
    credit=ZERO,
    reserve=ZERO,
    use=ZERO,
    carry=ZERO,
    limit=ZERO,
    remarks="",
) -> bool:
    row = LeaveBalance.objects.select_for_update().get(pk=balance.pk)
    if LeaveTransaction.objects.filter(balance=row, source_key=key).exists():
        return False
    if not LeaveTransaction.objects.filter(balance=row).exists():
        entry(row, actor, "opening", "opening", row.available + row.pending, row.pending)
    before = row.available
    row.allocated += Decimal(credit)
    row.pending += Decimal(reserve)
    row.used += Decimal(use)
    row.carried_forward += Decimal(carry)
    if row.used < 0 or row.pending < 0 or (row.available < -limit and row.available < before):
        raise DomainError(f"Insufficient {row.leave_type.name} balance or invalid reversal.")
    if any(
        abs(v) > Decimal("9999.9") for v in (row.allocated, row.used, row.pending, row.carried_forward, row.available)
    ):
        raise DomainError("Balance outside the supported range.")
    row.save()
    audit(row, actor, kind, available=str(row.available))
    entry(row, actor, key, kind, credit + carry - use, reserve, remarks)
    return True
