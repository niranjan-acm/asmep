from modules.hrms import models as m
from modules.hrms.services.compliance_master import find, log, master, permit, require


def members(ctx):
    return ctx.rows(m.CommitteeMember).filter(
        employee__in=ctx.staff,
        employee__user__is_active=True,
        committee__active=True,
        committee__effective__lte=ctx.day,
        status="active",
        start__lte=ctx.day,
        end__gte=ctx.day,
    )


def handle(*, ctx):
    d = ctx.data
    rows = ctx.rows(m.CommitteeMember)
    if ctx.op == "propose":
        committee = master(ctx, "committee", "committee-master")
        employee = find(ctx.staff.filter(user__is_active=True), d["employee"])
        permit(employee.user_id != ctx.actor.pk)
        require(ctx.day <= d["start"] <= d["end"])
        require(not rows.filter(committee=committee, employee=employee, start=d["start"]).exists())
        item = m.CommitteeMember.objects.create(
            company=ctx.company,
            committee=committee,
            employee=employee,
            start=d["start"],
            end=d["end"],
            proposed_by=ctx.actor.pk,
            chair=d["role"] == "chair",
            status="proposed",
        )
    else:
        item = find(rows, d["id"])
        if ctx.op == "approve":
            permit(ctx.actor.pk not in (item.proposed_by, item.employee.user_id))
            require(item.status == "proposed" and item.end >= ctx.day and item.committee.active)
            require(
                not rows.filter(
                    committee=item.committee,
                    employee=item.employee,
                    status="active",
                    start__lte=item.end,
                    end__gte=item.start,
                ).exists(),
                "Overlapping appointment.",
            )
            item.status = "active"
        else:
            require(item.status in ("active", "proposed"))
            item.status = "revoked"
        item.save()
    log(ctx, item)
