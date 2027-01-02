from datetime import date
from decimal import Decimal

from django.db import transaction

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.tenancy.context import get_current_tenant_id
from modules.hrms.access import is_hr
from modules.hrms.models import (
    Company,
    Employee,
    LeavePeriod,
    LeavePolicy,
    LeavePolicyAssignment,
    LeavePolicyRule,
    LeaveType,
)
from modules.hrms.services.attendance_policy import today

ZERO = Decimal("0")
HALF = Decimal("0.5")


def audit(item, actor, action: str, **changes) -> None:
    record_audit(actor=actor, action=action, entity_type=item._meta.label, entity_id=item.pk, changes=changes)


def require_hr(actor) -> None:
    if not actor.is_active or actor.tenant_id != get_current_tenant_id() or not is_hr(actor):
        raise PermissionDeniedError("Only tenant HR can manage leave settings.")


def lock_company(company: Company) -> None:
    if not Company.objects.select_for_update().filter(pk=company.pk, is_active=True).first():
        raise DomainError("Choose an active company.")


def period_for(company: Company, day: date, *, writable=True) -> LeavePeriod | None:
    period = LeavePeriod.objects.filter(company=company, start__lte=day, end__gte=day).first()
    if not period and writable and LeavePeriod.objects.filter(company=company, start__year=day.year).exists():
        raise DomainError("Choose a date within the configured leave period.")
    if period and period.closed and writable:
        raise DomainError("Leave period closed. Request an adjustment in an open period.")
    return period


def rule_for(employee: Employee, kind: LeaveType, day: date, *, strict=True) -> LeavePolicyRule | None:
    policies = LeavePolicy.objects.filter(company=employee.company, leave_type=kind, effective__lte=day)
    candidates = (
        LeavePolicyAssignment.objects.filter(policy__in=policies)
        .select_related("policy")
        .order_by("-policy__effective", "-policy__version")
    )
    configured = False
    for target in candidates:
        configured = True
        if any(
            getattr(target, key) not in (None, getattr(employee, key))
            for key in ("department_id", "branch_id", "grade_id")
        ):
            continue
        if target.employment and target.employment != employee.employment_type:
            continue
        return LeavePolicyRule.objects.select_related("policy").get(policy=target.policy)
    if configured and strict:
        raise DomainError("No applicable policy for this employee.")
    return None


@transaction.atomic
def create_period(*, actor, company: Company, start: date, end: date):
    require_hr(actor)
    lock_company(company)
    if not 0 <= (end - start).days <= 365 or start.year < 2000 or end.year > 2100:
        raise DomainError("Choose a period of up to one year.")
    if LeavePeriod.objects.filter(company=company, start__lte=end, end__gte=start).exists():
        raise DomainError("Periods cannot overlap.")
    if LeavePeriod.objects.filter(company=company, start__year=start.year).exists():
        raise DomainError("Only one opening per starting year is supported.")
    obj = LeavePeriod.objects.create(company=company, start=start, end=end)
    audit(obj, actor, "create")
    return obj


@transaction.atomic
def activate(*, actor, company: Company, leave_type: LeaveType, **data):
    require_hr(actor)
    lock_company(company)
    effective = data["effective"]
    period = period_for(company, effective)
    if not period or effective < today(company) or not leave_type.is_active:
        raise DomainError("Choose an active type and a current or future date in an open period.")
    if not data.pop("confirmed"):
        raise DomainError("Confirm policy activation.")
    assignment = {k: data.pop(k) for k in ("branch", "grade", "department", "employment")}
    for field in ("branch", "grade", "department"):
        target = assignment[field]
        if target and target.company_id != company.pk:
            raise DomainError("Policy scope must be in the same company.")
    if data["minimum"] <= 0 or data["minimum"] > data["maximum"] or data["quota"] % HALF:
        raise DomainError("Check the day limits and half-day quota.")
    if len(data["stages"]) != len(set(data["stages"])):
        raise DomainError("Each approval stage must be distinct.")
    if data["comp_minutes"] and (data["quota"] or data["frequency"] != "manual" or data["cash_limit"] or data["carry"]):
        raise DomainError("Use a separate manual comp-off type without quota, carry or cash.")
    employment = assignment["employment"]
    if employment and employment not in Employee.EmploymentType.values:
        raise DomainError("Unknown employment category.")
    version = LeavePolicy.objects.filter(company=company, leave_type=leave_type).count() + 1
    policy = LeavePolicy.objects.create(
        company=company, leave_type=leave_type, version=version, effective=data.pop("effective"), name=data.pop("name")
    )
    fields = {key: data.pop(key) for key in ("quota", "frequency", "stages")}
    rule = LeavePolicyRule.objects.create(
        policy=policy, **fields, rules={key: str(v) if isinstance(v, Decimal) else v for key, v in data.items()}
    )
    target = LeavePolicyAssignment.objects.create(policy=policy, **assignment)
    for obj in (policy, rule, target):
        audit(obj, actor, "activate")
    return policy
