"""Tenant-scoped profile writes for HR entry and validated import rows."""

from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.contracts.projects import projects
from kernel.tenancy.context import get_current_tenant_id
from modules.hrms.access import is_hr
from modules.hrms.models import Employee, EmployeeDocument
from modules.hrms.models import profile as models
from modules.hrms.models.records import EmployeeOtherInformation, EmployeeProjectAssignment, EmployeeReference

SECTIONS = (
    EmployeeProjectAssignment,
    EmployeeOtherInformation,
    EmployeeReference,
    models.EmployeeAddress,
    models.EmployeeEmergencyContact,
    models.EmployeePersonalDetails,
    models.EmployeeFamilyDetails,
    models.EmployeeNominee,
    models.EmployeeQualification,
    models.EmployeeExperience,
    models.EmployeeTraining,
    models.EmployeeLanguage,
    models.EmployeeSkill,
)
PROTECTED = {"id", "tenant", "employee", "created_at", "updated_at", "created_by", "updated_by"}


def _validate_periods(row):
    for start, end in (("from_date", "to_date"), ("effective_from", "effective_to"), ("from_year", "to_year")):
        first, last = getattr(row, start, None), getattr(row, end, None)
        if first is not None and last is not None and first > last:
            raise DomainError("End must not precede start.")
    if getattr(row, "date_of_birth", None) and row.date_of_birth > timezone.localdate():
        raise DomainError("Birth date cannot be in the future.")
    today = timezone.localdate()
    if getattr(row, "wedding_anniversary", None) and row.wedding_anniversary > today:
        raise DomainError("Marriage date cannot be in the future.")
    if isinstance(row, models.EmployeeExperience) and any(d and d > today for d in (row.from_date, row.to_date)):
        raise DomainError("Previous employment dates cannot be in the future.")
    if isinstance(row, models.EmployeeQualification) and row.to_year and row.to_year > today.year:
        raise DomainError("Completion year cannot be in the future.")
    if isinstance(row, models.EmployeeLanguage) and not (row.can_read or row.can_write or row.can_speak):
        raise DomainError("Select at least one language ability.")


def _check_shares(row):
    if not row.is_active:
        return
    changes = defaultdict(Decimal)
    others = models.EmployeeNominee.objects.filter(
        employee=row.employee, scheme_code=row.scheme_code, is_active=True
    ).exclude(pk=row.pk)
    for item in [*others, row]:
        changes[item.effective_from] += item.share_percent
        if item.effective_to and item.effective_to < date.max:
            changes[item.effective_to + timedelta(days=1)] -= item.share_percent
    total = Decimal(0)
    for day in sorted(changes):
        total += changes[day]
        if total > 100:
            raise DomainError("Combined nominee shares exceed 100 percent.")


def _apply_fields(row, data):
    allowed = {f.name: f for f in row._meta.fields if f.editable and f.name not in PROTECTED}
    if data.keys() - allowed.keys():
        raise DomainError("Unknown or protected profile fields.")
    for key, value in data.items():
        field = allowed[key]
        if field.is_relation and value is not None:
            model = field.remote_field.model
            if not isinstance(value, model):
                raise DomainError("Invalid profile link.")
            qs = model.objects.filter(pk=value.pk)
            if model is EmployeeDocument:
                qs = qs.filter(employee=row.employee)
            else:
                qs = qs.filter(is_active=True)
            value = qs.first()
            if not value:
                raise DomainError("Select an available record in this tenant.")
        if key == "source_ref":
            value = str(value).strip()
            if row.source_ref and row.source_ref != value:
                raise DomainError("Source reference cannot change.")
        setattr(row, key, value)


@transaction.atomic
def save_section(*, actor, employee, model, values, row_id=None):
    """Use row_id for updates. Never guess a child record from its label."""
    tenant = get_current_tenant_id()
    own = employee.user_id == actor.pk and model in (
        models.EmployeeAddress,
        models.EmployeeEmergencyContact,
        models.EmployeePersonalDetails,
        models.EmployeeFamilyDetails,
        models.EmployeeQualification,
        models.EmployeeTraining,
        EmployeeReference,
        EmployeeOtherInformation,
    )
    if not tenant or actor.tenant_id != tenant or not actor.is_active or not (is_hr(actor) or own):
        raise PermissionDeniedError("HR access required.")
    if model not in SECTIONS:
        raise DomainError("Unsupported profile section.")
    employee = Employee.objects.select_for_update().filter(pk=employee.pk, is_deleted=False).first()
    if not employee:
        raise DomainError("Employee not available.")
    if not is_hr(actor) and employee.user_id != actor.pk:
        raise PermissionDeniedError("Employee access denied.")
    if row_id is not None:
        row = model.objects.filter(employee=employee, pk=row_id).first()
        if not row:
            raise DomainError("Profile row not available.")
    else:
        row = model(tenant_id=tenant, employee=employee, created_by=actor)
    data = dict(values)
    if model is models.EmployeeNominee:
        _prepare_nominee(row, data)
    _apply_fields(row, data)
    row.updated_by = actor
    try:
        row.full_clean()
        _validate_periods(row)
        if model is EmployeeProjectAssignment:
            _validate_assignment(row)
        if model is models.EmployeeNominee:
            _check_shares(row)
        row.save()
    except (ValidationError, IntegrityError) as error:
        raise DomainError("Invalid or duplicate profile row.") from error
    record_audit(
        action="create" if row_id is None else "update",
        entity_type="hrms." + model.__name__,
        entity_id=row.pk,
        actor=actor,
        changes={key: "[redacted]" for key in values},
    )
    return row


def _nominee_cipher():
    import os

    key = os.environ.get("HRMS_NOMINEE_KEY")
    if not key:
        raise DomainError("Nominee encryption is not configured.")
    try:
        from cryptography.fernet import Fernet

        return Fernet(key.encode("ascii"))
    except (ImportError, ValueError) as exc:
        raise DomainError("Nominee encryption is unavailable.") from exc


def _prepare_nominee(row, data):
    from django.conf import settings

    from .employee_records import PLAIN_PREFIX

    cipher = _nominee_cipher() if settings.HRMS_ENCRYPT_SENSITIVE_DATA else None
    if "scheme_code" in data:
        if not isinstance(data["scheme_code"], str):
            raise DomainError("Invalid scheme code.")
        data["scheme_code"] = data["scheme_code"].strip().upper()
    for key in ("nominee_name", "guardian_details"):
        if key not in data:
            continue
        value = data.pop(key)
        if not isinstance(value, str) or len(value) > 2000:
            raise DomainError("Invalid nominee details.")
        value = value.strip()
        if value:
            value = cipher.encrypt(value.encode()).decode("ascii") if cipher else PLAIN_PREFIX + value
        setattr(row, key + "_ciphertext", value)
    if not row.nominee_name_ciphertext:
        raise DomainError("Nominee name is required.")
    row.verification_status = "pending"


def _validate_assignment(row):
    if not row.is_active:
        return
    if not projects.get().project_matches(row.project_id, row.employee.company_id, row.employee.branch_id):
        raise DomainError("Select an active project for the employee company and branch.")
    others = type(row).objects.filter(employee=row.employee, is_active=True).exclude(pk=row.pk)
    changes = defaultdict(int)
    for item in [*others, row]:
        if (
            item != row
            and item.project_id == row.project_id
            and item.from_date <= (row.to_date or date.max)
            and row.from_date <= (item.to_date or date.max)
        ):
            raise DomainError("Overlapping assignment for the same project.")
        changes[item.from_date] += item.allocation_percent
        if item.to_date and item.to_date < date.max:
            changes[item.to_date + timedelta(days=1)] -= item.allocation_percent
    total = 0
    for day in sorted(changes):
        total += changes[day]
        if total > 100:
            raise DomainError("Total allocation exceeds 100 percent.")
