import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from kernel.accounts.models import AccessRole, MenuMaster, RolePermission
from kernel.tenancy.context import tenant_context
from modules.hrms.models import JobPosting, Skill

pytestmark = pytest.mark.django_db
BASE = "/api/v1/hrms/jobs/"


def test_vacancy_api(world, client_for):
    hr = client_for(world.hr.user)
    with tenant_context(world.tenant.pk):
        skill = Skill.objects.create(skill_code="API3", skill_name="Drawing", skill_category="Design")
    choices = hr.get(BASE + "choices/")
    assert choices.status_code == 200
    assert str(skill.pk) in {s["id"] for s in choices.json()["skills"]}
    payload = {
        "company": str(world.company.pk),
        "title": "Site Coordinator",
        "openings": 2,
        "skills": [str(skill.pk)],
        "min_annual_ctc": "1000",
    }
    result = hr.post(BASE, payload, format="json")
    assert result.status_code == 201, result.content
    row = result.json()
    assert row["skill_ids"] == [str(skill.pk)]
    assert row["remaining"] == 2 and row["filled"] == 0
    url = BASE + row["id"] + "/"
    assert hr.patch(url, {"max_annual_ctc": 1}, format="json").status_code == 400
    assert hr.patch(url, {"openings": 3}, format="json").json()["remaining"] == 3
    assert hr.post(url + "open/").json()["status"] == "open"
    assert hr.get(BASE, {"search": row["vacancy_code"], "status": "open"}).json()["count"] == 1
    assert hr.post(url + "close/").json()["status"] == "closed"
    actions = {e["action"] for e in hr.get(url + "history/").json()}
    assert {"create", "update", "open", "close"} <= actions


def test_internal_visibility_and_privacy(world, client_for, other_tenant):
    hr = client_for(world.hr.user)
    employee = client_for(world.emp.user)
    with tenant_context(other_tenant.pk):
        foreign = JobPosting.objects.create(title="Outside")
    assert hr.get(f"{BASE}{foreign.pk}/").status_code == 404
    assert employee.get(BASE + "choices/").status_code == 403
    for visibility in ("internal", "external", "both"):
        data = {"company": str(world.company.pk), "title": "QA", "visibility": visibility, "max_annual_ctc": 2000}
        result = hr.post(BASE, data, format="json")
        url = BASE + result.json()["id"] + "/"
        assert employee.get(url).status_code == 404
        assert hr.post(url + "open/").status_code == 200
        response = employee.get(url)
        assert response.status_code == (404 if visibility == "external" else 200)
        assert "max_annual_ctc" not in response.json()
        assert employee.get(url + "history/").status_code == 403
        assert employee.patch(url, {"title": "Change"}, format="json").status_code == 403
        assert hr.post(url + "close/").status_code == 200
        assert employee.get(url).status_code == 404
    assert not employee.get(BASE, {"status": "closed"}).json()["results"]


def test_employee_board_requires_view_grant(world):
    with tenant_context(world.tenant.pk):
        user = world.emp.user
        user.set_password("test-pass-49")
        user.save(update_fields=["password"])
        call_command("seed_navigation", tenant=world.tenant.pk, activate=True)
        job = JobPosting.objects.create(company=world.company, title="Internal", status="open")
        menu = MenuMaster.objects.get(menu_code="vacancy-management", module__module_code="HRMS")
        role = AccessRole.objects.get(code="EMPLOYEE")
    client = APIClient()
    result = client.post("/api/v1/auth/token/", {"username": user.username, "password": "test-pass-49"}, format="json")
    client.credentials(HTTP_AUTHORIZATION="Bearer " + result.data["access"])
    assert client.get(BASE).status_code == 403
    with tenant_context(world.tenant.pk):
        RolePermission.objects.create(role=role, module_id=menu.module_id, menu=menu, can_view=True)
    assert client.get(BASE).status_code == 200
    url = f"{BASE}{job.pk}/"
    assert client.get(url).status_code == 200
    assert client.get(url + "history/").status_code == 403
    assert client.post(url + "close/").status_code == 403
