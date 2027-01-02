from django.db import transaction
from django.utils import timezone

from kernel.accounts.models import User, UserRole
from kernel.rbac.policy import assignments
from modules.hrms import models as m
from modules.hrms.access import exit_rights
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.employee_service import offboard_employee
from modules.hrms.services.exit_master import CODES, Context, audit, check, find, permit


@transaction.atomic
def handle(*, ctx):
    closure = find(ctx.rows(m.ExitAccessClosure).select_for_update(), ctx.data["id"])
    case = closure.case
    ctx.independent(case)
    check(case.status != "withdrawing", "Resolve the pending withdrawal before closing access.")
    check(
        closure.status == "scheduled" and closure.due <= ctx.day and case.status == "notice",
        "Closure must be scheduled and due after the last working day.",
    )
    check(case.last and case.last < ctx.day)
    for item in ctx.rows(m.NoticeAdjustment).filter(case=case, status="pending"):
        item.status = "expired"
        ctx.save(item, "expire")
    status = "terminated" if case.kind in ("termination", "absconding", "probation") else "resigned"
    employee = offboard_employee(
        actor=ctx.actor, employee=case.employee, date_of_leaving=case.last, status=status, closure=closure
    )
    if employee.user_id:
        for grant in UserRole.objects.select_for_update().filter(user_id=employee.user_id, is_active=True):
            grant.is_active = False
            grant.revoked_at = timezone.now()
            grant.save()
            audit(ctx.actor, grant, "revoke")
    closure.status, closure.completed = "completed", timezone.now()
    ctx.save(closure)
    before = case.status
    case.status = "departed"
    ctx.save(case, "depart", before)


@transaction.atomic
def run_due(*, key):
    closure = m.ExitAccessClosure.objects.get(pk=key)
    company = m.Company.objects.select_for_update().get(pk=closure.company_id)
    actor = User.objects.filter(
        pk=closure.actor, tenant_id=company.tenant_id, is_active=True, tenant__is_active=True
    ).first()
    permit(actor)
    if closure.grant:
        actor.active_assignment = assignments(actor).filter(pk=closure.grant).first()
        permit(actor.active_assignment)
    rights, manager = exit_rights(actor=actor, menu=CODES[39])
    permit(manager and "approve" in rights)
    handle(ctx=Context(actor, company, today(company), None, True, 39, "process", {"id": key}))
