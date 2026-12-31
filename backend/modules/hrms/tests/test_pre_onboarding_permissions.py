import pytest
from django.core.exceptions import PermissionDenied

from kernel.tenancy.context import tenant_context
from modules.hrms.models import EmployeeCodeReservation, EmployeeCodeSequence, OnboardingCase, OnboardingHistory
from modules.hrms.services import pre_onboarding as flow
from modules.hrms.tests.test_pre_onboarding import ready
from modules.hrms.tests.test_pre_onboarding_api import ROOT


@pytest.mark.django_db
def test_case_scope(world, client_for, other_tenant):
    with tenant_context(world.tenant.pk):
        app, item = ready(world)
        args = dict(application=app.pk, joining=item.joining)
        with pytest.raises(PermissionDenied):
            flow.start(actor=world.emp.user, **args)
        case = flow.start(actor=world.admin, **args)
    client = client_for(world.emp.user)
    for path in ("", str(case.pk) + "/", str(case.pk) + "/history/", str(case.pk) + "/salary/"):
        assert client.get(ROOT + path).status_code == 403
    with tenant_context(other_tenant.pk):
        for model in (OnboardingCase, EmployeeCodeReservation, EmployeeCodeSequence, OnboardingHistory):
            assert not model.objects.exists()
        with pytest.raises(PermissionDenied):
            flow.start(actor=world.admin, **args)
