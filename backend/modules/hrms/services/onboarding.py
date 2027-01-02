"""Onboarding transitions and section writes. Caller passes validated fields."""

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from kernel.rbac.policy import Policy
from modules.hrms import models as m
from modules.hrms.access import can_act_for, can_decide_for, is_hr
from modules.hrms.services import employee_records, employee_service, leave_service, profile_service

FLOW = {
    "submit": (("draft", "returned"), "submitted", "edit"),
    "return": (("submitted", "approved"), "returned", "approve"),
    "approve": (("submitted",), "approved", "approve"),
    "activate": (("approved",), "active", "approve"),
}
SELF = {
    "personal",
    "addresses",
    "contacts",
    "family",
    "education",
    "training",
    "experience",
    "skills",
    "languages",
    "references",
    "other",
}
READONLY = {"job-history", "status-history", "history"}
DECLARATION = "I declare that the information I have provided is true and complete to the best of my knowledge."
VERSION = "1"


def allowed(actor, employee, section, verb):
    if not can_act_for(actor, employee):
        return False
    if section == "declarations" and verb == "add":
        return actor.pk == employee.user_id
    if not is_hr(actor):
        if section not in SELF | {"overview", "declarations", "documents", "bank"}:
            return False
        if section in {"overview", "declarations"}:
            return verb == "view"
        if section == "documents" and verb == "add":
            return True
        if section in {"bank", "documents"} and verb != "view":
            return False
        if section in ("experience", "skills", "languages") and verb != "view":
            return False
        return verb in ("view", "add", "edit")
    grant = getattr(actor, "active_assignment", None)
    if grant:
        if getattr(employee, "_workspace_grant", None) != grant.pk:
            employee._workspace_grant = grant.pk
            employee._workspace_policy = Policy(grant)
        policy = employee._workspace_policy
        code = "document-verification" if section == "documents" else "employee-master"
        if grant.scope_type != "tenant" or not policy.permits("HRMS", code, verb):
            return False
    if verb == "approve":
        return can_decide_for(actor, employee)
    return True


def transitions(actor, employee):
    if employee.status in ("pre_onboarding", "not_joined"):
        return []
    return [
        action
        for action, (states, _, verb) in FLOW.items()
        if employee.profile_status in states and allowed(actor, employee, "overview", verb)
    ]


def locked(actor, employee_id):
    employee = m.Employee.objects.select_for_update().filter(pk=employee_id, is_deleted=False).first()
    if not employee or not can_act_for(actor, employee):
        raise NotFound()
    return employee


@transaction.atomic
def transition(*, actor, employee_id, command, note=""):
    employee = locked(actor, employee_id)
    if employee.status in ("pre_onboarding", "not_joined"):
        raise DomainError("Complete joining through Pre-Onboarding first.")
    if command not in FLOW:
        raise ValidationError("Unknown workflow action.")
    states, target, verb = FLOW[command]
    if not allowed(actor, employee, "overview", verb):
        raise PermissionDenied()
    if employee.profile_status not in states or employee.status in ("resigned", "terminated"):
        raise DomainError("Invalid profile transition.")
    if command == "return" and not note.strip():
        raise DomainError("Enter a correction note.")
    if command != "return":
        if not employee.department_id or not employee.designation_id or not employee.branch_id or not employee.grade_id:
            raise DomainError("Select branch, department, designation and grade before submission.")
        if not all(
            r.is_active and getattr(r, "company_id", employee.company_id) in (None, employee.company_id)
            for r in (employee.company, employee.branch, employee.department, employee.designation, employee.grade)
        ):
            raise DomainError("Review the employee's company and active master links.")
    previous = employee.profile_status
    employee.profile_status = target
    employee.profile_note = note.strip() if command == "return" else ""
    if command in ("approve", "return"):
        employee.profile_verified_at = timezone.now() if command == "approve" else None
        employee.profile_verified_by = actor if command == "approve" else None
    employee.save(
        update_fields=["profile_status", "profile_note", "profile_verified_at", "profile_verified_by", "updated_at"]
    )
    if command == "activate":
        leave_service.allocate_balances(employee=employee, year=timezone.localdate().year, actor=actor)
        from modules.hrms.services.policy_assignment import enroll

        enroll(actor=actor, employee=employee)
    record_audit(
        actor=actor,
        action=command,
        entity_type="hrms.Employee",
        entity_id=employee.pk,
        changes={"from": previous, "to": target},
    )
    return target


def available(actor, employee, section):
    if employee.status in ("pre_onboarding", "not_joined"):
        return []
    if section in READONLY:
        return []
    can_write = employee.profile_status in ("draft", "returned", "active") and employee.status not in (
        "resigned",
        "terminated",
    )
    verbs = []
    if can_write:
        if section == "overview":
            verbs = ["edit"]
        elif section in {"declarations", "documents", "bank"}:
            verbs = ["add"]
        else:
            verbs = ["add", "edit"]
        if section in (SELF | {"projects", "nominees"}) - {"personal", "other"}:
            verbs.append("delete")
    if section in ("bank", "documents", "statutory"):
        verbs.append("approve")
    return [v for v in verbs if allowed(actor, employee, section, v)]


@transaction.atomic
def change(*, actor, employee_id, section, model, verb, row_id, values):
    employee = locked(actor, employee_id)
    if verb not in available(actor, employee, section):
        raise PermissionDenied()
    if verb in ("edit", "approve", "delete") and section != "overview":
        if not row_id:
            raise DomainError("A row ID is required.")
        row = model.objects.filter(pk=row_id, employee=employee).first()
        if not row:
            raise NotFound()
    elif row_id:
        raise DomainError("Unexpected row ID.")
    if verb == "approve":
        return employee_records.verify(actor=actor, record=row)
    if section == "overview":
        return employee_service.update_employee(actor=actor, employee=employee, **values)
    if section == "documents":
        if not is_hr(actor):
            kind = values.get("document_type")
            if not kind or kind.document_code != "SIGNATURE":
                raise PermissionDenied()
        return employee_records.upload(actor=actor, employee=employee, **values)
    if section == "bank":
        return employee_records.save_bank(actor=actor, employee=employee, **values)
    if section == "statutory":
        if (verb == "add") and model.objects.filter(employee=employee).exists():
            raise DomainError("Edit the existing statutory profile.")
        return employee_records.save_statutory(actor=actor, employee=employee, **values)
    if section == "declarations":
        return employee_records.accept_declaration(
            actor=actor, employee=employee, version=VERSION, text=DECLARATION, **values
        )
    if verb == "delete" and section == "personal":
        raise PermissionDenied()
    if verb == "delete":
        values = {"is_active": False}
    return profile_service.save_section(actor=actor, employee=employee, model=model, values=values, row_id=row_id)
