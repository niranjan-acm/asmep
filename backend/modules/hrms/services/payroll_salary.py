from decimal import Decimal

from modules.hrms.models import OnboardingCase, SalaryRevision
from modules.hrms.services.payroll_master import audit, item, plain, require, rules
from modules.hrms.services.payroll_service import set_salary_structure


def current_proposal(employee):
    case = OnboardingCase.objects.filter(employee=employee).select_related("offer__proposal").first()
    proposal = case.offer.proposal if case and case.offer_id else None
    require(
        proposal and proposal.finalized_at and not proposal.superseded_at and not proposal.is_deleted,
        "A current finalized offer proposal is required.",
    )
    return proposal


def propose_salary(actor, employee, data):
    effective = data["effective"]
    require(effective >= employee.date_of_joining, "Salary cannot precede actual joining.")
    basic, lines, proposal = data["amount"], data["components"], None
    if data["source"] == "ctc":
        proposal = current_proposal(employee)
        monthly = proposal.snapshot["monthly"]
        basic = Decimal(monthly["basic_da"])
        lines = [
            {"name": key.title(), "kind": "earning", "calc_type": "fixed", "value": monthly[key]}
            for key in ("hra", "medical", "conveyance", "flexi")
            if Decimal(monthly[key])
        ]
        require(
            basic + sum(Decimal(v["value"]) for v in lines) == Decimal(monthly["gross"]),
            "Reconcile the offer components against monthly gross.",
        )
    if data["source"] == "template":
        template = next(
            (
                r
                for r in rules(employee.company, effective)
                if r.category == "salary-structure-template" and r.pk == data.get("id")
            ),
            None,
        )
        require(template, "Select an approved template effective at joining or revision.")
        basic, lines = Decimal(template.settings["amount"]), template.settings["components"]
    require(basic > 0 and data["reason"], "Enter basic salary and a reason.")
    require(
        not SalaryRevision.objects.filter(employee=employee, effective=effective).exclude(status="rejected").exists(),
        "Review the existing salary revision for this date.",
    )
    require(
        not employee.salary_structures.filter(effective_from=effective).exists(),
        "Salary already assigned on this date.",
    )
    revision = SalaryRevision.objects.create(
        employee=employee,
        effective=effective,
        basic=basic,
        components=plain(lines),
        proposal=proposal,
        reason=data["reason"],
        author=actor.pk,
        status="pending",
    )
    audit(actor, revision, "propose_salary")


def decide_salary(actor, company, data):
    row = item(SalaryRevision.objects.filter(employee__company=company, status="pending"), data["id"])
    require(actor.pk not in (row.author, row.employee.user_id), "An independent salary approver is required.")
    if data["op"] == "approve_salary":
        if row.proposal_id:
            require(current_proposal(row.employee).pk == row.proposal_id, "The finalized proposal has changed.")
        row.structure = set_salary_structure(
            actor=actor,
            employee=row.employee,
            approved=True,
            effective_from=row.effective,
            basic=row.basic,
            components=[dict(line, value=Decimal(line["value"])) for line in row.components],
        )
        row.status = "approved"
    else:
        row.status = "rejected"
    row.approver = actor.pk
    row.save()
    audit(actor, row, data["op"])
