from decimal import Decimal

from django.db import transaction

from modules.hrms import models as m
from modules.hrms.services import payroll_adjustment
from modules.hrms.services.compliance_document import protect
from modules.hrms.services.exit_attachment import attach, evidence
from modules.hrms.services.exit_calculation import calculate
from modules.hrms.services.exit_master import audit, cases, check, find, permit


def settlements(ctx):
    rows = ctx.rows(m.FinalSettlement)
    if not ctx.manager:
        rows = rows.filter(case__employee=ctx.me, status__in=["approved", "partial", "closed"])
    return rows


def lines(ctx, row):
    prefixes = {29: ("salary", "deductions"), 30: ("leave:",), 31: ("gratuity",), 32: ("notice",), 33: ("loan:",)}
    return [line for line in row.snapshot["items"] if line[1].startswith(prefixes.get(ctx.index, ("",)))]


def legacy_totals(snapshot: dict) -> dict:
    """Compare pre-alignment payments without rewriting their signed snapshots."""
    items = [line for line in snapshot["items"] if not line[1].startswith("salary:")]
    for direction, title, key in (
        ("earning", "Pending salary", "salary"),
        ("recovery", "Salary deductions", "deductions"),
    ):
        total = sum(
            Decimal(amount)
            for _, source, amount, kind in snapshot["items"]
            if source.startswith("salary:") and kind == direction
        )
        if total:
            items.append([title, key, str(total), direction])
    result = {**snapshot, "items": sorted(items, key=lambda line: line[1])}
    result.pop("payroll")
    return result


def fresh(ctx, row):
    # Once funds have moved, keep the signed version even if a new policy is in effect.
    started = ctx.rows(m.SettlementPayment).filter(settlement=row).exclude(status="voided").exists()
    policy = find(ctx.rows(m.SettlementPolicy) if started else ctx.active(6), row.snapshot["policy"])
    key = row.snapshot["gratuity"]
    gratuity = find(ctx.rows(m.GratuityConfiguration) if started else ctx.active(7), key) if key else None
    current = calculate(ctx, row.case, policy, gratuity)
    if started and "payroll" not in row.snapshot and "payroll" in current:
        check(not current["payroll"]["inputs"], "Reconcile new payroll inputs before continuing payment.")
        current = legacy_totals(current)
    check(current == row.snapshot, "Inputs changed. Review and revise the settlement.")


def build(ctx):
    d = ctx.data
    if ctx.op == "revise":
        old = find(
            settlements(ctx).filter(status__in=["draft", "returned", "reviewed", "verified", "approved"]), d["id"]
        )
        check(not ctx.rows(m.SettlementPayment).filter(settlement=old).exclude(status="voided").exists())
        case = old.case
        old.status = "superseded"
        ctx.save(old, "supersede")
    else:
        case = find(cases(ctx), d["case"])
        check(not settlements(ctx).filter(case=case).exists(), "Revise the existing version.")
    ctx.independent(case)
    policy = ctx.master(6, "policy")
    gratuity = ctx.master(7, "gratuity_policy") if d.get("gratuity_policy") else None
    snapshot = calculate(ctx, case, policy, gratuity)

    def amount(direction):
        return sum((Decimal(item[2]) for item in snapshot["items"] if item[3] == direction), Decimal(0))

    gross, recovery = amount("earning"), amount("recovery")
    check(max(gross, recovery) < 10**16)
    row = ctx.save(
        m.FinalSettlement(
            company=ctx.company,
            case=case,
            version=settlements(ctx).filter(case=case).count() + 1,
            author=ctx.actor.pk,
            status="draft",
            gross=gross,
            recovery=recovery,
            net=gross - recovery,
            snapshot=snapshot,
        )
    )
    for title, source, value, direction in snapshot["items"]:
        ctx.save(
            m.SettlementComponent(
                company=ctx.company,
                settlement=row,
                title=title,
                direction=direction,
                value=Decimal(value),
                source=source,
            ),
            "component",
        )


def adjustment(ctx):
    d = ctx.data
    if ctx.op == "input":
        case = find(cases(ctx).filter(status__in=["notice", "departed"]), d["case"])
        ctx.independent(case)
        check(d["amount"] > 0)
        check(not ctx.rows(m.SettlementSource).filter(reference__iexact=d["reference"]).exists())
        check(not m.PayrollInput.objects.filter(employee=case.employee, reference__iexact=d["reference"]).exists())
        row = m.SettlementSource(
            company=ctx.company,
            case=case,
            author=ctx.actor.pk,
            status="pending",
            title=d["title"],
            direction=d["direction"],
            amount=d["amount"],
            reference=d["reference"],
        )
    else:
        row = find(ctx.rows(m.SettlementSource).filter(status="pending"), d["source"])
        ctx.independent(row.case)
        check(row.case.status in ("notice", "departed"))
        permit(row.author != ctx.actor.pk)
        row.status = "approved" if ctx.op == "approve_input" else "rejected"
    check(not settlements(ctx).filter(case=row.case, status__in=["approved", "partial", "closed"]).exists())
    ctx.save(row)
    attach(ctx, row)


def finish(ctx, row):
    keys = row.snapshot.get("payroll", {}).get("inputs", [])
    if keys:
        period = ctx.rows(m.PayrollPeriod).get(month=row.case.last.replace(day=1))
        entries = m.PayrollInput.objects.select_for_update().filter(
            employee=row.case.employee, period=period, pk__in=keys, status="approved"
        )
        check(entries.count() == len(keys), "Payroll inputs changed.")
        payroll_adjustment.settle_credits(actor=ctx.actor, period=period, entries=entries)
        for entry in entries:
            entry.status = "settled"
            ctx.save(entry, "settle")
    row.status = "closed"
    row.case.status = "closed"
    ctx.save(row.case, "close")
    for _, source, _, _ in row.snapshot["items"]:
        if source.startswith("loan:"):
            loan = find(m.EmployeeLoan.objects.filter(employee=row.case.employee), source.split(":")[1])
            loan.status = "settled"
            ctx.save(loan, "settle")
        if source.startswith("leave:"):
            claim = find(m.LeaveEncashment.objects.filter(employee=row.case.employee), source.split(":")[1])
            claim.status = "settled"
            ctx.save(claim, "settle")


def payment(ctx):
    d = ctx.data
    rows = ctx.rows(m.SettlementPayment)
    if ctx.op == "record":
        row = find(settlements(ctx), d["settlement"])
    else:
        entry = find(rows.select_for_update(), d["id"])
        if ctx.op == "download":
            return evidence(ctx, entry)
        check(entry.status == "pending")
        permit(entry.author != ctx.actor.pk)
        row = entry.settlement
    ctx.independent(row.case)
    check(row.status in ("approved", "partial"))
    # A stale snapshot can block matching. Allow correction before recalculation.
    if ctx.op == "reject":
        entry.status = "voided"
        ctx.save(entry, "void_payment", before="pending")
        return
    check(ctx.op in ("record", "match"))
    fresh(ctx, row)
    if ctx.op == "record":
        permit(ctx.actor.pk not in (row.author, row.approver))
        check(not rows.filter(reference__iexact=d["reference"]).exists(), "Duplicate payment reference.")
        check(not m.PayrollPayment.objects.filter(reference__iexact=d["reference"]).exists())
        check(row.case.last <= d["paid"] <= ctx.day and d["amount"] > 0)
        check((row.net < 0) == (d["mode"] == "recovery"))
        reserved = rows.filter(settlement=row).exclude(status="voided")
        check(
            d["amount"] + sum(r.amount for r in reserved) <= abs(row.net),
            "Amount exceeds outstanding.",
        )
        if row.net > 0 and row.case.kind != "death":
            check(
                m.BankDetail.objects.filter(
                    employee=row.case.employee, is_active=True, is_primary=True, verification_status="verified"
                ).exists(),
                "Verify the primary bank account first.",
            )
        if row.case.kind == "death":
            check(d.get("pdf"), "Attach verified beneficiary authorization.")
        entry = ctx.save(
            m.SettlementPayment(
                company=ctx.company,
                settlement=row,
                reference=d["reference"],
                amount=d["amount"],
                paid=d["paid"],
                mode=d["mode"],
                details=protect(d["details"]),
                author=ctx.actor.pk,
                status="pending",
            )
        )
        attach(ctx, entry)
    else:
        entry.status = "matched"
        ctx.save(entry)
        row.status = "partial"
        if sum(r.amount for r in rows.filter(settlement=row, status="matched")) == abs(row.net):
            finish(ctx, row)
        ctx.save(row, "reconcile")


@transaction.atomic
def handle(*, ctx):
    op = ctx.op
    if ctx.index == 35:
        return payment(ctx)
    if op == "source_file":
        return evidence(ctx, find(ctx.rows(m.SettlementSource), ctx.data["source"]))
    if op in ("input", "approve_input", "reject_input"):
        return adjustment(ctx)
    if op in ("calculate", "revise"):
        return build(ctx)
    row = find(settlements(ctx), ctx.data["id"])
    if op == "breakdown":
        audit(ctx.actor, row, "breakdown")
        return {
            "items": [
                {"title": title, "amount": amount, "direction": direction}
                for title, _, amount, direction in lines(ctx, row)
            ]
        }
    ctx.independent(row.case)
    permit(row.author != ctx.actor.pk)
    before = row.status
    if op == "return":
        check(before in ("draft", "reviewed", "verified"))
        row.status = "returned"
    else:
        fresh(ctx, row)
        if op == "review":
            check(before == "draft")
            row.status, row.reviewer = "reviewed", ctx.actor.pk
        elif op == "verify":
            check(before == "reviewed")
            permit(row.reviewer != ctx.actor.pk)
            row.status, row.verifier = "verified", ctx.actor.pk
        else:
            check(before == "verified")
            permit(row.verifier != ctx.actor.pk)
            row.status, row.approver = "approved", ctx.actor.pk
            if not row.net:
                finish(ctx, row)
    ctx.save(row, before=before)
