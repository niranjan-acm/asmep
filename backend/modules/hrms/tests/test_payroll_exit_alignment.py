from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms import models as m
from modules.hrms.services import exit_calculation, payroll_adjustment, payroll_calculation, payroll_service
from modules.hrms.services.payroll_master import rules

pytestmark = pytest.mark.django_db
MONTH = date(2025, 1, 1)


def rule(world, category, amount, **settings):
    return m.PayrollRule.objects.create(
        company=world.company,
        category=category,
        code="TEST",
        name=category,
        effective=MONTH,
        settings=dict(amount=str(amount), **settings),
        author=world.hr.user.pk,
        approver=world.admin.pk,
    )


@pytest.fixture
def salary_case(world):
    with tenant_context(world.tenant.pk):
        employee = world.emp
        employee.date_of_joining = MONTH.replace(day=6)
        employee.date_of_leaving = MONTH.replace(day=20)
        employee.save()
        payroll_service.set_salary_structure(
            actor=world.hr.user,
            employee=employee,
            effective_from=MONTH.replace(day=16),
            basic=Decimal("31000"),
            components=[dict(name="Allowance", kind="earning", calc_type="fixed", value=Decimal("3100"))],
        )
        for day in range(6, 21):
            m.Attendance.objects.create(
                employee=employee,
                date=MONTH.replace(day=day),
                source="manual",
                status="absent" if day == 7 else "present",
                overtime_minutes=90 if day == 8 else 0,
                approved_overtime=90 if day == 8 else 0,
            )
        period = m.PayrollPeriod.objects.create(company=world.company, month=MONTH, status="open")
        case = SimpleNamespace(employee=employee, company=world.company, last=employee.date_of_leaving)
        yield case, period


def test_shared_components_and_reimbursement(world, salary_case):
    case, period = salary_case
    rule(world, "overtime-rate-master", 100)
    for category in ("tax-configuration", "statutory-configuration", "deduction-rules"):
        rule(world, category, 25, basis="fixed", kind="employee", floor="0", ceiling="0", limit="0")
    for kind in ("bonus-incentives", "arrears", "variable-earnings", "other-deductions", "reimbursement"):
        m.PayrollInput.objects.create(
            employee=case.employee,
            period=period,
            status="approved",
            kind=kind,
            reference=kind,
            name=kind,
            amount=100,
            author=world.hr.user.pk,
        )
    normal, issues = payroll_calculation.calculate(case.employee, period, rules(world.company, MONTH))
    assert not issues
    detail = exit_calculation.final_salary(case=case, period=period)
    assert len(detail["segments"]) == 2
    assert normal["lop_days"] == 1
    assert normal["paid_days"] == 14

    def amounts(data, key):
        return {line["name"]: Decimal(line["amount"]) for line in data[key]}

    credits = amounts(detail, "earnings")
    debits = amounts(detail, "deductions")
    assert credits == amounts(normal["breakdown"], "earnings")
    assert debits == amounts(normal["breakdown"], "deductions")
    assert credits["Allowance"] == 500
    assert credits["Overtime"] == 150
    assert credits["bonus-incentives"] == credits["arrears"] == credits["variable-earnings"] == 100
    assert debits["tax-configuration"] == debits["statutory-configuration"] == debits["deduction-rules"] == 25
    assert debits["other-deductions"] == 100
    assert Decimal(detail["reimbursement"]) == 100
    assert normal["net_pay"] == sum(credits.values()) - sum(debits.values()) + 100


def test_overtime_guards(world, salary_case):
    case, period = salary_case
    with pytest.raises(DomainError, match="hourly overtime rate"):
        exit_calculation.final_salary(case=case, period=period)
    rule(world, "overtime-rate-master", 100)
    day = MONTH.replace(day=8)
    row = m.Attendance.objects.get(employee=case.employee, date=day)
    row.approved_overtime = 0
    row.save()
    with pytest.raises(DomainError, match="pending overtime"):
        exit_calculation.cutoff(case)
    row.approved_overtime = 90
    row.save()
    balance, _ = m.LeaveBalance.objects.get_or_create(
        employee=case.employee, leave_type=m.LeaveType.objects.get(code="CL"), year=MONTH.year
    )
    m.CompOffRequest.objects.create(employee=case.employee, worked=day, balance=balance, days=1, status="approved")
    with pytest.raises(DomainError, match="overlapping overtime"):
        exit_calculation.final_salary(case=case, period=period)


def test_company_and_tenant_scope(world, other_tenant, salary_case):
    case, period = salary_case
    rule(world, "overtime-rate-master", 100)
    other = m.Company.objects.create(name="Other", weekly_off_days=[5, 6], timezone="Asia/Kolkata")
    with pytest.raises(DomainError):
        exit_calculation.final_salary(case=case, period=m.PayrollPeriod(company=other, month=MONTH))
    with tenant_context(other_tenant.pk):
        assert not m.PayrollPeriod.objects.filter(pk=period.pk).exists()
        assert not rules(world.company, MONTH)


def test_approved_comp_off_once(world, salary_case, monkeypatch):
    case, period = salary_case
    rule(world, "overtime-rate-master", 100)
    rule(world, "payroll-policy", 300)
    balance, _ = m.LeaveBalance.objects.get_or_create(
        employee=case.employee, leave_type=m.LeaveType.objects.get(code="CL"), year=MONTH.year
    )
    balance.allocated = 2
    balance.save()
    credit = m.CompOffRequest.objects.create(
        employee=case.employee, balance=balance, worked=MONTH.replace(day=12), days=1, status="approved"
    )
    entry = m.PayrollInput.objects.create(
        employee=case.employee,
        period=period,
        status="approved",
        kind="payroll-encashment",
        reference=f"comp:{credit.pk}",
        name="Comp-off payment",
        amount=300,
        author=world.hr.user.pk,
        comp=credit,
    )
    monkeypatch.setattr(payroll_adjustment, "period_for", lambda company, day: object())
    detail = exit_calculation.final_salary(case=case, period=period)
    assert detail["inputs"] == [str(entry.pk)]
    assert [i["amount"] for i in detail["earnings"] if i["name"] == entry.name] == ["300.00"]
    balance.refresh_from_db()
    assert balance.used == 0
    entry.amount = 301
    entry.save()
    with pytest.raises(DomainError, match="comp-off rate"):
        exit_calculation.final_salary(case=case, period=period)


@pytest.mark.parametrize("extra", [0, 100])
def test_final_salary_can_reach_zero_or_recovery(world, salary_case, extra):
    case, period = salary_case
    rule(world, "overtime-rate-master", 100)
    normal, issues = payroll_calculation.calculate(case.employee, period, rules(world.company, MONTH))
    assert not issues
    m.PayrollInput.objects.create(
        employee=case.employee,
        period=period,
        status="approved",
        kind="other-deductions",
        reference="Final deduction",
        name="Final deduction",
        amount=normal["net_pay"] + extra,
        author=world.hr.user.pk,
    )
    detail = exit_calculation.final_salary(case=case, period=period)
    gross = sum(Decimal(line["amount"]) for line in detail["earnings"])
    deductions = sum(Decimal(line["amount"]) for line in detail["deductions"])
    assert gross - deductions == -extra
    if extra:
        with pytest.raises(DomainError, match="Deductions exceed earnings"):
            payroll_calculation.calculate(case.employee, period, rules(world.company, MONTH))
