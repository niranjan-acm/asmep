import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms.tests.test_pre_onboarding import ready

ROOT = "/api/v1/hrms/onboarding-cases/"


@pytest.mark.django_db
def test_case_endpoints(world, client_for):
    client = client_for(world.admin)
    with tenant_context(world.tenant.pk):
        app, item = ready(world)
    data = {"application": str(app.pk), "offer": str(item.pk)}
    assert client.get(ROOT + "preview/", data).json()["email"] == app.email
    data["joining"] = item.joining.isoformat()
    result = client.post(ROOT + "start/", data, format="json")
    assert result.status_code == 201, result.content
    assert client.post(ROOT + "start/", data, format="json").status_code == 400
    case = result.json()
    url = ROOT + case["id"] + "/"
    assert client.get(ROOT, {"search": case["code"]}).json()["reserved"] == 1
    assert client.get(url).json()["status"] == "initiated"
    assert client.get(url + "salary/").json()["annual"]["total_ctc"]
    assert client.post(url + "cancel/", {"reason": "Changed plans"}, format="json").json()["status"] == "cancelled"
    assert len(client.get(url + "history/").json()) == 2
    assert client.get(ROOT).json()["reserved"] == 0
