from datetime import date

import pytest

from kernel.audit.models import AuditLog
from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import (
    EmployeeDocument,
    EmployeeStatus,
    EmploymentType,
    Grade,
    Qualification,
    Relationship,
    Skill,
)
from modules.hrms.models import profile as p
from modules.hrms.services.employee_service import update_employee
from modules.hrms.services.profile_service import save_section

pytestmark = pytest.mark.django_db


@pytest.fixture
def profile(world):
    with tenant_context(world.tenant.pk):
        yield world


def save(w, model, **fields):
    return save_section(actor=w.admin, employee=w.emp, model=model, values=fields)


def test_profile_links(profile):
    w = profile
    grade = Grade.objects.create(company=w.company, grade_code="G01", grade_name="Support", grade_level=1)
    kind = EmploymentType.objects.create(type_code="PT", type_name="Part Time")
    status = EmployeeStatus.objects.create(status_code="ACTIVE", status_name="Active")
    old = (w.emp.status, w.emp.employment_type, w.emp.employee_code)
    update_employee(
        actor=w.admin,
        employee=w.emp,
        grade=grade,
        middle_name="Middle",
        employment_type_master=kind,
        employee_status=status,
    )
    w.emp.refresh_from_db()
    assert (w.emp.status, w.emp.employment_type, w.emp.employee_code) == old
    assert w.emp.grade == grade and "Middle" in w.emp.full_name
    for fields in [{"confirmation_date": date(2010, 1, 1)}, {"notice_period_days": -1}]:
        with pytest.raises(DomainError):
            update_employee(actor=w.admin, employee=w.emp, **fields)


def test_profile_api_unchanged(profile, client_for):
    w = profile
    url = f"/api/v1/hrms/employees/{w.emp.pk}/"
    response = client_for(w.admin).patch(url, {"middle_name": "Hidden", "official_phone": "123"}, format="json")
    assert response.status_code == 200 and "official_phone" not in response.data
    w.emp.refresh_from_db()
    assert not w.emp.middle_name and not w.emp.official_phone


def test_contact_and_family(profile):
    w = profile
    save(w, p.EmployeePersonalDetails, nationality="Indian")
    with pytest.raises(DomainError):
        save(w, p.EmployeePersonalDetails, nationality="Another")
    for key in ("present", "permanent"):
        save(w, p.EmployeeAddress, address_type=key, address_line_1="Private street")
    with pytest.raises(DomainError):
        save(w, p.EmployeeAddress, address_type="present", address_line_1="Duplicate")
    save(w, p.EmployeeEmergencyContact, contact_name="Example", mobile="000", is_primary=True)
    with pytest.raises(DomainError):
        save(w, p.EmployeeEmergencyContact, contact_name="Example", mobile="001", is_primary=True)
    rel = Relationship.objects.create(relationship_code="SON", relationship_name="Son")
    for ref in ("1", "2"):
        save(w, p.EmployeeFamilyDetails, full_name="Example", relationship=rel, source_ref=ref)
    with pytest.raises(DomainError):
        save(w, p.EmployeeFamilyDetails, full_name="New", relationship=rel, source_ref="1")
    assert "Private street" not in str(
        list(AuditLog.objects.filter(entity_type="hrms.EmployeeAddress").values("changes"))
    )


def test_study_and_experience(profile):
    w = profile
    q = Qualification.objects.create(qualification_code="BE", qualification_name="B.E.", qualification_level="Degree")
    save(w, p.EmployeeQualification, qualification=q, institute_name="College", percentage=75)
    with pytest.raises(DomainError):
        save(w, p.EmployeeQualification, qualification=q, institute_name="College", percentage=115)
    save(w, p.EmployeeTraining, organization="Institute", program="CAD")
    save(w, p.EmployeeExperience, organization_name="Example", designation="Engineer", from_date=date(2018, 1, 1))
    with pytest.raises(DomainError):
        save(
            w,
            p.EmployeeTraining,
            organization="Institute",
            program="CAD",
            from_date=date(2021, 1, 1),
            to_date=date(2020, 1, 1),
        )
    doc = EmployeeDocument.objects.create(employee=w.emp2, title="Other", file="synthetic.pdf")
    with pytest.raises(DomainError):
        save(w, p.EmployeeQualification, qualification=q, institute_name="College", document=doc)


def test_skills_languages_and_scope(profile, other_tenant):
    w = profile
    lang = p.Language.objects.create(language_code="EN", language_name="English")
    with pytest.raises(DomainError):
        save(w, p.EmployeeLanguage, language=lang)
    row = save(w, p.EmployeeLanguage, language=lang, can_read=True)
    with pytest.raises(DomainError):
        save(w, p.EmployeeLanguage, language=lang, can_write=True)
    with pytest.raises(DomainError):
        save_section(
            actor=w.admin, employee=w.emp2, model=p.EmployeeLanguage, row_id=row.pk, values={"can_write": True}
        )
    with pytest.raises(PermissionDeniedError):
        save_section(actor=w.emp.user, employee=w.emp, model=p.EmployeeLanguage, values={"can_write": True})
    with tenant_context(other_tenant.pk):
        assert not p.EmployeeLanguage.objects.exists()
        other = Skill.objects.create(skill_code="CAD", skill_name="CAD", skill_category="Tools")
    with pytest.raises(DomainError):
        save(w, p.EmployeeSkill, skill=other)
    skill = Skill.objects.create(skill_code="CAD", skill_name="CAD", skill_category="Tools")
    save(w, p.EmployeeSkill, skill=skill)
    with pytest.raises(DomainError):
        save(w, p.EmployeeSkill, skill=skill)


def test_nominee_no_key(profile, monkeypatch):
    monkeypatch.delenv("HRMS_NOMINEE_KEY", raising=False)
    with pytest.raises(DomainError, match="encryption"):
        save(profile, p.EmployeeNominee, nominee_name="Private")
    assert not p.EmployeeNominee.objects.exists()


def test_nominee_encrypted(profile, monkeypatch):
    fernet = pytest.importorskip("cryptography.fernet")
    key = fernet.Fernet.generate_key()
    monkeypatch.setenv("HRMS_NOMINEE_KEY", key.decode())
    rel = Relationship.objects.create(relationship_code="SON", relationship_name="Son")
    values = dict(
        relationship=rel, scheme_code="PF", effective_from=date(2025, 1, 1), share_percent=60, nominee_name="Private"
    )
    row = save(profile, p.EmployeeNominee, **values)
    assert fernet.Fernet(key).decrypt(row.nominee_name_ciphertext) == b"Private"
    with pytest.raises(DomainError, match="100 percent"):
        save(profile, p.EmployeeNominee, **values)


def test_nominee_period_limits(profile):
    from decimal import Decimal

    from modules.hrms.services.profile_service import _check_shares

    w = profile
    rel = Relationship.objects.create(relationship_code="SON", relationship_name="Son")
    base = dict(
        employee=w.emp, relationship=rel, scheme_code="PF", nominee_name_ciphertext="synthetic-test-placeholder"
    )
    p.EmployeeNominee.objects.create(
        **base, effective_from=date(2024, 1, 1), effective_to=date(2024, 12, 31), share_percent=70
    )
    proposed = p.EmployeeNominee(**base, effective_from=date(2024, 12, 31), share_percent=Decimal("31"))
    with pytest.raises(DomainError, match="100 percent"):
        _check_shares(proposed)
    proposed.share_percent = Decimal("30")
    _check_shares(proposed)
    proposed.effective_from = date(2025, 1, 1)
    proposed.share_percent = Decimal("100")
    _check_shares(proposed)


def test_company_grade_and_legacy_status(profile):
    from modules.hrms.models import Company

    w = profile
    other = Company.objects.create(name="Other")
    grade = Grade.objects.create(company=other, grade_code="G01", grade_name="Support", grade_level=1)
    with pytest.raises(DomainError):
        update_employee(actor=w.admin, employee=w.emp, grade=grade)
    status = EmployeeStatus.objects.create(status_code="ACTIVE", status_name="Active")
    update_employee(actor=w.admin, employee=w.emp, employee_status=status)
    update_employee(actor=w.admin, employee=w.emp, status="on_notice")
    w.emp.refresh_from_db()
    assert w.emp.employee_status_id is None and w.emp.status == "on_notice"
