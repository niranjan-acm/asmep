from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from django.db import transaction
from django.db.models import Q

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from modules.hrms import models as m
from modules.hrms.selectors.company_policy import staff
from modules.hrms.services.compliance_document import protect

# + personal actions, @ assigned actions. Unmarked commands require company management.
MENUS = {
    "separation-type-master": (
        "exit-masters",
        [
            "create code title effective kind notice mandatory interview management",
            "revise id title effective kind notice mandatory interview management",
            "approve id",
            "deactivate id",
            "history id",
        ],
    ),
    "separation-reason-master": (
        "exit-masters",
        [
            "create code title effective type_id",
            "revise id title effective type_id",
            "approve id",
            "deactivate id",
            "history id",
        ],
    ),
    "notice-period-policy": (
        "exit-masters",
        [
            "create code title effective days counting basis divisor",
            "revise id title effective days counting basis divisor",
            "approve id",
            "deactivate id",
            "history id",
        ],
    ),
    "exit-checklist-master": (
        "exit-masters",
        [
            "create code title effective mandatory due_days",
            "revise id title effective mandatory due_days",
            "approve id",
            "deactivate id",
            "history id",
        ],
    ),
    "clearance-department-master": (
        "exit-masters",
        [
            "create code title effective category mandatory due_days",
            "revise id title effective category mandatory due_days",
            "approve id",
            "deactivate id",
            "history id",
        ],
    ),
    "exit-interview-questionnaire": (
        "exit-masters",
        [
            "create code title effective question_type options?",
            "revise id title effective question_type options?",
            "approve id",
            "deactivate id",
            "history id",
        ],
    ),
    "ff-settlement-policy": (
        "exit-masters",
        [
            "create code title effective gratuity",
            "revise id title effective gratuity",
            "approve id",
            "deactivate id",
            "history id",
        ],
    ),
    "gratuity-configuration": (
        "exit-masters",
        [
            "create code title effective service_days divisor factor ceiling",
            "revise id title effective service_days divisor factor ceiling",
            "approve id",
            "deactivate id",
            "history id",
        ],
    ),
    "exit-document-template": (
        "exit-masters",
        [
            "create code title effective document body signatory",
            "revise id title effective document body signatory",
            "approve id",
            "deactivate id",
            "history id",
        ],
    ),
    "exit-dashboard": ("exit-dashboard", []),
    "resignation": (
        "exit-resignations",
        [
            "+download id",
            "+draft kind reason policy submitted requested details email? phone? pdf?",
            "+submit id",
            "+resubmit id requested details",
            "+history id",
        ],
    ),
    "resignation-approval": (
        "exit-approvals",
        [
            "download id",
            "@recommend id note",
            "endorse id last note",
            "approve id last note",
            "return id note",
            "reject id note",
            "@retain id note",
            "history id",
        ],
    ),
    "resignation-withdrawal": (
        "exit-withdrawals",
        [
            "+withdraw id note",
            "approve id note",
            "reject id note",
        ],
    ),
    "notice-period": (
        "exit-notice-periods",
        [
            "+history id",
        ],
    ),
    "notice-period-waiver": (
        "exit-notice-adjustments",
        [
            "+request case requested waiver note",
            "approve id note",
            "reject id note",
        ],
    ),
    "termination": (
        "exit-separations",
        [
            "initiate employee kind reason policy submitted requested details email? phone? pdf?",
            "history id",
        ],
    ),
    "retirement": (
        "exit-separations",
        [
            "initiate employee kind reason policy submitted requested details email? phone? pdf?",
            "history id",
        ],
    ),
    "absconding": (
        "exit-separations",
        [
            "initiate employee kind reason policy submitted requested details email? phone? pdf?",
            "history id",
        ],
    ),
    "contract-expiry": (
        "exit-separations",
        [
            "initiate employee kind reason policy submitted requested details email? phone? pdf?",
            "history id",
        ],
    ),
    "exit-checklist": (
        "exit-checklists",
        [
            "assign id owner",
            "@submit id note pdf?",
            "clear id note",
            "exempt id note",
            "@download id",
        ],
    ),
    "handover": (
        "exit-handovers",
        [
            "@create case title recipient due details pdf?",
            "@accept id note",
            "@resubmit id details pdf?",
            "@return id note",
            "approve id note",
            "@download id",
        ],
    ),
    "knowledge-transfer": (
        "exit-handovers",
        [
            "@create case title recipient due details pdf?",
            "@accept id note",
            "@resubmit id details pdf?",
            "@return id note",
            "approve id note",
            "@download id",
        ],
    ),
    "project-handover": (
        "exit-project-handovers",
        [
            "@create case title project recipient due details pdf?",
            "@accept id note",
            "@resubmit id details pdf?",
            "@return id note",
            "approve id note",
            "@download id",
        ],
    ),
    "clearance": (
        "exit-clearances",
        [
            "assign id owner",
            "@clear id note pdf?",
            "@outstanding id amount note pdf?",
            "approve id note",
            "exempt id note",
            "@download id",
        ],
    ),
    "it-asset-clearance": (
        "exit-asset-clearances",
        [
            "assign id owner",
            "@clear id note pdf?",
            "@outstanding id amount note pdf?",
            "approve id note",
            "exempt id note",
            "@download id",
        ],
    ),
    "finance-clearance": (
        "exit-finance-clearances",
        [
            "assign id owner",
            "@clear id note pdf?",
            "@outstanding id amount note pdf?",
            "approve id note",
            "exempt id note",
            "@download id",
        ],
    ),
    "exit-interview": (
        "exit-interviews",
        [
            "+answer id answers",
            "review id note",
        ],
    ),
    "no-dues-certificate": (
        "exit-documents",
        [
            "issue case template",
            "+download id",
        ],
    ),
    "final-settlement": (
        "exit-settlements",
        [
            "calculate case policy gratuity_policy? note",
            "input case title reference direction amount pdf?",
            "source_file source",
            "approve_input source",
            "reject_input source",
            "revise id policy gratuity_policy? note",
            "+breakdown id",
            "history id",
        ],
    ),
    "pending-salary": (
        "exit-salary",
        [
            "breakdown id",
        ],
    ),
    "exit-leave-encashment": (
        "exit-encashment",
        [
            "breakdown id",
        ],
    ),
    "gratuity-calculation": (
        "exit-gratuity",
        [
            "breakdown id",
        ],
    ),
    "notice-pay-recovery": (
        "exit-recoveries",
        [
            "breakdown id",
        ],
    ),
    "loan-advance-recovery": (
        "exit-recoveries",
        [
            "breakdown id",
        ],
    ),
    "settlement-approval": (
        "exit-settlement-approvals",
        [
            "review id note",
            "verify id note",
            "approve id note",
            "return id note",
            "breakdown id",
            "history id",
        ],
    ),
    "settlement-payment": (
        "exit-payments",
        [
            "record settlement amount paid mode reference details pdf?",
            "match id note",
            "reject id note",
            "download id",
        ],
    ),
    "relieving-letter": (
        "exit-documents",
        [
            "issue case template",
            "+download id",
        ],
    ),
    "experience-certificate": (
        "exit-documents",
        [
            "issue case template",
            "+download id",
        ],
    ),
    "settlement-statement": (
        "exit-documents",
        [
            "issue case template",
            "+download id",
        ],
    ),
    "employee-account-closure": (
        "exit-access-closures",
        [
            "process id note",
        ],
    ),
    "exit-history": (
        "exit-history",
        [
            "+history id",
        ],
    ),
    "exit-reports": (
        "exit-reports",
        [
            "export report from_date? to_date? department? employee? kind? status? format",
        ],
    ),
}
CODES = tuple(MENUS)
MASTERS = (
    m.SeparationType,
    m.SeparationReason,
    m.NoticePeriodPolicy,
    m.ExitChecklistMaster,
    m.ClearanceDepartment,
    m.ExitInterviewQuestion,
    m.SettlementPolicy,
    m.GratuityConfiguration,
    m.ExitDocumentTemplate,
)
KINDS = ["resignation", "termination", "retirement", "absconding", "contract", "mutual", "death", "probation"]
DOCUMENTS = [
    "acknowledgement",
    "acceptance",
    "waiver",
    "termination",
    "retirement",
    "no_dues",
    "relieving",
    "experience",
    "statement",
]
OPTIONS = {
    "kind": KINDS,
    "counting": ["next_day", "inclusive"],
    "basis": ["basic", "gross"],
    "category": ["manager", "project", "it", "administration", "finance", "hr", "stores", "other"],
    "document": DOCUMENTS,
    "direction": ["earning", "recovery"],
    "format": ["Excel", "PDF"],
    "mode": ["bank", "NEFT", "RTGS", "IMPS", "cheque", "other", "recovery"],
    "question_type": ["text", "single", "multiple", "rating", "yes_no"],
    **dict.fromkeys(["mandatory", "notice", "interview", "management", "gratuity"], ["Yes", "No"]),
}


def check(condition, message="Check the record and its current status."):
    if not condition:
        raise DomainError(message)


def permit(condition):
    if not condition:
        raise PermissionDeniedError("Access denied.")


def uid(value):
    try:
        return UUID(str(value))
    except ValueError as exc:
        raise DomainError("Select a valid record.") from exc


def find(rows, value):
    row = rows.filter(pk=uid(value)).first()
    check(row, "Record unavailable.")
    return row


def audit(actor, row, action):
    record_audit(actor=actor, action="exit_" + action, entity_type=row._meta.label, entity_id=row.pk)


@dataclass
class Context:
    actor: object
    company: m.Company
    day: date
    me: m.Employee | None
    manager: bool
    index: int
    op: str
    data: dict

    def rows(self, model):
        return model.objects.filter(company=self.company)

    @property
    def staff(self):
        return staff(self.company, self.day)

    def active(self, index):
        rows = self.rows(MASTERS[index]).filter(approved__isnull=False, effective__lte=self.day)
        latest = {}
        for row in rows.order_by("version"):
            latest[row.code] = row
        return rows.filter(pk__in=[r.pk for r in latest.values() if r.active])

    def master(self, index, key):
        return find(self.active(index), self.data[key])

    def independent(self, case):
        permit(case.employee.user_id != self.actor.pk)

    def save(self, row, action=None, before="", note=None):
        row.save()
        action = action or self.op
        audit(self.actor, row, action)
        item = m.ExitApprovalHistory.objects.create(
            company=self.company,
            target=row.pk,
            actor=self.actor.pk,
            action=action,
            before=before,
            after=getattr(row, "status", ""),
            note=protect(self.data.get("note", "") if note is None else note),
        )
        audit(self.actor, item, "history")
        return row


def cases(ctx):
    rows = ctx.rows(m.EmployeeSeparation)
    if ctx.manager:
        return rows
    if ctx.index == 11:
        return rows.filter(employee__reports_to=ctx.me)
    if ctx.index in (20, 21, 22):
        return rows.filter(Q(employee=ctx.me) | Q(employee__reports_to=ctx.me))
    return rows.filter(employee=ctx.me)


@transaction.atomic
def handle(*, ctx):
    d = ctx.data
    model = MASTERS[ctx.index]
    rows = ctx.rows(model)
    if ctx.op != "create":
        row = find(rows, d["id"])
        check(row.active)
        if ctx.op == "deactivate":
            row.active = False
            ctx.save(row)
            return
        if ctx.op == "approve":
            permit(row.author != ctx.actor.pk)
            check(not row.approved)
            row.approved = ctx.actor.pk
            ctx.save(row)
            return
        code = row.code
        version = rows.filter(code=code).count() + 1
    else:
        code = d["code"].upper()
        check(len(code) <= 180 and not rows.filter(code=code).exists(), "Duplicate code.")
        version = 1
    if ctx.index == 2:
        check(d["days"] <= 3650, "Notice cannot exceed 3650 days.")
    if ctx.index == 1:
        ctx.master(0, "type_id")
    if ctx.index in (2, 7):
        check(Decimal(d["divisor"]) > 0, "Enter a positive divisor.")
    if ctx.index == 7:
        check(Decimal(d["factor"]) > 0)
    if ctx.index == 5 and d["question_type"] in ("single", "multiple"):
        check(
            len({v.strip() for v in d.get("options", "").split(",") if v.strip()}) >= 2
            and "|" not in d.get("options", ""),
            "Enter comma-separated options.",
        )
    settings = {k: v for k, v in d.items() if k not in ("id", "title", "code", "effective")}
    ctx.save(
        model(
            company=ctx.company,
            code=code,
            title=d["title"],
            version=version,
            author=ctx.actor.pk,
            effective=d["effective"],
            settings=settings,
        )
    )
