from dataclasses import asdict

import pytest
from django.utils import timezone

from kernel.tenancy.context import tenant_context
from modules.hrms.models import Applicant, JobPosting
from modules.hrms.services.ctc_calculator import Rules
from modules.hrms.services.ctc_service import RATES

pytestmark = pytest.mark.django_db
CONFIG = "/api/v1/hrms/ctc-configurations/"
PROPOSALS = "/api/v1/hrms/ctc-proposals/"


def test_configuration_preview_save_and_finalize(world, client_for):
    client = client_for(world.hr.user)
    with tenant_context(world.tenant.pk):
        job = JobPosting.objects.create(company=world.company, title="QA", status="open")
        app = Applicant.objects.create(
            job=job, full_name="Test", status="selected", expected_salary=600000, email="qa@example.invalid"
        )
    payload = {
        "name": "Company rules",
        "company": str(world.company.pk),
        "effective_from": timezone.localdate().isoformat(),
        "allowance_slabs": [{"gross_from": "0", "medical": "1250", "conveyance": "1600"}],
        "professional_tax_slabs": [],
        **{k: str(v) for k, v in asdict(Rules()).items() if k in RATES},
    }
    created = client.post(CONFIG, payload, format="json")
    assert created.status_code == 201, created.content
    assert created.json()["status"] == "draft"
    path = CONFIG + created.json()["id"] + "/activate/"
    assert client.post(path, {}, format="json").status_code == 200
    assert client.get(CONFIG).json()["versions"][0]["status"] == "active"
    application = {"application": str(app.pk)}
    data = {
        **application,
        "inputs": {
            "mode": "annual_ctc_fixed_pf",
            "amount": "600000",
            "monthly_professional_tax": "200",
            "monthly_reimbursement": "0",
            "annual_variable_pay": "0",
            "annual_estimated_tds": "0",
        },
    }
    result = client.post(PROPOSALS + "preview/", data, format="json")
    assert result.status_code == 200, result.content
    assert "no-store" in result["Cache-Control"]
    assert result.json()["monthly"]["employee_pf"] == "1800.00"
    assert client.get(PROPOSALS, application).json()["history"] == []
    save = {**data, "reviewed": result.json(), "revision": 0}
    response = client.post(PROPOSALS, save, format="json")
    assert response.status_code == 201, response.content
    assert client.post(PROPOSALS, save, format="json").status_code == 400
    decision = {**application, "proposal": response.json()["id"]}
    assert client.post(PROPOSALS + "finalize/", decision, format="json").json()["finalized_at"]
    assert client.get(PROPOSALS, application).json()["history"][0]["snapshot"] == result.json()


def test_invalid_inputs(world, client_for):
    client = client_for(world.admin)
    assert client.post(CONFIG, {}, format="json").status_code == 400
    assert client.get(PROPOSALS).status_code == 400
    assert client.post(PROPOSALS + "preview/", {}, format="json").status_code == 400
