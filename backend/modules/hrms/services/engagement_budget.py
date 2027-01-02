from uuid import uuid4

from django.db import transaction
from django.utils import timezone

from modules.hrms import models as m
from modules.hrms.services.engagement_calculation import cost, money, month_at, percent, total
from modules.hrms.services.engagement_master import check, find, permit


def lines(ctx, budget):
    return ctx.rows(m.EngagementBudgetLine).filter(budget=budget)


def allocations(ctx, line):
    return ctx.rows(m.EngagementBudgetPhasing).filter(line=line).order_by("month")


def active_line(ctx, line):
    return (
        ctx.rows(m.EngagementBudgetLine)
        .filter(
            key=line.key,
            budget__root=line.budget.root,
            budget__status="active",
        )
        .first()
    )


def exposure(ctx, line):
    events = ctx.rows(m.EngagementEvent).filter(line__key=line.key).exclude(status="cancelled")
    amount = 0
    for event in events:
        expenses = ctx.rows(m.EngagementExpense).filter(event=event, status__in=["approved", "paid"])
        spent = sum(e.approved for e in expenses)
        amount += spent if event.status in ("closed", "draft") else max(spent, event.estimate)
    return amount


def verify(ctx, budget):
    rows = lines(ctx, budget)
    check(
        rows.exists() and sum(line.amount for line in rows) == budget.base,
        "Budget lines must equal the base budget before contingency.",
    )
    for row in rows:
        months = list(allocations(ctx, row))
        check(
            len(months) == 12 and sum(month.amount for month in months) == row.amount,
            "Allocate each budget line across all twelve months.",
        )
        check(exposure(ctx, row) <= row.amount, "Existing commitments exceed the revised line.")
    check(budget.policy.active and budget.policy.effective <= ctx.day)
    check(not budget.policy.ceiling or total(budget) <= budget.policy.ceiling, "Budget exceeds policy ceiling.")


def assumptions(ctx, budget):
    d = ctx.data
    budget.headcount, budget.payroll = d["headcount"], d["payroll"]
    check(budget.headcount > 0)
    budget.rate, budget.reserve = d["rate"], d["reserve"]
    budget.base = percent(budget.payroll, budget.rate) if budget.rate else d["base"]
    check(budget.base > 0 and total(budget) > 0)
    if budget._state.adding:
        return
    for line in lines(ctx, budget):
        line.amount = cost(budget, line.basis, line.price, line.quantity, line.frequency)
        ctx.save(line, "reprice")


def revision(ctx, old):
    check(old.status == "active")
    check(
        not ctx.rows(m.EngagementBudget).filter(root=old.root, status__in=["draft", "submitted", "reviewed"]).exists()
    )
    version = ctx.rows(m.EngagementBudget).filter(root=old.root).count() + 1
    new = ctx.save(
        m.EngagementBudget(
            company=ctx.company,
            root=old.root,
            version=version,
            author=ctx.actor.pk,
            code=old.code,
            policy=old.policy,
            start=old.start,
            headcount=old.headcount,
            payroll=old.payroll,
            rate=old.rate,
            reserve=old.reserve,
            base=old.base,
            status="draft",
        )
    )
    for line in lines(ctx, old):
        copied = ctx.save(
            m.EngagementBudgetLine(
                company=ctx.company,
                budget=new,
                category=line.category,
                key=line.key,
                title=line.title,
                basis=line.basis,
                quantity=line.quantity,
                price=line.price,
                frequency=line.frequency,
                amount=line.amount,
                note=line.note,
            )
        )
        for month in allocations(ctx, line):
            ctx.save(
                m.EngagementBudgetPhasing(company=ctx.company, line=copied, month=month.month, amount=month.amount)
            )


def allocate(ctx):
    d = ctx.data
    line = find(ctx.rows(m.EngagementBudgetLine).filter(budget__status="draft"), d["id"])
    permit(line.budget.author == ctx.actor.pk)
    if ctx.op == "change":
        line.quantity, line.price, line.frequency = d["quantity"], d["price"], d["frequency"]
        line.amount = cost(line.budget, line.basis, line.price, line.quantity, line.frequency)
        ctx.save(line)
        return
    amounts = [money(x) for x in d["months"].split(",")]
    check(len(amounts) == 12 and sum(amounts) == line.amount, "Twelve monthly amounts must equal the line total.")
    for i, amount in enumerate(amounts):
        day = month_at(line.budget.start, i)
        row = allocations(ctx, line).filter(month=day).first() or m.EngagementBudgetPhasing(
            company=ctx.company,
            line=line,
            month=day,
        )
        row.amount = amount
        ctx.save(row)


@transaction.atomic
def handle(*, ctx):
    d, op = ctx.data, ctx.op
    rows = ctx.rows(m.EngagementBudget)
    if ctx.index == 7:
        return allocate(ctx)
    if op == "create":
        policy = ctx.master(m.EngagementPolicy, "policy")
        start = d["start"]
        check(start.day == 1 and start.month == policy.month, "Choose the first day of the policy financial year.")
        check(
            not rows.exclude(status="rejected")
            .filter(
                start__gte=month_at(start, -11),
                start__lt=month_at(start, 12),
            )
            .exists(),
            "Overlapping budget year.",
        )
        check(not rows.filter(code__iexact=d["code"]).exists(), "Choose a unique budget code.")
        row = m.EngagementBudget(
            company=ctx.company,
            author=ctx.actor.pk,
            status="draft",
            policy=policy,
            start=start,
            root=uuid4(),
            version=1,
            code=d["code"],
        )
        assumptions(ctx, row)
    else:
        row = find(rows, d["id"])
        if op == "revise":
            return revision(ctx, row)
        if op in ("line", "submit", "adjust"):
            permit(row.author == ctx.actor.pk)
            check(row.status == "draft")
            if op == "line":
                amount = cost(row, **ctx.pick("basis price quantity frequency"))
                ctx.save(
                    m.EngagementBudgetLine(
                        company=ctx.company,
                        budget=row,
                        key=uuid4(),
                        category=ctx.master(m.EngagementCategory, "category"),
                        amount=amount,
                        **ctx.pick("title basis quantity price frequency note"),
                    )
                )
                return
            if op == "submit":
                verify(ctx, row)
                row.status = "submitted"
            else:
                assumptions(ctx, row)
        elif op == "close":
            check(row.status == "active" and ctx.day >= month_at(row.start, 12))
            check(not rows.filter(root=row.root, status__in=["draft", "submitted", "reviewed"]).exists())
            check(
                not ctx.rows(m.EngagementEvent)
                .filter(line__budget__root=row.root)
                .exclude(status__in=["closed", "cancelled"])
                .exists(),
                "Close outstanding events first.",
            )
            row.status = "closed"
        else:
            permit(row.author != ctx.actor.pk)
            check(row.status in ("submitted", "reviewed"))
            if op == "approve":
                check(row.status == "reviewed")
                verify(ctx, row)
                for old in rows.filter(root=row.root, status="active"):
                    old.status = "superseded"
                    ctx.save(old, "supersede")
                row.status, row.approver, row.approved_at = "active", ctx.actor.pk, timezone.now()
            elif op == "review":
                check(row.status == "submitted")
                row.status = "reviewed"
            else:
                row.status = "draft" if op == "return" else "rejected"
    ctx.save(row)
