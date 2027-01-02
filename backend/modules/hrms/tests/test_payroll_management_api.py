from datetime import date
from decimal import Decimal

import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms import models as m
from modules.hrms.services import attendance_period
from modules.hrms.services.employee_records import protect
from modules.hrms.services.payroll_service import compute, set_salary_structure

from .test_payroll_recruitment import last_full_month, mark_all_working_days_present

pytestmark = pytest.mark.django_db
URL = "/api/v1/hrms/payroll-runs/"


def request(world, client_for, month, op, menu, *, admin=False, version=0, expected=200, **values):
    client = client_for(world.admin if admin else world.hr.user)
    body = dict(company=str(world.company.pk), month=str(month), menu=menu, op=op, version=version, **values)
    response = client.post(URL, body, format="json")
    assert response.status_code == expected, response.data
    return response.json()


def approved_run(world, client_for, year, month):
    first = date(year, month, 1)
    for emp in (world.emp, world.emp2, world.hr, world.mgr, world.other_mgr, world.outsider):
        mark_all_working_days_present(world, emp, year, month)
    with tenant_context(world.tenant.id):
        attendance_period.change_period(
            actor=world.hr.user, company=world.company, month=first, locked=True, reason="Checked", reconciled=True
        )
    request(
        world,
        client_for,
        first,
        "rule",
        "payroll-policy",
        effective=str(first),
        name="Calendar days",
        reason="Synthetic test policy",
        reference="TEST",
    )
    with tenant_context(world.tenant.id):
        key = str(m.PayrollRule.objects.get(company=world.company).pk)
    request(world, client_for, first, "approve_rule", "payroll-policy", id=key, expected=400)
    request(world, client_for, first, "approve_rule", "payroll-policy", id=key, admin=True)
    request(world, client_for, first, "open", "payroll-period")
    request(world, client_for, first, "generate", "monthly-salary")
    request(world, client_for, first, "review", "payroll-verification", version=1)
    request(world, client_for, first, "approve", "payroll-approval", version=1, expected=400)
    request(world, client_for, first, "approve", "payroll-approval", version=1, admin=True)


def test_missing_attendance_blocks_review(world, client_for):
    first = date(*last_full_month(), 1)
    request(world, client_for, first, "open", "payroll-period")
    request(world, client_for, first, "generate", "monthly-salary")
    result = request(world, client_for, first, "read", "payroll-verification")
    assert any("Missing attendance" in message for message in result["blockers"])
    request(world, client_for, first, "review", "payroll-verification", version=1, expected=400)


def test_employee_denied_payroll_workspace(world, client_for):
    data = {"op": "read", "menu": "payroll-dashboard", "month": "2026-01-01"}
    assert client_for(world.emp.user).post(URL, data, format="json").status_code == 403


def test_midmonth_salary_segments(world):
    first = date(2025, 1, 1)
    mark_all_working_days_present(world, world.emp, first.year, first.month)
    with tenant_context(world.tenant.id):
        set_salary_structure(
            actor=world.hr.user,
            employee=world.emp,
            effective_from=first.replace(day=16),
            basic=Decimal("40000"),
            components=[],
        )
        result = compute(world.emp, first.year, first.month)
    assert result["gross_earnings"] == Decimal("35161.29")
    assert len(result["breakdown"]["segments"]) == 2


def test_duplicate_input_and_stale_run(world, client_for):
    first = date(*last_full_month(), 1)
    request(world, client_for, first, "open", "payroll-period")
    values = dict(employee=str(world.emp.pk), name="Award", reference="award-1", amount="125.00")
    request(world, client_for, first, "input", "bonus-incentives", **values)
    request(world, client_for, first, "input", "bonus-incentives", expected=400, **values)
    request(world, client_for, first, "generate", "monthly-salary")
    request(world, client_for, first, "generate", "monthly-salary", expected=400)


def test_published_payment_requires_verified_bank(world, client_for):
    year, month = last_full_month()
    first = date(year, month, 1)
    approved_run(world, client_for, year, month)
    request(world, client_for, first, "publish", "payroll-approval", version=1)
    request(world, client_for, first, "publish", "payroll-approval", version=1, expected=400)
    request(world, client_for, first, "prepare", "bank-payment", reference="B1", version=1, expected=400)
    with tenant_context(world.tenant.id):
        assert not m.PaymentBatch.objects.exists()
        m.PayrollRule.objects.create(
            company=world.company,
            category="bank-payment-configuration",
            code="DEFAULT",
            name="Synthetic",
            author=world.hr.user.pk,
            approver=world.admin.pk,
            effective=first,
        )
    request(world, client_for, first, "prepare", "bank-payment", reference="B1", version=1, expected=400)
    with tenant_context(world.tenant.id):
        assert not m.PaymentBatch.objects.exists()
        for index, employee in enumerate(m.Employee.objects.filter(company=world.company)):
            m.BankDetail.objects.create(
                employee=employee,
                account_holder_name="Example",
                bank_name="Test",
                account_number_ciphertext=protect(str(1000000 + index)),
                ifsc_code="TEST0000001",
                is_primary=True,
                verification_status="verified",
            )
    request(world, client_for, first, "prepare", "bank-payment", reference="B1", version=1)
    request(world, client_for, first, "prepare", "bank-payment", reference="B1", version=1, expected=400)
    request(world, client_for, first, "close", "payroll-closing", version=1, admin=True, expected=400)
    with tenant_context(world.tenant.id):
        payments = list(m.PayrollPayment.objects.filter(batch__reference="B1"))
    assert len(payments) == 6
    for index, payment in enumerate(payments):
        fields = dict(version=1, id=str(payment.pk), reference=f"T{index}", amount=str(payment.amount))
        request(world, client_for, first, "match", "payment-reconciliation", admin=True, **fields)
        request(world, client_for, first, "match", "payment-reconciliation", admin=True, expected=400, **fields)
    request(world, client_for, first, "close", "payroll-closing", admin=True, version=1)
    request(world, client_for, first, "reopen", "payroll-closing", admin=True, version=1, reason="Test", expected=400)


def test_isolated_company_and_tenant(world, other_tenant, client_for):
    first = date(*last_full_month(), 1)
    request(world, client_for, first, "open", "payroll-period")
    with tenant_context(other_tenant.pk):
        assert not m.PayrollPeriod.objects.filter(company_id=world.company.pk).exists()
        other = m.Company.objects.create(name="Other", weekly_off_days=[5, 6], timezone="Asia/Kolkata")
    payload = dict(company=str(other.pk), menu="payroll-period", month=str(first), op="read")
    assert client_for(world.hr.user).post(URL, payload, format="json").status_code == 400


def test_salary_approval_and_legacy_gate(world, client_for):
    first = date(*last_full_month(), 1)
    request(world, client_for, first, "open", "payroll-period")
    fields = dict(employee=str(world.emp.pk), effective=str(first), amount="42000", reason="Revision")
    request(world, client_for, first, "salary", "salary-revisions", **fields)
    with tenant_context(world.tenant.pk):
        key = str(m.SalaryRevision.objects.get(employee=world.emp).pk)
    request(world, client_for, first, "approve_salary", "salary-revisions", id=key, expected=400)
    request(world, client_for, first, "approve_salary", "salary-revisions", id=key, admin=True)
    with tenant_context(world.tenant.pk):
        assert m.SalaryStructure.objects.get(employee=world.emp, effective_from=first).basic == Decimal("42000")
    body = dict(employee=str(world.emp.pk), effective_from=str(first.replace(day=2)), basic="100")
    hr = client_for(world.hr.user)
    assert hr.post("/api/v1/hrms/salary-structures/", body, format="json").status_code == 400


def test_changed_input_requires_fresh_run(world, client_for):
    year, month = last_full_month()
    first = date(year, month, 1)
    approved_run(world, client_for, year, month)
    with tenant_context(world.tenant.pk):
        attendance_period.change_period(
            actor=world.hr.user, company=world.company, month=first, locked=False, reason="Correction", reconciled=True
        )
    request(world, client_for, first, "publish", "payroll-approval", version=1, expected=400)
    with tenant_context(world.tenant.pk):
        assert not m.Payslip.objects.filter(status="published").exists()


def test_approved_bonus_reimbursement_and_loan(world, client_for):
    first = date(*last_full_month(), 1)
    mark_all_working_days_present(world, world.emp, first.year, first.month)
    request(world, client_for, first, "open", "payroll-period")
    for menu, amount in (("bonus-incentives", "800"), ("reimbursement", "250"), ("loans-advances", "1000")):
        fields = dict(employee=str(world.emp.pk), name="Example", reference=menu, amount=amount)
        request(world, client_for, first, "input", menu, installment="100", **fields)
        rows = request(world, client_for, first, "read", menu)["rows"]
        request(world, client_for, first, "approve_input", menu, id=rows[0]["id"], admin=True)
    request(world, client_for, first, "generate", "monthly-salary")
    with tenant_context(world.tenant.pk):
        slip = m.Payslip.objects.get(employee=world.emp)
        assert slip.gross_earnings == Decimal("30800")
        assert slip.net_pay == Decimal("27950")
        assert not m.LoanInstallment.objects.exists()


def test_pre_joining_days_are_excluded_from_lop(world):
    year, month = last_full_month()
    with tenant_context(world.tenant.pk):
        world.emp.date_of_joining = date(year, month, 11)
        world.emp.save()
    mark_all_working_days_present(world, world.emp, year, month)
    with tenant_context(world.tenant.pk):
        slip = compute(world.emp, year, month)
    assert slip["lop_days"] == 0
    assert slip["breakdown"]["outside_employment"] == 10
