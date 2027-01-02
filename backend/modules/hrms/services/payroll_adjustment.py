from decimal import Decimal

from modules.hrms.access import is_hr
from modules.hrms.models import Attendance, CompOffRequest, EmployeeLoan, LeaveBalance, LeaveEncashment, PayrollInput
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.leave_ledger import post
from modules.hrms.services.leave_policy import period_for
from modules.hrms.services.payroll_master import CATEGORIES, INPUTS, audit, item, require, rules


def comp_rate(period):
    policies = rules(period.company, period.month)
    return next((Decimal(r.settings["amount"]) for r in policies if r.category == "payroll-policy"), Decimal(0))


def check_comp(comp, period):
    require(comp.status == "approved" and comp.worked < today(period.company), "Select an approved comp-off.")
    require(not comp.expiry or comp.expiry >= today(period.company), "Comp-off has expired.")
    period_for(period.company, comp.worked)
    balance = LeaveBalance.objects.select_for_update().get(pk=comp.balance_id)
    require(not balance.pending and balance.available >= comp.days, "Resolve pending or used comp-off credits.")
    older = CompOffRequest.objects.filter(balance=balance, worked__lt=comp.worked, status__in=["approved", "expired"])
    require(balance.used == sum(r.days - r.expired for r in older), "Choose the oldest fully unused credit.")
    overtime = Attendance.objects.filter(employee=comp.employee, date=comp.worked, approved_overtime__gt=0)
    require(not overtime.exists(), "Overtime already paid or approved.")
    rate = comp_rate(period)
    require(rate > 0, "Comp-off payment is disabled by payroll policy.")
    return balance, (rate * comp.days).quantize(Decimal("0.01"))


def settle_comp(actor, period):
    from modules.hrms.services.payroll_period import payroll_inputs

    settle_credits(actor=actor, period=period, entries=payroll_inputs(period))


def settle_credits(*, actor, period, entries):
    for row in entries.filter(status="approved", comp__isnull=False):
        balance, amount = check_comp(row.comp, period)
        require(row.amount == amount, "Review the comp-off rate.")
        post(
            balance=balance,
            actor=actor,
            key=f"payroll_comp:{row.comp_id}",
            kind="approved_cash",
            use=row.comp.days,
        )


def submit(actor, period, employee, data):
    menu = data["menu"]
    amount, reference = data["amount"], data["reference"]
    require(menu in (*INPUTS, "loans-advances"), "Choose a payroll input.")
    if menu in CATEGORIES:
        choices = [r for r in rules(period.company, period.month) if r.category == CATEGORIES[menu]]
        if choices:
            selected = next((r for r in choices if r.pk == data.get("id")), None)
            require(selected, "Select an approved category.")
            cap = selected.settings["amount"]
            require(not Decimal(cap) or amount <= Decimal(cap), "Amount exceeds the category limit.")
            if menu != "loans-advances":
                data["name"] = selected.name
    if menu == "loans-advances":
        require(reference and amount >= data["installment"] > 0, "Enter a reference, principal and valid EMI.")
        require(not EmployeeLoan.objects.filter(employee=employee, reference=reference).exists(), "Duplicate loan.")
        row = EmployeeLoan.objects.create(
            employee=employee,
            first=period.month,
            principal=amount,
            installment=data["installment"],
            reference=reference,
            status="pending",
            author=actor.pk,
        )
    else:
        cash = comp = None
        name = data["name"]
        if menu == "payroll-encashment" and data["source"] == "comp":
            comp = item(CompOffRequest.objects.filter(employee=employee), data.get("id"))
            _, amount = check_comp(comp, period)
            name, reference = "Comp-off payment", f"comp:{comp.pk}"
        elif menu == "payroll-encashment":
            cash = item(LeaveEncashment.objects.filter(employee=employee, status="approved"), data.get("id"))
            name, amount, reference = "Leave encashment", cash.amount, f"leave:{cash.pk}"
            require(not PayrollInput.objects.filter(cash=cash).exclude(status="rejected").exists(), "Already linked.")
        require(reference and name and amount > 0, "Enter a unique reference, name and positive amount.")
        require(
            not PayrollInput.objects.filter(employee=employee, reference=reference).exists(), "Duplicate reference."
        )
        from modules.hrms.models import SettlementSource

        require(
            not SettlementSource.objects.filter(case__employee=employee, reference__iexact=reference)
            .exclude(status="rejected")
            .exists(),
            "Reference already used in final settlement.",
        )
        row = PayrollInput.objects.create(
            employee=employee,
            period=period,
            kind=menu,
            reference=reference,
            name=name,
            amount=amount,
            cash=cash,
            comp=comp,
            status="pending",
            author=actor.pk,
        )
    audit(actor, row, "submit_payroll_input")


def decide(actor, period, data):
    if data["menu"] == "loans-advances":
        rows = EmployeeLoan.objects.filter(employee__company=period.company, first=period.month)
    else:
        rows = PayrollInput.objects.filter(period=period, kind=data["menu"])
    row = item(rows.filter(status="pending"), data["id"])
    require(actor.pk not in (row.author, row.employee.user_id), "An independent reviewer is required.")
    row.reviewer = actor.pk
    row.status = "approved" if data["op"] == "approve_input" else "rejected"
    if getattr(row, "comp_id", None) and row.status == "approved":
        require(is_hr(actor), "HR approval required for comp-off payments.")
        check_comp(row.comp, period)
    if row.status == "rejected" and (getattr(row, "cash_id", None) or getattr(row, "comp_id", None)):
        row.reference = f"rejected:{row.pk}"
    row.save()
    audit(actor, row, data["op"])
