from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import OnboardingCredential, OnboardingInvitation, OnboardingSession
from modules.hrms.services import onboarding_auth as auth
from modules.hrms.services import onboarding_invitation as invites
from modules.hrms.services import pre_onboarding
from modules.hrms.tests.test_onboarding_invitation import PASSWORD, issue, new_case

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def local_preview(settings):
    settings.DEBUG = True
    settings.ONBOARDING_PREVIEW = True
    settings.ONBOARDING_ORIGIN = "http://localhost:5173"
    settings.ONBOARDING_EMAIL_ENABLED = False


def test_isolated_password_login_and_logout(world, other_tenant):
    with tenant_context(world.tenant.pk):
        case = new_case(world)
        token = issue(world, case)
        with pytest.raises(DomainError):
            auth.accept(token=token, password="1234")
        session = auth.accept(token=token, password=PASSWORD)["session"]
        with pytest.raises(AuthenticationFailed):
            auth.accept(token=token, password=PASSWORD)
        assert not case.employee.user_id
        assert OnboardingCredential.objects.get().password_hash != PASSWORD
        assert OnboardingSession.objects.get().digest != session
        login = auth.profile(auth.authenticate(session))["login"]
        with pytest.raises(AuthenticationFailed):
            auth.login(login=login, password="wrong")
        another = auth.login(login=login, password=PASSWORD)["session"]
        auth.change(session=auth.authenticate(session), current=PASSWORD, password=PASSWORD + "New")
        for value in (session, another):
            with pytest.raises(AuthenticationFailed):
                auth.authenticate(value)
        latest = auth.login(login=login, password=PASSWORD + "New")["session"]
        auth.logout(session=auth.authenticate(latest))
        with pytest.raises(AuthenticationFailed):
            auth.authenticate(latest)
    with tenant_context(other_tenant.pk):
        assert not any(
            model.objects.exists() for model in (OnboardingCredential, OnboardingInvitation, OnboardingSession)
        )
        with pytest.raises(AuthenticationFailed):
            auth.authenticate(str(other_tenant.pk) + "." + session.split(".")[1])


@pytest.mark.parametrize("operation", ["cancelled", "no_show", "revoke", "resend"])
def test_release_revokes_access(world, operation):
    with tenant_context(world.tenant.pk):
        case = new_case(world)
        session = auth.accept(token=issue(world, case), password=PASSWORD)["session"]
        login = auth.profile(auth.authenticate(session))["login"]
        if operation in ("revoke", "resend"):
            invites.manage(actor=world.admin, pk=case.pk, operation=operation)
        else:
            pre_onboarding.end(actor=world.admin, pk=case.pk, status=operation, reason="HR decision")
        with pytest.raises(AuthenticationFailed):
            auth.authenticate(session)
        with pytest.raises(AuthenticationFailed):
            auth.login(login=login, password=PASSWORD)


def test_preview_never_grants_production_access(world, settings):
    with tenant_context(world.tenant.pk):
        case = new_case(world)
        session = auth.accept(token=issue(world, case), password=PASSWORD)["session"]
        login = auth.profile(auth.authenticate(session))["login"]
        settings.DEBUG = False
        with pytest.raises(AuthenticationFailed):
            auth.authenticate(session)
        with pytest.raises(AuthenticationFailed):
            auth.login(login=login, password=PASSWORD)


def test_session_timeout(world):
    with tenant_context(world.tenant.pk):
        case = new_case(world)
        session = auth.accept(token=issue(world, case), password=PASSWORD)["session"]
        OnboardingSession.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
        with pytest.raises(AuthenticationFailed):
            auth.authenticate(session)
