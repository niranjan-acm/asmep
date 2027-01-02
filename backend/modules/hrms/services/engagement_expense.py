from django.db import transaction

from modules.hrms import models as m
from modules.hrms.services.engagement_budget import active_line, exposure
from modules.hrms.services.engagement_calculation import month_at
from modules.hrms.services.engagement_document import attach, document
from modules.hrms.services.engagement_master import check, find, permit


def expense_events(ctx):
    rows = ctx.rows(m.EngagementEvent).filter(status__in=["approved", "published"])
    return rows if ctx.manager else rows.filter(organizer=ctx.me)


def expenses(ctx):
    rows = ctx.rows(m.EngagementExpense)
    return rows if ctx.manager else rows.filter(author=ctx.actor.pk)


@transaction.atomic
def handle(*, ctx):
    d, op = ctx.data, ctx.op
    if op == "submit":
        event = find(expense_events(ctx), d["event"])
        budget = event.line.budget
        check(budget.start <= d["incurred"] < month_at(budget.start, 12))
        check(max(d["incurred"], d["billed"]) <= ctx.day and d["amount"] > 0, "Check dates and amount.")
        rows = ctx.rows(m.EngagementExpense)
        check(not rows.filter(code__iexact=d["code"]).exists(), "Duplicate expense code.")
        check(not rows.filter(vendor__iexact=d["vendor"], invoice__iexact=d["invoice"]).exists(), "Duplicate invoice.")
        bill = ctx.save(
            m.EngagementExpense(
                company=ctx.company,
                event=event,
                category=ctx.master(m.EngagementExpenseCategory, "expense_category"),
                author=ctx.actor.pk,
                status="submitted",
                **ctx.pick("vendor invoice code incurred billed amount note"),
            )
        )
        attach(ctx, bill)
        return
    bill = find(expenses(ctx), d["id"])
    if op == "download":
        return document(ctx, bill)
    permit(bill.author != ctx.actor.pk)
    if op == "pay":
        check(bill.status == "approved" and max(bill.incurred, bill.billed) <= d["paid"] <= ctx.day)
        check(
            not ctx.rows(m.EngagementExpense).filter(payment__iexact=d["payment"]).exists(), "Payment already recorded."
        )
        bill.status, bill.payment, bill.paid = "paid", d["payment"], d["paid"]
    else:
        check(bill.status == "submitted")
        if op == "reject":
            bill.status = "rejected"
        else:
            check(0 < d["approved"] <= bill.amount, "Check approved amount.")
            bill.status, bill.approved = "approved", d["approved"]
            line = active_line(ctx, bill.event.line)
            check(line, "No active budget.")
            ctx.save(bill)
            check(exposure(ctx, line) <= line.amount, "Insufficient budget.")
            return
    ctx.save(bill)
