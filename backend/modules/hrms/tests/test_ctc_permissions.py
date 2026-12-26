import pytest
from django.core.exceptions import PermissionDenied
from django.utils import timezone

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.access import ctc_rights
from modules.hrms.models import Applicant, Company, JobPosting, Location
from modules.hrms.selectors.ctc_selectors import application, companies
from modules.hrms.services.ctc_service import create_configuration

from . import test_role_sessions as sessions

role_setup = sessions.setup
pytestmark = pytest.mark.django_db


def test_ctc_navigation_permissions(role_setup):
    world, _ = role_setup
    admin, _ = sessions.login(world.admin)
    assert admin.get("/api/v1/hrms/ctc-configurations/").status_code == 200
    assert admin.get("/api/v1/hrms/ctc-proposals/").status_code == 400


def test_menu_grants_separate_actions(world, monkeypatch):
    from types import SimpleNamespace

    from modules.hrms import access

    actor = world.hr.user
    actor.active_assignment = SimpleNamespace(
        user_id=actor.pk, role=SimpleNamespace(tenant_id=actor.tenant_id), scope_type="tenant"
    )
    monkeypatch.setattr(
        access, "Policy", lambda grant: SimpleNamespace(permits=lambda mod, menu, verb: verb != "approve")
    )
    with tenant_context(world.tenant.pk):
        assert ctc_rights(actor) == {"ctc.view", "ctc.create", "ctc.calculate", "ctc.save"}
        actor.active_assignment.scope_type = "self"
        assert ctc_rights(actor) == set()


def test_employee_denied(world, client_for):
    with tenant_context(world.tenant.pk), pytest.raises(PermissionDenied):
        companies(world.emp.user)
    client = client_for(world.emp.user)
    assert client.get("/api/v1/hrms/ctc-configurations/").status_code == 403
    response = client.get("/api/v1/hrms/ctc-proposals/", {"application": str(world.company.pk)})
    assert response.status_code == 403


def test_foreign_company_and_application(world, other_tenant):
    with tenant_context(other_tenant.pk):
        company = Company.objects.create(name="Foreign company")
        job = JobPosting.objects.create(company=company, title="QA")
        app = Applicant.objects.create(job=job, status="selected", full_name="Case", email="case@example.invalid")
        with pytest.raises(PermissionDenied):
            application(world.admin, app.pk)
    with tenant_context(world.tenant.pk):
        assert not companies(world.admin).filter(pk=company.pk).exists()
        with pytest.raises(DomainError):
            application(world.admin, app.pk)


def test_other_company_location_is_rejected(world):
    with tenant_context(world.tenant.pk):
        other = Company.objects.create(name="Another company")
        location = Location.objects.create(company=other, name="Office")
        with pytest.raises(DomainError, match="locations"):
            create_configuration(
                actor=world.admin,
                company=world.company.pk,
                effective_from=timezone.localdate(),
                name="Rules",
                allowance_slabs=[{"gross_from": 0, "conveyance": 0, "medical": 0}],
                professional_tax_slabs=[{"location": location.pk, "gross_from": 0, "amount": 100}],
            )
