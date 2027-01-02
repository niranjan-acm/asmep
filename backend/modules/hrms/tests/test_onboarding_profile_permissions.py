import pytest
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.test import APIClient

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import EmployeeEmergencyContact, OnboardingSession
from modules.hrms.selectors.onboarding_profile import read
from modules.hrms.services import onboarding_auth as auth
from modules.hrms.services.onboarding_profile import save
from modules.hrms.tests.test_onboarding_profile import setup_portal

pytestmark = pytest.mark.django_db
BASE = "/api/v1/hrms/onboarding-portal/"


def test_restricted_only(world, client_for):
    for client in (APIClient(), client_for(world.admin)):
        assert client.get(BASE + "progress/").status_code in (401, 403)
        assert client.post(BASE + "save-section/", {}, format="json").status_code in (401, 403)


def test_ownership_and_revocation(world, settings, monkeypatch, other_tenant):
    case, token = setup_portal(world, settings, monkeypatch)
    with tenant_context(world.tenant.pk):
        session = auth.authenticate(token)
        contact = EmployeeEmergencyContact.objects.create(employee=world.emp, contact_name="Other", mobile="9876543210")
        for row in ({"id": str(contact.pk)}, {"employee": str(case.employee_id)}, {"is_active": "yes"}):
            with pytest.raises(DomainError):
                save(session=session, section="emergency", revision=0, operation="draft", data={"emergency": [row]})
        with tenant_context(other_tenant.pk), pytest.raises(AuthenticationFailed):
            read(session=session)
        from django.utils import timezone

        OnboardingSession.objects.filter(pk=session.pk).update(revoked_at=timezone.now())
        with pytest.raises(AuthenticationFailed):
            save(session=session, section="training", revision=0, operation="skip", data={"training": []})
