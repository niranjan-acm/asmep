import pytest

from kernel.tenancy.context import tenant_context
from modules.hrms.services import offer_document
from modules.hrms.tests.test_offer_management import candidate

ROOT = "/api/v1/hrms/offers/"


@pytest.mark.django_db
def test_offer_api(world, client_for, monkeypatch):
    monkeypatch.setattr(offer_document, "pdf", lambda _: b"%PDF-1.4\n%%EOF")
    client = client_for(world.admin)
    with tenant_context(world.tenant.pk):
        data = candidate(world)
    response = client.post(ROOT, data, format="json")
    assert response.status_code == 201, response.content
    path = ROOT + response.json()["id"] + "/"
    assert client.get(ROOT).json()["count"] == 1
    assert client.get(path + "file/pdf/").content.startswith(b"%PDF")
    result = client.post(path + "decide/", {"version": 1, "operation": "issue"}, format="json")
    assert result.json()["status"] == "issued"
    assert client.post(path + "decide/", {"version": 2, "operation": "accept"}, format="json").status_code == 400
