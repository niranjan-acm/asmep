from datetime import timedelta

from django.db import transaction

from kernel.common.exceptions import DomainError, PermissionDeniedError
from modules.hrms.access import can_act_for, can_review_leave, is_hr
from modules.hrms.models import Attendance, CompOffRequest
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.calendar import working_days
from modules.hrms.services.leave_allocation import allocate_one
from modules.hrms.services.leave_ledger import post
from modules.hrms.services.leave_policy import HALF, audit, lock_company, period_for, require_hr, rule_for


@transaction.atomic
def claim(*, actor, employee, leave_type, day, reason):
    if not can_act_for(actor, employee):
        raise PermissionDeniedError("Outside employee scope.")
    lock_company(employee.company)
    rule = rule_for(employee, leave_type, day)
    if not rule or not rule.rules["comp_minutes"] or not leave_type.is_paid or not leave_type.is_active:
        raise DomainError("Activate a comp-off rule first.")
    if day < employee.date_of_joining or day >= today(employee.company) or working_days(employee.company, day, day):
        raise DomainError("Select a completed holiday or weekly off.")
    if CompOffRequest.objects.filter(employee=employee, worked=day).exists():
        raise DomainError("Already claimed for this day.")
    row = Attendance.objects.filter(employee=employee, date=day, check_out__isnull=False).first()
    if not row or row.work_minutes < rule.rules["comp_minutes"] or row.approved_overtime:
        raise DomainError("Check attendance hours and overtime.")
    balance, _ = allocate_one(employee, leave_type, day, actor)
    expiry = day + timedelta(days=rule.rules["expiry"]) if rule.rules["expiry"] else None
    if expiry and expiry < today(employee.company):
        raise DomainError("The claim window has expired.")
    obj = CompOffRequest.objects.create(
        employee=employee,
        balance=balance,
        days=HALF if rule.rules["half_comp"] else 1,
        worked=day,
        expiry=expiry,
        reason=reason,
    )
    audit(obj, actor, "claim")


@transaction.atomic
def decide_claim(*, actor, claim, approve, note):
    lock_company(claim.employee.company)
    item = CompOffRequest.objects.select_for_update().get(pk=claim.pk)
    if item.status not in ("pending", "reviewed") or not can_review_leave(actor, item.employee, "approver"):
        raise PermissionDeniedError("Cannot review this claim.")
    if item.status == "reviewed" and not is_hr(actor):
        raise PermissionDeniedError("HR approval required.")
    item.status = ("approved" if is_hr(actor) else "reviewed") if approve else "rejected"
    if item.status == "approved":
        period_for(item.employee.company, item.worked)
        if item.expiry and item.expiry < today(item.employee.company):
            raise DomainError("This claim expired.")
        rule = rule_for(item.employee, item.balance.leave_type, item.worked)
        if (
            not rule
            or not Attendance.objects.filter(
                employee=item.employee,
                date=item.worked,
                check_out__isnull=False,
                work_minutes__gte=rule.rules["comp_minutes"],
            ).exists()
        ):
            raise DomainError("Attendance no longer supports this claim.")
        if Attendance.objects.filter(employee=item.employee, date=item.worked, approved_overtime__gt=0).exists():
            raise DomainError("Overtime already approved.")
        post(balance=item.balance, actor=actor, key=f"claim:{item.pk}", kind="comp_off", credit=item.days)
    item.note = note
    item.reviewer = actor.pk
    item.save()
    audit(item, actor, item.status)


@transaction.atomic
def expire(*, actor, company):
    require_hr(actor)
    lock_company(company)
    count = 0
    for item in CompOffRequest.objects.filter(
        employee__company=company, status="approved", expiry__lt=today(company)
    ).order_by("worked"):
        period = period_for(company, item.worked, writable=False)
        if period and period.closed:
            continue
        balance = item.balance
        if balance.pending:
            raise DomainError("Resolve pending comp-off reservations first.")
        # Consume oldest credits first. Previously expired portions never consume usage.
        older = CompOffRequest.objects.filter(
            balance=balance, worked__lt=item.worked, status__in=["approved", "expired"]
        )
        prior = sum(x.days - x.expired for x in older)
        unused = max(0, item.days - max(0, balance.used - prior))
        item.expired = min(unused, max(0, balance.available))
        if item.expired:
            post(balance=balance, actor=actor, key=f"expire:{item.pk}", kind="expiry", credit=-item.expired)
        item.status = "expired"
        item.save()
        audit(item, actor, "expire")
        count += 1
    return count
