"""Restricted services for employee records. Do not log input values."""

import os
from hashlib import sha256
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.tenancy.context import get_current_tenant_id
from modules.hrms.access import can_act_for, is_hr
from modules.hrms.models import (
    BankDetail,
    DocumentType,
    Employee,
    EmployeeDeclaration,
    EmployeeDocument,
    EmployeeEmploymentHistory,
    EmployeeStatusHistory,
    EmployeeStatutoryDetails,
)


def cipher():
    try:
        return Fernet(os.environ["HRMS_PRIVATE_KEY"].encode("ascii"))
    except (KeyError, ValueError) as exc:
        raise DomainError("Employee encryption key unavailable.") from exc


PLAIN_PREFIX = "plain:v1:"


def _read_number(value):
    if value.startswith(PLAIN_PREFIX):
        return value.removeprefix(PLAIN_PREFIX)
    return cipher().decrypt(value.encode()).decode()


def protect(value):
    if not isinstance(value, str) or not value.strip():
        raise DomainError("Value required.")
    if not settings.HRMS_ENCRYPT_SENSITIVE_DATA:
        return PLAIN_PREFIX + value.strip()
    return cipher().encrypt(value.strip().encode()).decode("ascii")


def _audit(row, actor, action):
    record_audit(
        action=action,
        entity_type=row._meta.label,
        entity_id=row.pk,
        actor=actor,
        changes={"employee": str(row.employee_id)},
    )


def _lock(actor, employee):
    row = Employee.objects.select_for_update().filter(pk=employee.pk, is_deleted=False).first()
    if not row or not can_act_for(actor, row):
        raise PermissionDeniedError("Employee access denied.")
    return row


def _save(row):
    try:
        row.full_clean()
    except ValidationError as exc:
        raise DomainError("Invalid or duplicate employee record.") from exc
    row.save()


def bank_display(bank, *, actor):
    if not actor or bank.tenant_id != get_current_tenant_id() or not can_act_for(actor, bank.employee):
        raise PermissionDeniedError("Bank access denied.")
    if not bank.account_number_ciphertext:
        raise DomainError("Complete the bank migration first.")
    try:
        number = _read_number(bank.account_number_ciphertext)
    except InvalidToken as exc:
        raise DomainError("Bank data unavailable.") from exc
    if is_hr(actor):
        return number
    return "*" * len(number) if len(number) <= 4 else "*" * (len(number) - 4) + number[-4:]


@transaction.atomic
def save_bank(*, actor, employee, account_number, make_primary=True, **data):
    employee = _lock(actor, employee)
    if employee.profile_status in ("submitted", "approved"):
        raise DomainError("Profile is locked for review.")
    if data.keys() - {"bank_name", "account_holder_name", "ifsc_code", "branch", "account_type"}:
        raise DomainError("Unexpected bank fields.")
    if not isinstance(account_number, str) or not 5 <= len(account_number.strip()) <= 34 or "*" in account_number:
        raise DomainError("Enter the full account number.")
    number = account_number.strip()
    accounts = BankDetail.objects.select_for_update().filter(employee=employee, is_active=True)
    primary = accounts.filter(is_primary=True).first()
    if not make_primary and not primary:
        raise DomainError("Set a primary account first.")
    bank = None
    for item in accounts:
        try:
            existing = _read_number(item.account_number_ciphertext)
        except InvalidToken as exc:
            raise DomainError("Cannot read existing account.") from exc
        if existing == number:
            bank = item
            break
    if bank and bank.is_primary and not make_primary:
        raise DomainError("Select another primary account first.")
    if make_primary and primary and primary != bank:
        primary.is_primary = False
        primary.save(update_fields=["is_primary", "updated_at"])
        _audit(primary, actor, "change_primary")
    new = bank is None
    if new:
        bank = BankDetail(
            tenant_id=employee.tenant_id,
            employee=employee,
            account_number_ciphertext=protect(number),
            account_number_last4=number[-4:],
            effective_from=timezone.localdate(),
        )
    if new or any(getattr(bank, k) != v for k, v in data.items()):
        bank.verification_status = "pending"
        bank.verified_at = bank.verified_by = None
    for k, v in data.items():
        setattr(bank, k, v)
    bank.is_primary = make_primary
    _save(bank)
    _audit(bank, actor, "create" if new else "update")
    return bank


@transaction.atomic
def upload(*, actor, employee, file, title, document_type=None, document_number=None, **data):
    employee = _lock(actor, employee)
    if employee.profile_status in ("submitted", "approved"):
        raise DomainError("Profile is locked for review.")
    if data.keys() - {"doc_type", "issue_date", "expiry_date", "issue_place", "issuing_country", "remarks"}:
        raise DomainError("Unexpected document fields.")
    if document_type:
        document_type = DocumentType.objects.filter(pk=document_type.pk, is_active=True).first()
        if not document_type:
            raise DomainError("Invalid document type.")
        allowed = {v.lower().lstrip(".") for v in document_type.allowed_file_types}
        if allowed and Path(file.name).suffix.lower().lstrip(".") not in allowed:
            raise DomainError("File type not allowed.")
        if file.size > document_type.max_file_size_mb * 1024 * 1024:
            raise DomainError("File too large.")
        if document_type.requires_expiry_date and not data.get("expiry_date"):
            raise DomainError("Expiry date required.")
    if data.get("issue_date") and data["issue_date"] > timezone.localdate():
        raise DomainError("Document issue date cannot be in the future.")
    if data.get("issue_date") and data.get("expiry_date") and data["issue_date"] > data["expiry_date"]:
        raise DomainError("Invalid document dates.")
    versions = EmployeeDocument.objects.filter(employee=employee, document_type=document_type)
    if not document_type:
        versions = versions.filter(title=title, doc_type=data.get("doc_type", "other"))
    last = versions.order_by("-version").first()
    digest = sha256()
    for chunk in file.chunks():
        digest.update(chunk)
    file.seek(0)
    row = EmployeeDocument(
        employee=employee,
        tenant_id=employee.tenant_id,
        title=title,
        file=file,
        uploaded_by=actor,
        document_type=document_type,
        version=last.version + 1 if last else 1,
        file_hash=digest.hexdigest(),
        file_size=file.size,
        mime_type=getattr(file, "content_type", None) or "",
        document_number_ciphertext=protect(document_number) if document_number else "",
        **data,
    )
    _save(row)
    _audit(row, actor, "upload_document")
    return row


@transaction.atomic
def verify(*, actor, record):
    if type(record) not in (EmployeeDocument, BankDetail, EmployeeStatutoryDetails) or not is_hr(actor):
        raise PermissionDeniedError("HR access required.")
    employee = _lock(actor, record.employee)
    row = type(record).objects.select_for_update().get(pk=record.pk, employee=employee)
    if isinstance(row, EmployeeDocument):
        if row.expiry_date and row.expiry_date < timezone.localdate():
            raise DomainError("Document expired.")
        row.is_verified = True
    row.verification_status = "verified"
    row.verified_by = actor
    row.verified_at = timezone.now()
    row.save()
    _audit(row, actor, "verify")
    return row


@transaction.atomic
def save_statutory(*, actor, employee, **data):
    employee = _lock(actor, employee)
    if not is_hr(actor):
        raise PermissionDeniedError("HR access required.")
    row = EmployeeStatutoryDetails.objects.filter(employee=employee).first()
    if not row:
        row = EmployeeStatutoryDetails(tenant_id=employee.tenant_id, employee=employee, created_by=actor)
    for k, v in data.items():
        if k in ("pan", "uan", "pf_member_id", "esi_insurance_no"):
            setattr(row, k + "_ciphertext", protect(v))
        elif k in ("pf_applicable", "esi_applicable", "pt_jurisdiction", "tax_regime_code"):
            setattr(row, k, v)
        else:
            raise DomainError("Unexpected statutory field.")
    row.updated_by = actor
    row.verified_by = row.verified_at = None
    row.verification_status = "pending"
    _save(row)
    _audit(row, actor, "save_statutory")
    return row


@transaction.atomic
def accept_declaration(*, actor, employee, version, text, place, signature, accepted, ip_address=None):
    employee = _lock(actor, employee)
    if employee.user_id != actor.pk or accepted is not True:
        raise PermissionDeniedError("Employee acceptance required.")
    doc = EmployeeDocument.objects.filter(
        employee=employee, pk=signature.pk, document_type__document_code="SIGNATURE"
    ).first()
    if not doc:
        raise DomainError("Upload your own signature document.")
    row = EmployeeDeclaration(
        tenant_id=employee.tenant_id,
        employee=employee,
        created_by=actor,
        updated_by=actor,
        declaration_version=version,
        declaration_text=text,
        declaration_date=timezone.localdate(),
        declaration_place=place,
        signature_document=doc,
        accepted_at=timezone.now(),
        ip_address=ip_address,
    )
    _save(row)
    _audit(row, actor, "accept")
    return row


JOB_FIELDS = (
    "company_id",
    "branch_id",
    "department_id",
    "designation_id",
    "grade_id",
    "reports_to_id",
    "location_id",
    "shift_id",
    "employment_type",
    "employment_type_master_id",
)
STATUS_FIELDS = ("status", "employee_status_id", "date_of_leaving")


def snapshot(employee):
    return {
        k: str(getattr(employee, k)) if getattr(employee, k) is not None else None for k in JOB_FIELDS + STATUS_FIELDS
    }


def log_changes(*, employee, actor, previous, effective_date):
    current = snapshot(employee)
    for model, fields in [(EmployeeEmploymentHistory, JOB_FIELDS), (EmployeeStatusHistory, STATUS_FIELDS)]:
        before = {k: previous[k] for k in fields if k in previous}
        after = {k: current[k] for k in fields}
        if before != after:
            row = model.objects.create(
                employee=employee,
                created_by=actor,
                updated_by=actor,
                previous=before,
                current=after,
                effective_date=effective_date,
            )
            _audit(row, actor, "create")
