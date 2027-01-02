from base64 import b64decode, b64encode
from datetime import timedelta
from io import BytesIO
from uuid import uuid4

import pytest
from openpyxl import load_workbook

from kernel.accounts.models import User
from kernel.common.exceptions import DomainError
from kernel.rbac.roles import Role
from kernel.tenancy.context import tenant_context
from modules.hrms import models as m
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.exit_master import CODES, MENUS
from modules.hrms.services.exit_service import execute
from modules.hrms.services.leave_encashment import request_cash
from modules.hrms.services.payroll_period import employees, payroll_inputs

pytestmark = pytest.mark.django_db
PDF = b64encode(b"%PDF-1.4\ntest\n%%EOF").decode()


@pytest.fixture
def call(world, client_for):
    def send(index, op="read", *, user=None, expected=200, **data):
        menu = CODES[index]
        response = client_for(user or world.hr.user).post(
            f"/api/v1/hrms/{MENUS[menu][0]}/",
            dict(menu=menu, op=op, company=str(world.company.pk), payload=data),
            format="json",
        )
        assert response.status_code == expected, response.data
        return response.json()

    return send


@pytest.mark.parametrize("index", range(42))
def test_workspace(index, call, world):
    result = call(index)
    assert result["company"] == str(world.company.pk)
    assert "commands" in result


def master(call, world, index, **settings):
    call(index, "create", title="Rule", code="A", effective=str(today(world.company)), **settings)
    key = call(index)["rows"][0]["id"]
    call(index, "approve", id=key, expected=403)
    call(index, "approve", id=key, user=world.admin)
    assert call(index)["rows"][0]["status"] == "approved"
    return key


@pytest.fixture
def draft(call, world, request):
    interview = getattr(request, "param", "No")
    if interview == "Yes":
        master(call, world, 5, question_type="text")
    kind = master(
        call, world, 0, kind="resignation", notice="Yes", mandatory="Yes", interview=interview, management="No"
    )
    reason = master(call, world, 1, type_id=kind)
    policy = master(call, world, 2, days="30", counting="next_day", basis="basic", divisor="30")
    day = today(world.company)
    call(
        10,
        "draft",
        user=world.emp.user,
        kind="resignation",
        reason=reason,
        policy=policy,
        submitted=str(day - timedelta(days=31)),
        requested=str(day),
        details="Private",
        pdf=PDF,
    )
    return call(10, user=world.emp.user)["rows"][0]["id"]


def submit(call, world, key, last):
    call(10, "submit", id=key, user=world.emp.user)
    call(11, "recommend", id=key, user=world.mgr.user, note="Agreed")
    call(11, "approve", id=key, last=str(last), note="Confirmed")


def test_resignation_withdrawal(call, world, draft):
    assert call(10, user=world.emp2.user)["rows"] == []
    assert call(10, "download", id=draft, user=world.emp.user)["data"] == PDF
    call(10, "download", id=draft, user=world.emp2.user, expected=403)
    day = today(world.company)
    submit(call, world, draft, day + timedelta(days=3))
    call(14, "request", case=draft, requested=str(day), waiver="0", note="Change", user=world.emp.user)
    call(14, "approve", id=call(14)["rows"][0]["id"], note="Yes")
    assert call(39)["rows"][0]["due"] == str(day + timedelta(days=1))
    call(12, "withdraw", id=draft, user=world.emp.user, note="Stay")
    call(12, "approve", id=draft, note="Accepted")
    assert call(39)["rows"][0]["status"] == "cancelled"
    assert call(10)["rows"][0]["status"] == "withdrawn"
    with tenant_context(world.tenant.pk):
        world.emp.user.refresh_from_db()
        assert world.emp.user.is_active


@pytest.mark.parametrize("decision", ["approve", "reject"])
def test_due_closure_waits_for_withdrawal_decision(call, world, draft, monkeypatch, decision):
    day = today(world.company)
    submit(call, world, draft, day)
    key = call(39)["rows"][0]["id"]
    call(12, "withdraw", id=draft, user=world.emp.user, note="Stay")
    monkeypatch.setattr("modules.hrms.services.exit_service.today", lambda company: day + timedelta(days=1))

    def process():
        execute(
            actor=world.hr.user,
            menu=CODES[39],
            resource=MENUS[CODES[39]][0],
            op="process",
            company=world.company.pk,
            payload=dict(id=key, note="Due"),
        )

    with tenant_context(world.tenant.pk), pytest.raises(DomainError, match="pending withdrawal"):
        process()
    assert call(39)["rows"][0]["status"] == "scheduled"
    with tenant_context(world.tenant.pk):
        world.emp.user.refresh_from_db()
        assert world.emp.user.is_active
    call(12, decision, id=draft, note="Reviewed")
    if decision == "approve":
        assert call(39)["rows"][0]["status"] == "cancelled"
    else:
        with tenant_context(world.tenant.pk), pytest.raises(DomainError, match="deadline"):
            execute(
                actor=world.emp.user,
                menu=CODES[12],
                resource=MENUS[CODES[12]][0],
                op="withdraw",
                company=world.company.pk,
                payload=dict(id=draft, note="Late"),
            )
        call(39, "process", id=key, note="Due")
        assert call(39)["rows"][0]["status"] == "completed"
    with tenant_context(world.tenant.pk), pytest.raises(DomainError):
        process()


def test_tasks_and_handover(call, world, draft):
    master(call, world, 3, mandatory="Yes", due_days="0")
    master(call, world, 4, mandatory="Yes", category="it", due_days="0")
    day = today(world.company)
    submit(call, world, draft, day)
    task = call(19)["rows"][0]["id"]
    call(19, "assign", id=task, owner=str(world.hr.pk))
    call(19, "submit", id=task, note="Returned", pdf=PDF)
    call(19, "clear", id=task, note="Checked", user=world.admin)
    assert call(19, "download", id=task)["data"] == PDF
    asset = call(24)["rows"][0]["id"]
    call(24, "assign", id=asset, owner=str(world.hr.pk))
    call(24, "outstanding", id=asset, amount="100", note="Adapter")
    call(24, "approve", id=asset, note="Agreed", user=world.admin)
    assert call(23)["rows"][0]["status"] == "approved"
    call(20, "create", case=draft, title="Archive", recipient=str(world.hr.pk), due=str(day), details="Sent")
    handover = call(20)["rows"][0]["id"]
    call(20, "accept", id=handover, note="Received")
    call(20, "approve", id=handover, note="Checked", user=world.admin)
    assert call(20)["rows"][0]["status"] == "cleared"


@pytest.fixture
def departed(call, world, draft):
    day = today(world.company)
    last = day - timedelta(days=1)
    submit(call, world, draft, last)
    with tenant_context(world.tenant.pk):
        for n in range(last.day):
            m.Attendance.objects.create(
                employee=world.emp, date=last - timedelta(days=n), status="present", source="manual"
            )
    call(39, "process", id=call(39)["rows"][0]["id"], note="Effective")
    with tenant_context(world.tenant.pk):
        world.emp.user.refresh_from_db()
        assert not world.emp.user.is_active
    policy = master(call, world, 6, gratuity="No")
    return last, policy


def test_zero_salary_and_leave_claims(call, world, draft, departed):
    last, policy = departed
    with tenant_context(world.tenant.pk):
        month = last.replace(day=1)
        period = m.PayrollPeriod.objects.create(company=world.company, month=month, status="closed")
        previous = month - timedelta(days=1)
        for day in (last, previous):
            m.Payslip.objects.create(
                employee=world.emp,
                period_year=day.year,
                period_month=day.month,
                status="published",
                total_days=day.day,
                paid_days=0,
                lop_days=day.day,
                gross_earnings=0,
                total_deductions=0,
                net_pay=0,
            )
        payload = dict(case=draft, policy=policy, note="Review")

        def calculate():
            execute(
                actor=world.hr.user,
                resource=MENUS[CODES[28]][0],
                menu=CODES[28],
                op="calculate",
                company=world.company.pk,
                payload=payload,
            )

        with pytest.raises(DomainError, match="Close the payroll period"):
            calculate()
        m.PayrollPeriod.objects.create(company=world.company, month=previous.replace(day=1), status="closed")
        balance, _ = m.LeaveBalance.objects.get_or_create(
            employee=world.emp, leave_type=m.LeaveType.objects.get(code="CL"), year=last.year
        )

        def claim(status):
            return m.LeaveEncashment.objects.create(
                employee=world.emp, balance=balance, days=1, rate=100, amount=100, status=status
            )

        item = claim("pending")
        for status in ("pending", "reviewed"):
            item.status = status
            item.save()
            with pytest.raises(DomainError, match="leave encashments"):
                calculate()
        item.status = "approved"
        item.save()
        claim("settled")
        claim("rejected")
        m.PayrollInput.objects.create(
            employee=world.emp,
            period=period,
            kind="payroll-encashment",
            name="Cash",
            amount=100,
            reference="Paid earlier",
            author=world.admin.pk,
            status="approved",
            cash=claim("approved"),
        )
    call(28, "calculate", **payload)
    key = call(28)["rows"][0]["id"]
    assert call(30, "breakdown", id=key)["items"] == [
        {"title": "Leave encashment", "amount": "100.00", "direction": "earning"}
    ]
    assert not call(29, "breakdown", id=key)["items"]
    with tenant_context(world.tenant.pk):
        claim("reviewed")
        with pytest.raises(DomainError, match="leave encashments"):
            execute(
                actor=world.admin,
                resource=MENUS[CODES[34]][0],
                menu=CODES[34],
                op="review",
                company=world.company.pk,
                payload=dict(id=key, note="Review"),
            )


def test_departure_recovery_and_payment(call, world, draft, departed):
    day = today(world.company)
    last, policy = departed
    with tenant_context(world.tenant.pk):
        verifier = User.objects.create_user(username="verifier", tenant=world.tenant, role=Role.HR, password=None)
        month = last.replace(day=1)
        period = m.PayrollPeriod.objects.create(company=world.company, month=month, status="open")
        bonus = m.PayrollInput.objects.create(
            employee=world.emp,
            period=period,
            name="Final bonus",
            kind="bonus-incentives",
            amount=100,
            reference="Bonus",
            status="approved",
            author=world.hr.user.pk,
        )
        loan = m.EmployeeLoan.objects.create(
            employee=world.emp,
            reference="Loan",
            first=month,
            principal=800,
            installment=100,
            status="approved",
            author=world.hr.user.pk,
        )
        prior = m.PayrollPeriod.objects.create(
            company=world.company, month=(month - timedelta(days=1)).replace(day=1), status="closed"
        )
        m.LoanInstallment.objects.create(loan=loan, period=prior, amount=200)
    call(28, "input", case=draft, title="Advance", direction="recovery", amount="50000", reference="AD1")
    source = call(28)["choices"]["source"][0][0]
    call(28, "approve_input", source=source, user=world.admin)
    call(28, "calculate", case=draft, policy=policy, note="Review")
    row = call(28)["rows"][0]
    key = row["id"]
    assert row["net"].startswith("-")
    salary = call(29, "breakdown", id=key)["items"]
    assert sum(line["title"] == "Final bonus" for line in salary) == 1
    assert not any(line["title"].startswith("EMI ") for line in salary)
    assert call(33, "breakdown", id=key)["items"][0]["amount"] == "600.00"
    with tenant_context(world.tenant.pk):
        assert not employees(world.company, month).filter(pk=world.emp.pk).exists()
        assert not payroll_inputs(period).filter(pk=bonus.pk).exists()
    call(34, "review", id=key, note="Review", expected=403)
    with tenant_context(world.tenant.pk):
        entry = m.Attendance.objects.get(employee=world.emp, date=last)
        entry.work_minutes += 12
        entry.save()
        with pytest.raises(DomainError, match="Inputs changed"):
            execute(
                actor=world.admin,
                resource=MENUS[CODES[34]][0],
                menu=CODES[34],
                op="review",
                company=world.company.pk,
                payload={"id": key, "note": "Stale"},
            )
    call(28, "revise", id=key, policy=policy, note="Refresh")
    row = call(28)["rows"][0]
    key = row["id"]
    assert row["version"] == 2
    call(34, "review", id=key, note="Review", user=world.admin)
    call(34, "verify", id=key, note="Verified", user=verifier)
    call(34, "approve", id=key, note="Approved", user=world.admin)
    call(
        35,
        "record",
        settlement=key,
        amount=row["net"][1:],
        paid=str(day),
        mode="recovery",
        reference="Receipt",
        details="Received",
        pdf=PDF,
        user=verifier,
    )
    payment = call(35)["rows"][0]["id"]
    with tenant_context(world.tenant.pk), pytest.raises(DomainError, match="Final settlement payment"):
        request_cash(
            actor=world.hr.user,
            employee=world.emp,
            leave_type=m.LeaveType.objects.get(code="CL"),
            days=1,
            reason="Late request",
            confirmed=True,
        )
    call(35, "match", id=payment, note="Own", user=verifier, expected=403)
    call(35, "reject", id=payment, note="Own", user=verifier, expected=403)
    call(35, "reject", id=payment, note="Incorrect reference", user=world.admin)
    assert call(35)["rows"][0]["status"] == "voided"

    def cannot_change(entry, op):
        with tenant_context(world.tenant.pk), pytest.raises(DomainError):
            execute(
                actor=world.admin,
                resource=MENUS[CODES[35]][0],
                menu=CODES[35],
                op=op,
                company=world.company.pk,
                payload=dict(id=entry, note="Retry"),
            )

    cannot_change(payment, "reject")
    cannot_change(payment, "match")
    with tenant_context(world.tenant.pk), pytest.raises(DomainError, match="Duplicate payment"):
        execute(
            actor=verifier,
            resource=MENUS[CODES[35]][0],
            menu=CODES[35],
            op="record",
            company=world.company.pk,
            payload=dict(
                settlement=key, amount="1", paid=str(day), mode="recovery", reference="receipt", details="Again"
            ),
        )
    call(
        35,
        "record",
        settlement=key,
        amount=row["net"][1:],
        paid=str(last),
        mode="recovery",
        reference="Corrected receipt",
        details="Replacement",
        user=verifier,
    )
    replacement = next(item["id"] for item in call(35)["rows"] if item["status"] == "pending")
    call(35, "match", id=replacement, note="Matched", user=world.admin)
    cannot_change(replacement, "reject")

    def payment_statuses(**dates):
        result = call(41, "export", report="Payments", format="Excel", **dates)
        book = load_workbook(BytesIO(b64decode(result["data"])))
        return [values[-1] for values in book.active.iter_rows(min_row=2, values_only=True)]

    assert payment_statuses(from_date=str(last), to_date=str(last)) == ["matched"]
    assert payment_statuses(to_date=str(last)) == ["matched"]
    assert payment_statuses(from_date=str(day)) == ["voided"]
    assert call(28)["rows"][0]["status"] == "closed"
    assert call(40)["rows"][0]["status"] == "closed"
    with tenant_context(world.tenant.pk):
        bonus.refresh_from_db()
        loan.refresh_from_db()
        assert bonus.status == loan.status == "settled"


@pytest.mark.parametrize("index", [*range(9), 15, 16, 17, 18, 34, 35, 39, 41])
def test_employee_denied_management(call, world, index):
    call(index, user=world.emp.user, expected=403)


@pytest.mark.parametrize("index", range(len(CODES)))
def test_unknown_company(world, index):
    menu = CODES[index]
    with tenant_context(world.tenant.pk), pytest.raises(DomainError):
        execute(actor=world.hr.user, menu=menu, resource=MENUS[menu][0], op="read", company=uuid4())


def test_report_exports(call):
    names = call(41)["choices"]["report"]
    assert len(names) == 20
    for name, _ in names:
        assert call(41, "export", report=name, format="Excel")["filename"].endswith(".xlsx")


@pytest.mark.parametrize("draft", ["Yes"], indirect=True)
def test_interview_privacy(call, world, draft):
    submit(call, world, draft, today(world.company))
    row = call(26, user=world.emp.user)["rows"][0]
    call(26, "answer", id=row["id"], user=world.emp.user, answers={row["questions"][0]["id"]: "Restricted response"})
    assert "Restricted response" in call(26)["rows"][0]["answers"]
    assert "Restricted response" not in str(call(40))
    assert "Restricted response" not in str(call(26, user=world.emp2.user))
    call(26, "review", id=row["id"], note="Received")


def test_documents_and_early_closure(call, world, draft, monkeypatch):
    submit(call, world, draft, today(world.company))
    closure = call(39)["rows"][0]["id"]
    with tenant_context(world.tenant.pk), pytest.raises(DomainError):
        execute(
            actor=world.hr.user,
            menu=CODES[39],
            resource=MENUS[CODES[39]][0],
            op="process",
            company=world.company.pk,
            payload=dict(id=closure, note="Early"),
        )
    template = master(call, world, 8, document="acceptance", body="Dear {employee}", signatory="HR")
    monkeypatch.setattr("modules.hrms.services.exit_document.render", lambda title, lines: b"doc")
    for _ in range(2):
        call(27, "issue", case=draft, template=template)
    rows = call(27)["rows"]
    assert [r["status"] for r in rows] == ["issued", "superseded"]
    assert call(27, "download", id=rows[0]["id"])["data"] == b64encode(b"doc").decode()
