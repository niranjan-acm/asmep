from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.events.publisher import publish
from modules.hrms.access import can_act_for, is_hr
from modules.hrms.models import Employee, LeaveApplicationDay, LeaveRequest
from modules.hrms.services.attendance_period import ensure_open
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.calendar import working_days
from modules.hrms.services.leave_allocation import allocate_balances as allocate_balances
from modules.hrms.services.leave_allocation import allocate_one
from modules.hrms.services.leave_approval import history, review, settle
from modules.hrms.services.leave_attachment import store
from modules.hrms.services.leave_calculation import calculate
from modules.hrms.services.leave_ledger import post
from modules.hrms.services.leave_policy import audit, lock_company
from modules.hrms.services.leave_reconciliation import reconcile

HALF = Decimal("0.5")


def count_leave_days(employee: Employee, start, end, is_half_day: bool) -> Decimal:
    days = working_days(employee.company, start, end)
    if is_half_day and start != end:
        raise DomainError("A half-day leave must be a single day.")
    if not days:
        raise DomainError("The selected dates contain no working days (weekly off / holiday).")
    return HALF if is_half_day else Decimal(len(days)).quantize(Decimal("0.1"))


@transaction.atomic
def apply_leave(
    *,
    actor,
    employee,
    leave_type,
    start_date,
    end_date,
    is_half_day=False,
    reason="",
    part="full",
    contact="",
    handover="",
    upload=None,
) -> LeaveRequest:
    if is_half_day and part == "full":
        part = "am"
    plan = calculate(
        actor=actor, employee=employee, leave_type=leave_type, start_date=start_date, end_date=end_date, part=part
    )
    if plan["document"] and not upload:
        raise DomainError("Policy requires a supporting PDF.")
    req = LeaveRequest.objects.create(
        employee=employee,
        leave_type=leave_type,
        start_date=start_date,
        end_date=end_date,
        days=plan["days"],
        part=part,
        is_half_day=part != "full",
        reason=reason,
        contact=contact,
        handover=handover,
        stages=plan["stages"],
        paid=leave_type.is_paid,
    )
    if upload:
        store(actor=actor, request=req, upload=upload)
    for period, dates, amount in plan["groups"]:
        balance = None
        if leave_type.is_paid:
            balance, _ = allocate_one(employee, leave_type, dates[0], actor)
            if not balance:
                raise DomainError("No matching leave entitlement.")
            post(
                balance=balance,
                actor=actor,
                key=f"reserve:{req.pk}",
                kind="reserve",
                reserve=amount,
                limit=plan["limit"],
            )
        for day in dates:
            item = LeaveApplicationDay.objects.create(
                request=req,
                date=day,
                part=part,
                days=plan["each"],
                balance=balance,
                policy=plan["rule"].policy if plan["rule"] else None,
                period=period,
            )
            audit(item, actor, "allocate_day")
    audit(req, actor, "apply", employee=str(employee.pk), days=str(req.days), type=leave_type.code)
    history(req, actor, "apply")
    publish(
        "hrms.leave.requested.v1",
        {"leave_request_id": str(req.pk), "employee_id": str(employee.pk), "days": str(req.days)},
    )
    return req


def locked_request(request):
    lock_company(request.employee.company)
    return (
        LeaveRequest.objects.select_for_update()
        .select_related("employee", "employee__company", "leave_type")
        .get(pk=request.pk)
    )


@transaction.atomic
def decide_leave(*, actor, leave_request, approve: bool, note: str = "") -> LeaveRequest:
    req = locked_request(leave_request)
    ensure_open(req.employee, req.start_date, req.end_date)
    event = "approve" if approve else "reject"
    if not review(req, actor, event, note):
        return req
    items = settle(req, actor, event)
    req.status = "approved" if approve else "rejected"
    req.decided_by, req.decided_at, req.decision_note = actor, timezone.now(), note
    req.save()
    if approve:
        reconcile(req, actor, items)
    audit(req, actor, event)
    publish(f"hrms.leave.{req.status}.v1", {"leave_request_id": str(req.pk), "employee_id": str(req.employee_id)})
    return req


@transaction.atomic
def cancel_leave(*, actor, leave_request) -> LeaveRequest:
    req = locked_request(leave_request)
    if not can_act_for(actor, req.employee):
        raise PermissionDeniedError("You cannot cancel someone else's leave.")
    if req.status not in ("pending", "approved"):
        raise DomainError("This request cannot be cancelled.")
    approved = req.status == "approved"
    if approved:
        ensure_open(req.employee, req.start_date, req.end_date)
        if not is_hr(actor) and req.start_date <= today(req.employee.company):
            raise DomainError("Only HR can cancel leave that has started.")
    items = settle(req, actor, "reverse" if approved else "withdraw")
    if approved:
        reconcile(req, actor, items, reverse=True)
    req.status = "cancelled"
    req.returned = False
    req.save()
    audit(req, actor, "cancel")
    history(req, actor, "cancel")
    publish("hrms.leave.cancelled.v1", {"leave_request_id": str(req.pk), "employee_id": str(req.employee_id)})
    return req


@transaction.atomic
def execute(*, actor, op: str, payload: dict):
    from modules.hrms import models as m
    from modules.hrms.access import can_decide_for, get_employee, scope_team
    from modules.hrms.services import (
        leave_adjustment,
        leave_allocation,
        leave_attachment,
        leave_closing,
        leave_comp_off,
        leave_encashment,
        leave_import,
        leave_policy,
    )

    if op in ("preview", "claim", "cash"):
        emp = get_employee(actor)
        if not emp or emp.profile_status != "active" or emp.status not in ("active", "probation", "on_notice"):
            raise DomainError("An active employee profile is required.")
        if op == "preview":
            plan = calculate(actor=actor, employee=emp, **payload)
            return {
                "days": plan["days"],
                "document": plan["document"],
                "stages": plan["stages"],
                "dates": [day for _, days, _ in plan["groups"] for day in days],
            }
        if op == "cash":
            return leave_encashment.request_cash(actor=actor, employee=emp, **payload)
        leave_comp_off.claim(actor=actor, employee=emp, **payload)
    elif op in ("return", "resubmit", "evidence"):
        req = scope_team(actor, LeaveRequest.objects.all(), right="leave.approve").filter(pk=payload["id"]).first()
        if not req:
            raise PermissionDeniedError("Leave request unavailable.")
        req = locked_request(req)
        if op == "evidence":
            if not can_act_for(actor, req.employee) and not can_decide_for(actor, req.employee, right="leave.approve"):
                raise PermissionDeniedError("Evidence unavailable.")
            return leave_attachment.read(actor=actor, request=req)
        ensure_open(req.employee, req.start_date, req.end_date)
        review(req, actor, op, payload["note"])
    elif op in ("review_claim", "review_cash"):
        model = m.CompOffRequest if op == "review_claim" else m.LeaveEncashment
        item = scope_team(actor, model.objects.all(), right="leave.approve").filter(pk=payload.pop("id")).first()
        if not item:
            raise PermissionDeniedError("Request unavailable.")
        if op == "review_claim":
            leave_comp_off.decide_claim(actor=actor, claim=item, **payload)
        else:
            leave_encashment.decide_cash(actor=actor, cash=item, **payload)
    else:
        leave_policy.require_hr(actor)
        if op == "period":
            leave_policy.create_period(actor=actor, **payload)
        elif op == "policy":
            leave_policy.activate(actor=actor, **payload)
        elif op == "allocate":
            return {"processed": leave_allocation.allocate(actor=actor, **payload)}
        elif op in ("el", "adjust"):
            leave_adjustment.adjust(actor=actor, kind=op, **payload)
        elif op == "import":
            return {"processed": leave_import.import_sheet(actor=actor, **payload)}
        elif op == "expire":
            return {"processed": leave_comp_off.expire(actor=actor, **payload)}
        elif op == "close":
            return leave_closing.close(actor=actor, **payload)
        else:
            raise DomainError("Invalid operation.")
    return {"saved": True}


def cancel_pending_for(employee: Employee, *, actor) -> int:
    """Used when offboarding: release all pending requests."""
    count = 0
    for req in LeaveRequest.objects.filter(employee=employee, status=LeaveRequest.Status.PENDING):
        cancel_leave(actor=actor, leave_request=req)
        count += 1
    return count
