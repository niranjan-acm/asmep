from datetime import timedelta
from unittest.mock import patch

import pytest
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import OnboardingInvitation
from modules.hrms.selectors.onboarding_invitation import details
from modules.hrms.services import onboarding_auth as auth
from modules.hrms.services import onboarding_invitation as invites
from modules.hrms.services import pre_onboarding
from modules.hrms.tests.test_pre_onboarding import ready

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def local_preview(settings):
    settings.DEBUG = True
    settings.ONBOARDING_PREVIEW = True
    settings.ONBOARDING_ORIGIN = "http://localhost:5173"
    settings.ONBOARDING_EMAIL_ENABLED = False


PASSWORD = "RiverPath!Twelve88"


def new_case(world):
    app, offer = ready(world)
    return pre_onboarding.start(actor=world.admin, application=app.pk, joining=offer.joining)


def issue(world, case, op="send"):
    response = invites.manage(actor=world.admin, pk=case.pk, operation=op)
    assert response["status"] == "preview"
    return response["preview_url"].split("#invite=")[1]


def test_resend_expiry_and_private_history(world):
    with tenant_context(world.tenant.pk):
        case = new_case(world)
        first = issue(world, case)
        with pytest.raises(DomainError):
            issue(world, case)
        item = OnboardingInvitation.objects.get(case=case)
        assert first not in item.digest
        item.expires_at = timezone.now() - timedelta(seconds=1)
        item.save(update_fields=["expires_at"])
        assert details(actor=world.admin, pk=case.pk)["status"] == "expired"
        with pytest.raises(AuthenticationFailed):
            auth.accept(token=first, password=PASSWORD)
        second = issue(world, case, "resend")
        third = issue(world, case, "resend")
        assert second != third
        with pytest.raises(AuthenticationFailed):
            auth.accept(token=second, password=PASSWORD)
        assert third not in str(details(actor=world.admin, pk=case.pk))


def test_delivery_disabled_and_failed(world, settings):
    settings.ONBOARDING_PREVIEW = False
    settings.ONBOARDING_EMAIL_ENABLED = False
    with tenant_context(world.tenant.pk):
        case = new_case(world)
        with pytest.raises(DomainError):
            invites.manage(actor=world.admin, pk=case.pk, operation="send")
        settings.ONBOARDING_EMAIL_ENABLED = True
        settings.ONBOARDING_SMTP_HOST = "smtp.example.invalid"
        settings.ONBOARDING_FROM_EMAIL = "hr@example.invalid"
        with patch.object(invites, "deliver", side_effect=OSError):
            assert invites.manage(actor=world.admin, pk=case.pk, operation="send") == {"status": "failed"}
        with patch.object(invites, "deliver", return_value=True):
            assert invites.manage(actor=world.admin, pk=case.pk, operation="resend") == {"status": "sent"}


def test_employee_cannot_issue(world):
    with tenant_context(world.tenant.pk):
        case = new_case(world)
        with pytest.raises(PermissionDenied):
            invites.manage(actor=world.emp.user, pk=case.pk, operation="send")
        assert not OnboardingInvitation.objects.exists()
