import pytest
from rest_framework.test import APIClient

from modules.hrms.tests.test_onboarding_profile import setup_portal

pytestmark = pytest.mark.django_db
BASE = "/api/v1/hrms/onboarding-portal/"


def test_section_api(world, settings, monkeypatch):
    case, token = setup_portal(world, settings, monkeypatch)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION="Onboarding " + token)
    assert client.get(BASE + "progress/").json()["code"] == case.employee.employee_code
    url = BASE + "sections/addresses/"
    form = client.get(url).json()
    assert len(form["data"]["addresses"]) == 2
    body = {"section": "addresses", "revision": 0, "operation": "draft", "data": form["data"]}
    result = client.post(BASE + "save-section/", body, format="json")
    assert result.status_code == 200, result.content
    assert client.get(url).json()["revision"] == 1
    assert client.post(BASE + "save-section/", {**body, "employee": "other"}, format="json").status_code == 400
