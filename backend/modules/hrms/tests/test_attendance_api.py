import pytest

pytestmark = pytest.mark.django_db
URL = "/api/v1/hrms/attendance-management/"


def test_register_and_export(world, client_for):
    client = client_for(world.hr.user)
    params = {"company": str(world.company.pk), "month": "2025-02-01"}
    result = client.get(URL, params)
    assert result.status_code == 200
    assert any(row["status"] == "weekly_off" for row in result.json()["rows"])
    assert client.get(URL, {**params, "export": "true"}).content.startswith(b"PK")
    assert client.post(URL, {**params, "op": "manual"}, format="json").status_code == 400


def test_employee_calendar(world, client_for):
    response = client_for(world.emp.user).get("/api/v1/hrms/attendance/calendar/?month=2025-02-01")
    assert response.status_code == 200
    assert {day["code"] for day in response.json()["rows"]} == {"E1"}
