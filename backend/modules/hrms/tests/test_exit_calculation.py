from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms import models as m
from modules.hrms.services.exit_calculation import check_salary_payments, gratuity_amount
from modules.hrms.services.exit_export import literal
from modules.hrms.services.exit_separation import notice, shortfall
from modules.hrms.services.exit_service import validate, verb
from modules.hrms.services.exit_settlement import legacy_totals, lines


def test_payment_rejection_requires_approval_and_reason():
    assert verb("reject") == "approve"
    with pytest.raises(DomainError, match="Check note"):
        validate(["id", "note"], {"id": "entry", "note": "   "})


@pytest.mark.parametrize(
    "days,counting,expected",
    [
        (0, "next_day", "2028-02-28"),
        (1, "next_day", "2028-02-29"),
        (2, "next_day", "2028-03-01"),
        (1, "inclusive", "2028-02-28"),
        (2, "inclusive", "2028-02-29"),
    ],
)
def test_notice_calendar(days, counting, expected):
    assert str(notice(date(2028, 2, 28), days, counting)[1]) == expected


@pytest.mark.parametrize("waived,days", [(0, 4), (2, 2), (4, 0), (5, 0)])
def test_waiver(waived, days):
    assert shortfall(SimpleNamespace(expected=date(2028, 3, 2), last=date(2028, 2, 27), waived=waived)) == days


@pytest.mark.parametrize("days,ceiling,expected", [(364, "0", 0), (365, "0", 100), (730, "0", 200), (730, "150", 150)])
def test_configured_gratuity(days, ceiling, expected):
    rule = dict(service_days=365, factor="1", divisor="10", ceiling=ceiling)
    assert gratuity_amount(Decimal(1000), days, rule) == expected


@pytest.mark.parametrize("value", ["NaN", "-1", "0.001", "1e2", "Infinity", "", None, 1, {}, []])
def test_bad_amount(value):
    with pytest.raises(DomainError):
        validate(["amount"], {"amount": value})


@pytest.mark.parametrize("value", ["=1", "+1", "-1", "@SUM(A1)", "  =1"])
def test_literal(value):
    assert literal(value).startswith("'")


@pytest.mark.parametrize(
    "index,key", [(29, "salary"), (30, "leave:1"), (31, "gratuity"), (32, "notice"), (33, "loan:2")]
)
def test_component_scope(index, key):
    row = SimpleNamespace(
        snapshot={
            "items": [
                ["Item", k, "1", "earning"] for k in ["salary", "leave:1", "gratuity", "notice", "loan:2", "manual:3"]
            ]
        }
    )
    assert lines(SimpleNamespace(index=index), row) == [["Item", key, "1", "earning"]]


@pytest.mark.django_db
@pytest.mark.parametrize("period_status", [None, "open", "closed"])
def test_salary_reconciliation(world, period_status):
    with tenant_context(world.tenant.pk):
        slip = m.Payslip.objects.create(
            employee=world.emp,
            period_year=2026,
            period_month=12,
            total_days=31,
            paid_days=0,
            lop_days=31,
            gross_earnings=0,
            total_deductions=0,
            net_pay=0,
        )
        with pytest.raises(DomainError, match="draft payslips"):
            check_salary_payments(employee=world.emp)
        slip.status = "published"
        slip.save()
        if period_status:
            m.PayrollPeriod.objects.create(company=world.company, month=date(2026, 12, 1), status=period_status)
        m.PayrollPeriod.objects.create(company=world.company, month=date(2025, 12, 1), status="closed")
        if period_status != "closed":
            with pytest.raises(DomainError, match="Close the payroll period"):
                check_salary_payments(employee=world.emp)
            return
        check_salary_payments(employee=world.emp)
        assert not m.PayrollPayment.objects.filter(slip=slip).exists()
        slip.net_pay = slip.gross_earnings = 100
        slip.save()
        with pytest.raises(DomainError, match="Reconcile published"):
            check_salary_payments(employee=world.emp)
        bank = m.BankDetail.objects.create(employee=world.emp, bank_name="Test", account_holder_name="Employee")
        batch = m.PaymentBatch.objects.create(
            period=m.PayrollPeriod.objects.get(company=world.company, month=date(2026, 12, 1)),
            author=world.admin.pk,
            reference="Batch",
            total=100,
        )
        m.PayrollPayment.objects.create(
            batch=batch, slip=slip, bank=bank, amount=100, status="matched", reference="Paid"
        )
        check_salary_payments(employee=world.emp)


def test_legacy_payment_compares_earnings_and_recoveries_separately():
    snapshot = {
        "payroll": {"inputs": []},
        "items": [
            ["Basic", "salary:earnings:0", "100.00", "earning"],
            ["Allowance", "salary:earnings:1", "10.00", "earning"],
            ["Tax", "salary:deductions:0", "20.00", "recovery"],
            ["Notice recovery", "notice", "30.00", "recovery"],
        ],
    }
    assert legacy_totals(snapshot)["items"] == [
        ["Salary deductions", "deductions", "20.00", "recovery"],
        ["Notice recovery", "notice", "30.00", "recovery"],
        ["Pending salary", "salary", "110.00", "earning"],
    ]
    assert "payroll" in snapshot
