from dataclasses import dataclass
from datetime import date
from uuid import UUID

from django.db import transaction

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from modules.hrms import models as m
from modules.hrms.selectors.company_policy import staff
from modules.hrms.services.compliance_document import protect

# Commands with + are personal, @ requires ownership or company management.
MENUS = {
    "engagement-category-master": (
        "engagement-masters",
        [
            "create code title details? effective",
            "edit id title details? effective",
            "deactivate id",
            "history id",
        ],
    ),
    "event-type-master": (
        "engagement-masters",
        [
            "create code title details? effective",
            "edit id title details? effective",
            "deactivate id",
            "history id",
        ],
    ),
    "expense-category-master": (
        "engagement-masters",
        [
            "create code title details? effective",
            "edit id title details? effective",
            "deactivate id",
            "history id",
        ],
    ),
    "reward-recognition-master": (
        "engagement-masters",
        [
            "create code title details? effective",
            "edit id title details? effective",
            "deactivate id",
            "history id",
        ],
    ),
    "engagement-policy": (
        "engagement-masters",
        [
            "create code title details? effective ceiling month minimum",
            "edit id title details? effective ceiling month minimum",
            "deactivate id",
            "history id",
        ],
    ),
    "engagement-dashboard": ("engagement-dashboard", []),
    "annual-budgets": (
        "engagement-budgets",
        [
            "create code policy start headcount payroll rate base reserve",
            "adjust id headcount payroll rate base reserve",
            "line id category title basis quantity price frequency note?",
            "submit id",
            "close id",
            "history id",
        ],
    ),
    "monthly-budget-allocation": (
        "engagement-allocations",
        [
            "change id quantity price frequency",
            "allocate id months",
        ],
    ),
    "budget-approval": (
        "engagement-budget-approvals",
        [
            "review id",
            "approve id",
            "return id note",
            "reject id note",
            "history id",
        ],
    ),
    "budget-revision": (
        "engagement-revisions",
        [
            "revise id note",
            "history id",
        ],
    ),
    "events": (
        "engagement-events",
        [
            "create code title details line kind start_time end_time deadline venue "
            "organizer capacity estimate scope value?",
            "approve id",
            "publish id",
            "cancel id note",
            "close id",
            "history id",
        ],
    ),
    "engagement-calendar": ("engagement-calendar", []),
    "festival-planning": (
        "engagement-events",
        [
            "create code title details line kind start_time end_time deadline venue "
            "organizer capacity estimate scope value?",
            "approve id",
            "publish id",
            "cancel id note",
            "close id",
            "history id",
        ],
    ),
    "event-registration": (
        "engagement-registrations",
        [
            "+register id",
            "+cancel id",
        ],
    ),
    "event-attendance": (
        "engagement-attendance",
        [
            "@present id",
            "@absent id",
        ],
    ),
    "event-feedback": (
        "engagement-feedback",
        [
            "+feedback id score feedback",
        ],
    ),
    "expenses": (
        "engagement-expenses",
        [
            "@submit event expense_category code vendor invoice incurred billed amount pdf note?",
            "@download id",
            "@history id",
        ],
    ),
    "expense-approval": (
        "engagement-expense-approvals",
        [
            "approve id approved note?",
            "reject id note",
            "pay id payment paid",
            "download id",
            "history id",
        ],
    ),
    "budget-vs-actual": ("engagement-dashboard", []),
    "announcements-circulars": (
        "engagement-announcements",
        [
            "create title details start end scope value? priority? pdf?",
            "publish id",
            "archive id",
            "+read_notice id",
            "+download id",
        ],
    ),
    "birthdays-work-anniversaries": (
        "engagement-celebrations",
        [
            "+preferences birthday anniversary",
        ],
    ),
    "rewards-recognition": (
        "engagement-recognition",
        [
            "+nominate employee reward details pdf?",
            "download id",
            "review id",
            "approve id",
            "reject id note",
            "+certificate id",
        ],
    ),
    "employee-appreciation": (
        "engagement-appreciation",
        [
            "+appreciate employee details",
            "approve id",
            "reject id note",
        ],
    ),
    "surveys-polls": (
        "engagement-surveys",
        [
            "create title start end scope value? anonymous",
            "question id question_title question_type options?",
            "publish id",
            "close id",
            "+respond id answers",
            "results id",
        ],
    ),
    "suggestion-box": (
        "engagement-suggestions",
        [
            "+suggest title details anonymous",
            "respond id response",
            "accept id response",
            "reject id response",
            "complete id response",
        ],
    ),
    "employee-welfare": (
        "engagement-welfare",
        [
            "create title details start end scope value?",
            "+request id details pdf?",
            "approve id response",
            "reject id response",
            "close id response",
            "+download id",
        ],
    ),
    "engagement-reports": (
        "engagement-reports",
        [
            "export report format financial_year? from_date? to_date? department? category? status?",
        ],
    ),
}
CODES = tuple(MENUS)
MASTERS = (
    m.EngagementCategory,
    m.EngagementEventType,
    m.EngagementExpenseCategory,
    m.EngagementRewardType,
    m.EngagementPolicy,
)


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
    record_audit(actor=actor, action="engagement_" + action, entity_type=row._meta.label, entity_id=row.pk)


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

    def employee(self, key="employee"):
        return find(self.staff, self.data[key])

    def master(self, model, key):
        return find(self.rows(model).filter(active=True, effective__lte=self.day), self.data[key])

    def pick(self, keys):
        return {k: self.data[k] for k in keys.split() if k in self.data}

    def save(self, row, action=None, private=False):
        row.save()
        action = action or self.op
        if private:
            audit(self.actor, self.company, action)
            return row
        audit(self.actor, row, action)
        event = m.EngagementApprovalHistory.objects.create(
            company=self.company,
            target=row.pk,
            actor=self.actor.pk,
            action=action,
            note=protect(self.data.get("note", "")),
        )
        audit(self.actor, event, "history")
        return row


@transaction.atomic
def handle(*, ctx):
    model = MASTERS[ctx.index]
    rows = ctx.rows(model)
    d = ctx.data
    if ctx.op == "create":
        code = d["code"].upper()
        check(len(code) <= 180 and not rows.filter(code=code).exists(), "Use a unique code.")
        row = model(company=ctx.company, code=code)
    else:
        row = find(rows, d["id"])
        check(row.active)
    if ctx.op == "deactivate":
        row.active = False
    else:
        row.title = d["title"]
        row.details = d.get("details", "")
        row.effective = d["effective"]
        if ctx.index == 4:
            check(1 <= d["month"] <= 12 and 3 <= d["minimum"] <= 10000, "Check starting month and survey minimum.")
            row.month, row.ceiling, row.minimum = d["month"], d["ceiling"], d["minimum"]
    ctx.save(row)
