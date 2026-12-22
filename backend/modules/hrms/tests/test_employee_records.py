from datetime import date
from uuid import uuid4

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction

from kernel.audit.models import AuditLog
from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import (
    BankDetail,
    DocumentType,
    EmployeeDeclaration,
    EmployeeDocument,
    EmployeeEmploymentHistory,
    EmployeeOtherInformation,
    EmployeeProjectAssignment,
    EmployeeReference,
    EmployeeStatusHistory,
)
from modules.hrms.services import employee_records as rec
from modules.hrms.services.employee_service import update_employee
from modules.hrms.services.profile_service import save_section

pytestmark = pytest.mark.django_db


@pytest.fixture
def staff(world):
    with tenant_context(world.tenant.pk):
        yield world


def account(w, number, primary=True):
    return rec.save_bank(
        actor=w.admin,
        employee=w.emp,
        account_number=number,
        make_primary=primary,
        bank_name="Synthetic",
        account_holder_name="Sample",
        ifsc_code="TEST",
    )


def test_multi_bank(staff):
    w = staff
    a = account(w, "0000012345")
    assert not a.account_number and a.account_number_last4 == "2345"
    assert rec.bank_display(a, actor=w.admin) == "0000012345"
    assert rec.bank_display(a, actor=w.emp.user) == "******2345"
    b = account(w, "0000054321", False)
    assert not b.is_primary
    with pytest.raises(IntegrityError), transaction.atomic():
        BankDetail.objects.filter(pk=b.pk).update(is_primary=True)
    assert account(w, "0000054321").pk == b.pk
    a.refresh_from_db()
    assert not a.is_primary and BankDetail.objects.filter(employee=w.emp).count() == 2
    assert not AuditLog.objects.filter(entity_type="hrms.BankDetail", changes__icontains="54321").exists()
    with pytest.raises(PermissionDeniedError):
        rec.bank_display(a, actor=w.mgr.user)


def test_no_key_no_plaintext(staff, monkeypatch):
    monkeypatch.delenv("HRMS_PRIVATE_KEY", raising=False)
    with pytest.raises(DomainError):
        account(staff, "0000012345")
    assert not BankDetail.objects.exists()


def test_statutory(staff, other_tenant):
    w = staff
    row = rec.save_statutory(actor=w.admin, employee=w.emp, pan="TEST-PAN", uan="000000001")
    assert rec.cipher().decrypt(row.pan_ciphertext.encode()) == b"TEST-PAN"
    assert rec.verify(actor=w.admin, record=row).verified_by == w.admin
    assert rec.save_statutory(actor=w.admin, employee=w.emp, esi_applicable=False).verified_at is None
    with pytest.raises(PermissionDeniedError):
        rec.save_statutory(actor=w.emp.user, employee=w.emp, uan="123")
    with tenant_context(other_tenant.pk), pytest.raises(PermissionDeniedError):
        rec.save_statutory(actor=w.admin, employee=w.emp, uan="123")


def upload(w, kind, name="sign.png"):
    return rec.upload(
        actor=w.emp.user,
        employee=w.emp,
        file=SimpleUploadedFile(name, b"example", content_type="image/png"),
        document_type=kind,
        title="Signature",
    )


def test_document_and_acceptance(staff):
    w = staff
    kind = DocumentType.objects.create(
        document_code="SIGNATURE", document_name="Signature", category="Personal", allowed_file_types=["png"]
    )
    with pytest.raises(DomainError):
        upload(w, kind, "wrong.txt")
    sig = upload(w, kind)
    assert sig.version == 1 and sig.file_size == 7 and len(sig.file_hash) == 64
    assert upload(w, kind).version == 2
    assert rec.verify(actor=w.admin, record=sig).verification_status == "verified"
    fields = dict(
        employee=w.emp, signature=sig, text="Synthetic declaration", place="Test", version="v1", accepted=True
    )
    with pytest.raises(PermissionDeniedError):
        rec.accept_declaration(actor=w.admin, **fields)
    rec.accept_declaration(actor=w.emp.user, **fields)
    with pytest.raises(DomainError):
        rec.accept_declaration(actor=w.emp.user, **fields)
    assert EmployeeDeclaration.objects.count() == 1
    assert EmployeeDocument.objects.count() == 2


def test_other_information_and_references(staff):
    w = staff

    def add(model, **fields):
        return save_section(actor=w.admin, employee=w.emp, model=model, values=fields)

    add(EmployeeReference, name="Sample", phone="12345")
    add(EmployeeOtherInformation, hobbies_interests="Reading")
    with pytest.raises(DomainError):
        add(EmployeeOtherInformation, has_major_illness=True)
    assert not EmployeeDeclaration.objects.exists()


def test_transfer_history(staff):
    w = staff
    update_employee(actor=w.admin, employee=w.emp, reports_to=w.other_mgr, status="on_notice")
    assert EmployeeEmploymentHistory.objects.filter(employee=w.emp, current__reports_to_id=str(w.other_mgr.pk)).exists()
    assert EmployeeStatusHistory.objects.filter(
        employee=w.emp, previous__status="active", current__status="on_notice"
    ).exists()
    update_employee(actor=w.admin, employee=w.emp, phone="01234")
    assert EmployeeStatusHistory.objects.filter(employee=w.emp).count() == 2


def test_project_scope(staff, client_for):
    w = staff

    def assign(project):
        with tenant_context(w.tenant.pk):
            return save_section(
                actor=w.admin,
                employee=w.emp,
                model=EmployeeProjectAssignment,
                values={"project_id": project, "from_date": date(2026, 1, 1)},
            )

    with pytest.raises(DomainError):
        assign(uuid4())
    response = client_for(w.admin).post(
        "/api/v1/pmg/project-masters/",
        {"company_id": str(w.company.pk), "name": "Example", "code": "P1"},
        format="json",
    )
    assert response.status_code == 201
    assign(response.data["id"])
    with pytest.raises(DomainError):
        assign(response.data["id"])


def test_storage_modes(staff, settings, monkeypatch):
    old = account(staff, "0000012345")
    settings.HRMS_ENCRYPT_SENSITIVE_DATA = False
    assert rec.bank_display(old, actor=staff.admin) == "0000012345"
    plain = account(staff, "0000054321", False)
    assert plain.account_number_ciphertext == "plain:v1:0000054321"
    settings.HRMS_ENCRYPT_SENSITIVE_DATA = True
    assert rec.bank_display(plain, actor=staff.emp.user) == "******4321"
    assert account(staff, "0000054321").pk == plain.pk
    settings.HRMS_ENCRYPT_SENSITIVE_DATA = False
    monkeypatch.delenv("HRMS_PRIVATE_KEY", raising=False)
    assert rec.protect("sample") == "plain:v1:sample"
    with pytest.raises(DomainError):
        rec.bank_display(old, actor=staff.admin)
