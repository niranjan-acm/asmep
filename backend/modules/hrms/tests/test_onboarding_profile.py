from datetime import timedelta

import pytest
from cryptography.fernet import Fernet
from django.utils import timezone

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms import models as m
from modules.hrms.selectors.onboarding_profile import read
from modules.hrms.services import onboarding_auth as auth
from modules.hrms.services.onboarding_profile import save
from modules.hrms.services.onboarding_validation import SECTIONS, check_history
from modules.hrms.tests.test_onboarding_invitation import PASSWORD, issue, new_case

pytestmark = pytest.mark.django_db


def setup_portal(world, settings, monkeypatch):
    settings.DEBUG = True
    settings.ONBOARDING_PREVIEW = True
    settings.ONBOARDING_ORIGIN = "http://localhost:5173"
    settings.ONBOARDING_EMAIL_ENABLED = False
    monkeypatch.setenv("HRMS_PRIVATE_KEY", Fernet.generate_key().decode())
    with tenant_context(world.tenant.pk):
        case = new_case(world)
        token = auth.accept(token=issue(world, case), password=PASSWORD)["session"]
        return case, token


@pytest.fixture
def portal(world, settings, monkeypatch):
    case, token = setup_portal(world, settings, monkeypatch)
    with tenant_context(world.tenant.pk):
        yield case, auth.authenticate(token)


@pytest.mark.parametrize(
    ("group", "field"),
    [
        ("personal", "date_of_birth"),
        ("details", "wedding_anniversary"),
        ("family", "date_of_birth"),
        ("kyc", "passport_issue"),
        ("kyc", "licence_issue"),
        ("experience", "from_date"),
        ("experience", "to_date"),
    ],
)
def test_history_date_limits(group, field):
    today = timezone.localdate()
    check_history(group, {field: today.isoformat()})
    with pytest.raises(DomainError, match="future"):
        check_history(group, {field: (today + timedelta(days=1)).isoformat()})


def test_completion_and_expiry_limits():
    today = timezone.localdate()
    check_history("kyc", {"passport_expiry": (today + timedelta(days=1)).isoformat()})
    with pytest.raises(DomainError, match="future"):
        check_history("education", {"to_year": str(today.year + 1)})


def test_load_all_sections(portal):
    case, session = portal
    assert read(session=session)["total"] == 12
    for section in SECTIONS:
        info = read(session=session, section=section)
        assert set(info["data"]) == set(SECTIONS[section])
    values = read(session=session, section="personal")["data"]
    assert values["personal"][0]["first_name"] == case.employee.first_name
    assert "personal_email" not in values["personal"][0]


def test_remaining_sections_round_trip(portal):
    case, session = portal
    qualification = m.Qualification.objects.create(
        qualification_code="DEG", qualification_name="Degree", qualification_level="Degree"
    )
    language = m.Language.objects.create(language_code="TEST", language_name="Example")
    relationship = m.Relationship.objects.create(relationship_code="PARENT", relationship_name="Parent")
    address = {
        "address_line_1": "Sample",
        "city": "Example",
        "state": "Example",
        "country": "India",
        "postal_code": "123456",
    }
    values = {
        "addresses": [{**address, "address_type": kind} for kind in ("present", "permanent")],
        "education": [{"qualification": str(qualification.pk), "institute_name": "Example", "to_year": "2020"}],
        "training": [{"organization": "Example", "program": "Example"}],
        "experience": [{"organization_name": "Example", "designation": "Engineer", "from_date": "2021-01-01"}],
        "skills": [],
        "family": [{"relationship": str(relationship.pk), "full_name": "Example Parent"}],
        "other": [{"previously_applied": "no", "is_convicted": "no", "has_major_illness": "no"}],
        "references": [
            {"name": name, "organization": "Sample", "designation": "Manager", "phone": "9876543210"}
            for name in ("Example A", "Example B")
        ],
    }
    for section, rows in values.items():
        data = {section: rows}
        if section == "skills":
            data["languages"] = [{"language": str(language.pk), "can_read": "yes"}]
        save(session=session, section=section, revision=0, operation="complete", data=data)
        restored = read(session=session, section=section)
        assert restored["revision"] == 1
        assert len(restored["data"][section]) == len(rows)
    assert m.EmployeeAddress.objects.filter(employee=case.employee).count() == 2


def test_draft_and_revision(portal):
    case, session = portal
    data = {"emergency": [{"contact_name": "Example draft"}]}
    save(session=session, section="emergency", revision=0, data=data, operation="draft")
    assert not m.EmployeeEmergencyContact.objects.filter(employee=case.employee).exists()
    assert "Example draft" not in m.OnboardingSectionProgress.objects.get(case=case).draft_ciphertext
    assert read(session=session, section="emergency")["data"] == data
    with pytest.raises(DomainError):
        save(session=session, section="emergency", revision=0, data=data, operation="draft")
    data["emergency"][0]["mobile"] = "9876543210"
    result = save(session=session, section="emergency", revision=1, data=data, operation="complete")
    assert result["completed"] == 1
    assert m.EmployeeEmergencyContact.objects.get(employee=case.employee).is_primary
    assert not m.OnboardingSectionProgress.objects.get(case=case).draft_ciphertext


def test_personal_and_family(portal):
    case, session = portal
    data = read(session=session, section="personal")["data"]
    data["personal"][0].update(phone="9876543210", gender="other", date_of_birth="1990-01-02")
    data["details"][0].update(nationality="Indian", marital_status="married")
    save(session=session, section="personal", revision=0, data=data, operation="complete")
    case.employee.refresh_from_db()
    assert case.employee.phone == "9876543210" and not case.employee.user_id
    with pytest.raises(DomainError):
        save(session=session, section="family", revision=0, data={"family": []}, operation="skip")


def test_kyc_catalogue(portal):
    _, session = portal
    m.DocumentType.objects.update_or_create(
        document_code="PAN",
        defaults={"document_name": "PAN", "category": "Identity", "is_active": True, "is_mandatory": True},
    )
    assert "pan" in read(session=session, section="kyc")["required_identity"]
    with pytest.raises(DomainError):
        save(session=session, section="kyc", revision=0, data={"kyc": [{}]}, operation="complete")


def test_identity_not_disclosed(portal):
    case, session = portal
    data = {"kyc": [{"pan": "ABCDE1234F", "aadhaar": "123456789012"}]}
    save(session=session, section="kyc", revision=0, data=data, operation="complete")
    row = m.EmployeeStatutoryDetails.objects.get(employee=case.employee)
    assert row.aadhaar_ciphertext and "123456789012" not in row.aadhaar_ciphertext
    info = read(session=session, section="kyc")
    assert "ABCDE1234F" not in str(info)
    assert set(info["masked"]) == {"pan", "aadhaar"}
    save(session=session, section="kyc", revision=1, data=info["data"], operation="complete")


def test_bank_and_no_key(portal, monkeypatch):
    case, session = portal
    data = {
        "bank": [
            {
                "bank_name": "Example",
                "account_holder_name": "Example",
                "account_number": "123456789",
                "ifsc_code": "ABCD0123456",
                "account_type": "savings",
            }
        ]
    }
    save(session=session, section="bank", revision=0, data=data, operation="complete")
    bank = m.BankDetail.objects.get(employee=case.employee)
    assert not bank.account_number and bank.account_number_last4 == "6789"
    assert "123456789" not in str(read(session=session, section="bank"))
    monkeypatch.delenv("HRMS_PRIVATE_KEY")
    with pytest.raises(DomainError):
        save(session=session, section="experience", revision=0, operation="draft", data={"experience": []})


def test_reference_rollback_and_optional_progress(portal):
    case, session = portal
    ref = {"name": "Example", "organization": "Example", "designation": "Engineer", "email": "test@example.invalid"}
    with pytest.raises(DomainError):
        save(
            session=session,
            section="references",
            revision=0,
            operation="complete",
            data={"references": [ref, {**ref, "name": "Second", "email": "invalid"}]},
        )
    assert not m.EmployeeReference.objects.filter(employee=case.employee).exists()
    result = save(session=session, section="training", revision=0, operation="skip", data={"training": []})
    assert result["total"] == 11
