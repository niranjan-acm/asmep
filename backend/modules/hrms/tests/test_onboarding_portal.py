import pytest
from rest_framework.test import APIClient

from kernel.tenancy.context import tenant_context
from modules.hrms.models import OfferLetterDocument
from modules.hrms.tests.test_onboarding_invitation import PASSWORD, new_case

BASE = "/api/v1/hrms/"
PORTAL = BASE + "onboarding-portal/"


@pytest.mark.django_db
def test_portal_does_not_grant_workforce_access(world, client_for, settings):
    settings.DEBUG = True
    settings.ONBOARDING_PREVIEW = True
    settings.ONBOARDING_ORIGIN = "http://localhost:5173"
    settings.ONBOARDING_EMAIL_ENABLED = False
    with tenant_context(world.tenant.pk):
        case = new_case(world)
        OfferLetterDocument.objects.create(
            offer=case.offer, kind="pdf", content=b"%PDF-sample", created_by=world.admin, updated_by=world.admin
        )
    hr = client_for(world.admin)
    path = BASE + "onboarding-cases/" + str(case.pk) + "/"
    command = path + "manage-invitation/"
    assert hr.get(path + "invitation/").json()["status"] == "not_sent"
    assert client_for(world.emp.user).post(command, {"operation": "send"}, format="json").status_code == 403
    result = hr.post(command, {"operation": "send"}, format="json")
    assert result.status_code == 200, result.content
    token = result.json()["preview_url"].split("#invite=")[1]
    client = APIClient()
    assert client.get(PORTAL + "profile/").status_code in (401, 403)
    response = client.post(PORTAL + "accept/", {"token": token, "password": PASSWORD}, format="json")
    assert response.status_code == 200, response.content
    client.credentials(HTTP_AUTHORIZATION="Onboarding " + response.json()["session"])
    profile = client.get(PORTAL + "profile/?employee=other").json()
    assert profile["code"] == case.employee.employee_code and "salary" not in profile
    assert client.get(PORTAL + "offer/").content == b"%PDF-sample"
    for resource in ("me/", "employees/", "onboarding-cases/", "offers/"):
        assert client.get(BASE + resource).status_code in (401, 403)
    assert hr.post(command, {"operation": "revoke"}, format="json").status_code == 200
    assert client.get(PORTAL + "profile/").status_code in (401, 403)
