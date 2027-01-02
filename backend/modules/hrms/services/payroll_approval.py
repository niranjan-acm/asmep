from django.db import transaction
from django.utils import timezone

from kernel.common.exceptions import PermissionDeniedError
from kernel.events.publisher import publish
from modules.hrms.access import payroll_access
from modules.hrms.models import Company, Employee, PayrollApprovalHistory, PayrollPeriod, PayrollRun
from modules.hrms.services import payroll_adjustment, payroll_master, payroll_payment, payroll_salary
from modules.hrms.services.payroll_master import INPUTS, MASTERS, audit, item, require
from modules.hrms.services.payroll_period import generate, slips, verify

MENU = {
    "open": "payroll-period",
    "generate": "monthly-salary",
    "review": "payroll-verification",
    "return": "payroll-approval",
    "approve": "payroll-approval",
    "publish": "payroll-approval",
    "prepare": "bank-payment",
    "match": "payment-reconciliation",
    "close": "payroll-closing",
    "reopen": "payroll-closing",
}
APPROVALS = {"approve", "publish", "return", "approve_rule", "match", "close", "reopen"}


def authorize(actor, op, menu):
    groups = {
        "rule": MASTERS,
        "salary": ("ctc", "salary-revisions"),
        "input": (*INPUTS, "loans-advances"),
    }
    if op in MENU:
        require(menu == MENU[op], "Choose the correct payroll page.")
    else:
        require(menu in groups.get(op.split("_")[-1], ()), "Unsupported payroll action.")
    action = "approve" if op in APPROVALS or op.startswith(("approve_", "reject_")) else "add"
    if not payroll_access(actor, menu=menu, action=action):
        raise PermissionDeniedError("Payroll permission required.")


def record(actor, period, op, reason):
    period.save()
    audit(actor, period, op)
    entry = PayrollApprovalHistory.objects.create(
        period=period, actor=actor.pk, action=op, reason=reason, version=period.version
    )
    audit(actor, entry, "record_payroll_decision")


@transaction.atomic
def advance(*, actor, period, op, version, reason):
    authorize(actor, op, MENU[op])
    Company.objects.select_for_update().get(pk=period.company_id)
    period = PayrollPeriod.objects.select_for_update().get(pk=period.pk)
    require(version == period.version, "Reload the current run.")
    run = PayrollRun.objects.filter(period=period, version=version).first()
    require(run, "Generate a payroll run first.")
    if op in ("return", "reopen"):
        require(reason and period.status in ("draft", "reviewed", "approved"), "Only unpublished runs can reopen.")
        period.status = "open"
        run.status = "returned"
    else:
        transitions = {
            "review": ("draft", "reviewed"),
            "approve": ("reviewed", "approved"),
            "publish": ("approved", "published"),
        }
        before, after = transitions[op]
        require(period.status == before, "Invalid payroll transition.")
        verify(period, run)
        if op == "review":
            period.reviewer = actor.pk
        elif op == "approve":
            require(actor.pk not in (period.maker, period.reviewer), "A separate Finance approver is required.")
            period.approver = actor.pk
        else:
            payroll_adjustment.settle_comp(actor, period)
            now = timezone.now()
            for slip in slips(period).select_for_update():
                slip.status, slip.published_at = "published", now
                slip.save()
                audit(actor, slip, "publish_payslip")
                event = {"payslip_id": str(slip.pk), "employee_id": str(slip.employee_id)}
                publish("hrms.payslip.published.v1", event)
        period.status = run.status = after
    run.save()
    audit(actor, run, op)
    record(actor, period, op, reason)


@transaction.atomic
def execute(*, actor, data):
    op, menu, month = data["op"], data["menu"], data["month"]
    authorize(actor, op, menu)
    company = item(Company.objects.select_for_update(), data["company"])
    if op in ("rule", "approve_rule", "reject_rule"):
        fn = payroll_master.propose_rule if op == "rule" else payroll_master.approve_rule
        return fn(actor, company, data)
    if op in ("salary", "input"):
        employee = item(
            Employee.objects.filter(company=company, profile_status="active", is_deleted=False), data.get("employee")
        )
        from modules.hrms.models import FinalSettlement

        require(
            not FinalSettlement.objects.filter(case__employee=employee).exclude(status="superseded").exists(),
            "Reconcile this employee through Final Settlement.",
        )
        if op == "salary":
            return payroll_salary.propose_salary(actor, employee, data)
    if op in ("approve_salary", "reject_salary"):
        return payroll_salary.decide_salary(actor, company, data)
    period = PayrollPeriod.objects.filter(company=company, month=month).first()
    if op == "open":
        require(not period, "This company month already exists.")
        require(not PayrollPeriod.objects.filter(company=company, month__gt=month).exists(), "Open months in order.")
        period = PayrollPeriod(company=company, month=month, status="open")
        require(not slips(period).filter(status="published").exists(), "Existing published month.")
    else:
        require(period and period.version == data["version"], "Open or reload this payroll period.")
        if op in ("review", "return", "reopen", "approve", "publish"):
            return advance(actor=actor, period=period, op=op, version=data["version"], reason=data["reason"])
        if op in ("input", "approve_input", "reject_input"):
            require(period.status in ("open", "draft"), "Reopen before changing inputs.")
            if op == "input":
                payroll_adjustment.submit(actor, period, employee, data)
            else:
                payroll_adjustment.decide(actor, period, data)
            period.status = "open"
        elif op == "generate":
            generate(actor, period)
        elif op == "prepare":
            payroll_payment.prepare(actor, period, data["reference"])
        elif op == "match":
            payroll_payment.reconcile(actor, period, data)
        elif op == "close":
            payroll_payment.close(actor, period)
    record(actor, period, op, data["reason"])
