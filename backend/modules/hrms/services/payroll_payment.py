from django.db.models import Q, Sum
from django.utils import timezone

from modules.hrms.models import BankDetail, LoanInstallment, PaymentBatch, PayrollPayment, SettlementPayment
from modules.hrms.services.payroll_master import ZERO, audit, item, require, rules
from modules.hrms.services.payroll_period import slips


def prepare(actor, period, reference):
    require(period.status == "published" and reference, "Choose published payroll and enter a bank batch reference.")
    require(actor.pk != period.approver, "The payroll approver cannot prepare payment.")
    require(not PaymentBatch.objects.filter(reference=reference).exists(), "Payment batch already exists.")
    require(
        any(r.category == "bank-payment-configuration" for r in rules(period.company, period.month)),
        "Approve the bank file configuration first.",
    )
    rows = slips(period).filter(status="published", net_pay__gt=0)
    total = rows.aggregate(amount=Sum("net_pay"))["amount"] or ZERO
    batch = PaymentBatch.objects.create(period=period, author=actor.pk, reference=reference, total=total)
    audit(actor, batch, "prepare_payment")
    for slip in rows:
        day = timezone.localdate()
        bank = (
            BankDetail.objects.select_for_update()
            .filter(employee=slip.employee, is_primary=True, is_active=True, verification_status="verified")
            .filter(
                Q(effective_from=None) | Q(effective_from__lte=day), Q(effective_to=None) | Q(effective_to__gte=day)
            )
            .first()
        )
        require(bank and bank.account_number_ciphertext, "Verify the primary salary bank for every employee.")
        payment = PayrollPayment.objects.create(
            batch=batch, slip=slip, bank=bank, amount=slip.net_pay, status="prepared", reference=""
        )
        audit(actor, payment, "prepare_transfer")
    period.status = "payment"


def reconcile(actor, period, data):
    require(period.status == "payment", "Prepare payments first.")
    row = item(PayrollPayment.objects.filter(batch__period=period, status="prepared"), data["id"])
    require(actor.pk not in (row.batch.author, row.slip.employee.user_id), "Independent verification is required.")
    require(row.bank.is_active and row.bank.verification_status == "verified", "Verify the salary account.")
    require(row.bank.updated_at <= row.created_at, "Review the changed bank details before matching.")
    require(data["amount"] == row.amount and data["reference"], "Match the bank reference and exact amount.")
    reference = data["reference"].strip()
    require(reference, "Enter a bank reference.")
    require(not PayrollPayment.objects.filter(reference__iexact=reference).exists(), "Reference already matched.")
    require(
        not SettlementPayment.objects.filter(company=period.company, reference__iexact=reference).exists(),
        "Reference already used in settlement.",
    )
    row.status = "matched"
    row.reviewer = actor.pk
    row.reference = reference
    row.save()
    audit(actor, row, "match_payment")


def close(actor, period):
    require(period.status == "payment", "Complete the bank batch first.")
    payments = PayrollPayment.objects.filter(batch__period=period)
    require(not payments.exclude(status="matched").exists(), "Reconcile all payments first.")
    rows = slips(period).filter(status="published")
    expected = rows.aggregate(total=Sum("net_pay"))["total"] or ZERO
    actual = payments.aggregate(total=Sum("amount"))["total"] or ZERO
    require(actual == expected, "Payment total mismatch.")
    require(payments.count() == rows.filter(net_pay__gt=0).count(), "Payment count mismatch.")
    for slip in rows:
        for key, amount in slip.breakdown["loans"].items():
            row = LoanInstallment.objects.create(loan_id=key, period=period, amount=amount)
            audit(actor, row, "recover_loan")
    period.status = "closed"
