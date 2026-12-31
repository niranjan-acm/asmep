from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.db import close_old_connections, connection, connections
from django.utils import timezone

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import Applicant, Company, Department, Employee, Skill
from modules.hrms.services import recruitment_service as service
from modules.hrms.tests.test_offer_management import accepted_fixture

pytestmark = pytest.mark.django_db


def draft(world, **changes):
    data = {"title": "Designer", "company": world.company, **changes}
    return service.save_job(actor=world.admin, data=data)


def offered(world, job, code):
    return accepted_fixture(
        world,
        Applicant.objects.create(
            job=job, full_name="Test Candidate", email=f"{code}@example.org", status=Applicant.Status.OFFERED
        ),
    )


def hire(world, applicant, code):
    return service.hire_applicant(
        actor=world.admin,
        applicant=applicant,
        company=world.company,
        employee_code=code,
        date_of_joining=timezone.localdate(),
    )


def test_numbers_and_skills(world):
    with tenant_context(world.tenant.pk):
        skill = Skill.objects.create(skill_code="CAD3", skill_name="CAD", skill_category="Design")
        first = draft(world, skills=[skill])
        second = draft(world)
        assert first.vacancy_code.startswith(f"VAC-{timezone.localdate().year}-")
        assert int(second.vacancy_code.split("-")[-1]) == int(first.vacancy_code.split("-")[-1]) + 1
        for skills in ([], [skill]):
            changed = service.save_job(actor=world.admin, job=first, data={"skills": skills})
            assert changed.vacancy_code == first.vacancy_code
            assert changed.skill_links.filter(is_active=True).count() == len(skills)
        assert first.skill_links.count() == 1


@pytest.mark.parametrize(
    "values",
    [
        {"openings": 0},
        {"openings": 32768},
        {"status": "open"},
        {"min_experience": 4, "max_experience": 2},
        {"min_annual_ctc": 4, "max_annual_ctc": 2},
        {"min_annual_ctc": -1},
        {"visibility": "unknown"},
    ],
)
def test_invalid_values(world, values):
    with tenant_context(world.tenant.pk), pytest.raises(DomainError):
        draft(world, **values)


def test_company_and_deadline(world):
    with tenant_context(world.tenant.pk):
        other = Company.objects.create(name="Other")
        department = Department.objects.create(company=other, name="Design team")
        with pytest.raises(DomainError):
            draft(world, department=department)
        with pytest.raises(DomainError):
            draft(world, closes_on=timezone.localdate() - timedelta(days=1))
        job = draft(world)
        with pytest.raises(DomainError):
            service.save_job(actor=world.admin, job=job, data={"company": other})


def test_hiring_and_reopening(world):
    with tenant_context(world.tenant.pk):
        job = service.open_job(actor=world.admin, job=draft(world))
        one = offered(world, job, "one")
        two = offered(world, job, "two")
        service.close_job(actor=world.admin, job=job)
        with pytest.raises(DomainError):
            hire(world, one, "VT01")
        service.open_job(actor=world.admin, job=job)
        employee = hire(world, one, "VT01")
        assert employee.profile_status == Employee.ProfileState.DRAFT
        job.refresh_from_db()
        assert job.status == "open" and not job.closed_at
        assert service._reserved(job) == 1 and service._filled(job) == 0
        service.close_job(actor=world.admin, job=job)
        with pytest.raises(DomainError):
            service.open_job(actor=world.admin, job=job)
        service.save_job(actor=world.admin, job=job, data={"openings": 2})
        service.open_job(actor=world.admin, job=job)
        with pytest.raises(DomainError):
            hire(world, one, "VT03")
        hire(world, two, "VT02")
        with pytest.raises(DomainError):
            service.save_job(actor=world.admin, job=job, data={"openings": 1})


@pytest.mark.django_db(transaction=True)
def test_concurrent_last_opening(world):
    if connection.vendor != "postgresql":
        pytest.skip("Requires PostgreSQL row locks")
    with tenant_context(world.tenant.pk):
        job = service.open_job(actor=world.admin, job=draft(world))
        people = [offered(world, job, code) for code in ("first", "second")]
    gate = Barrier(2, timeout=10)

    def attempt(index):
        close_old_connections()
        try:
            with tenant_context(world.tenant.pk):
                gate.wait()
                hire(world, people[index], f"VT0{index}")
                return True
        except DomainError:
            return False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, (0, 1))) == [False, True]
    with tenant_context(world.tenant.pk):
        assert Applicant.objects.filter(job=job, status="onboarding").count() == 1
        assert Employee.objects.filter(employee_code__in=["VT00", "VT01"]).count() == 1


def test_skill_tenant_boundary(world, other_tenant):
    with tenant_context(other_tenant.pk):
        foreign = Skill.objects.create(skill_code="FT", skill_name="Outside", skill_category="Design")
    with tenant_context(world.tenant.pk):
        job = draft(world)
        with pytest.raises(DomainError):
            service.save_job(actor=world.admin, job=job, data={"skills": [foreign]})
        assert not job.skill_links.exists()
