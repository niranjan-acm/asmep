from collections import defaultdict

from kernel.common.exceptions import DomainError, PermissionDeniedError
from modules.hrms.access import can_act_for, can_review_leave
from modules.hrms.models import LeaveApplicationDay, LeaveApprovalHistory, LeaveBalance
from modules.hrms.services.leave_ledger import post
from modules.hrms.services.leave_policy import ZERO, audit, period_for


def history(req, actor, action, note=""):
    stages = req.stages or ["approver"]
    obj = LeaveApprovalHistory.objects.create(
        request=req, actor=actor.pk, stage=stages[req.level], action=action, note=note
    )
    audit(obj, actor, action)


def review(req, actor, action, note) -> bool:
    if req.status != "pending":
        raise DomainError("Only pending requests can be reviewed.")
    if action == "resubmit":
        if not req.returned or not can_act_for(actor, req.employee) or not note.strip():
            raise DomainError("Submit a corrected reason on a returned request.")
        req.returned = False
        req.reason = note
        req.level = 0
        req.decision_note = ""
    else:
        if req.returned:
            raise DomainError("Waiting for employee correction.")
        stages = req.stages or ["approver"]
        if not can_review_leave(actor, req.employee, stages[req.level]):
            raise PermissionDeniedError("This approval stage is outside your scope.")
        if action == "return":
            if not note.strip():
                raise DomainError("Give correction instructions.")
            req.returned = True
            req.decision_note = note
        if action == "approve":
            earlier = LeaveApprovalHistory.objects.filter(request=req, action="approve", actor=actor.pk)
            reset = LeaveApprovalHistory.objects.filter(request=req, action="resubmit").order_by("-created_at").first()
            if reset:
                earlier = earlier.filter(created_at__gt=reset.created_at)
            if earlier.exists():
                raise DomainError("A different approver is required.")
    history(req, actor, action, note)
    if action == "reject" or (action == "approve" and req.level + 1 == len(req.stages or ["approver"])):
        return True
    if action == "approve":
        req.level += 1
    req.save()
    audit(req, actor, action)
    return False


def settle(req, actor, event):
    items = list(LeaveApplicationDay.objects.filter(request=req).select_related("period", "balance"))
    if any(item.period and item.period.closed for item in items):
        raise DomainError("Leave period is closed.")
    if not items or any(not item.period_id for item in items):
        period_for(req.employee.company, req.start_date)
        period_for(req.employee.company, req.end_date)
    if not (req.paid if req.paid is not None else req.leave_type.is_paid):
        return items
    totals = defaultdict(lambda: ZERO)
    for item in items:
        totals[item.balance] += item.days
    if not items:
        balance = LeaveBalance.objects.filter(
            employee=req.employee, leave_type=req.leave_type, year=req.start_date.year
        ).first()
        if balance is None:
            raise DomainError("Reconcile missing historical balance first.")
        totals[balance] = req.days
    for balance, days in totals.items():
        post(
            balance=balance,
            actor=actor,
            key=f"{event}:{req.pk}",
            kind=event,
            reserve=ZERO if event == "reverse" else -days,
            use=days if event == "approve" else -days if event == "reverse" else ZERO,
        )
    return items
