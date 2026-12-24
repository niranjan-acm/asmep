"""Employee template download contract and access boundaries."""

from io import BytesIO
from unittest.mock import patch

import pytest
from openpyxl import load_workbook
from rest_framework.test import APIClient

from kernel.tenancy.context import tenant_context
from modules.hrms.models import Company

from . import test_role_sessions as sessions

setup = sessions.setup
pytestmark = pytest.mark.django_db
URL = "/api/v1/hrms/employees/import-template/"
AUDIT = "modules.hrms.api.v1.views.employee.record_audit"


def test_download_template(setup) -> None:
    world, _ = setup
    client, _ = sessions.login(world.admin)
    with patch(AUDIT) as audit:
        response = client.get(URL, {"company_id": str(world.company.pk)})
    assert response.status_code == 200
    assert response["Content-Type"] == ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    assert response["Content-Disposition"] == ('attachment; filename="ASMEP_Employee_Import_v1.0.xlsx"')
    assert response["Cache-Control"] == "private, no-store"
    book = load_workbook(BytesIO(response.content))
    assert book["Master Data"]["A2"].value == world.company.name
    assert book["Employee Master"]["A2"].value is None
    audit.assert_called_once_with(
        actor=world.admin,
        action="download_import_template",
        entity_type="hrms.Company",
        entity_id=world.company.pk,
        changes={"template_version": "1.0"},
    )


@pytest.mark.parametrize("params", [{}, {"company_id": "invalid"}])
def test_invalid_company_query(setup, params: dict[str, str]) -> None:
    world, _ = setup
    client, _ = sessions.login(world.admin)
    with patch(AUDIT) as audit:
        response = client.get(URL, params)
    assert response.status_code == 400
    assert "company_id" in response.data
    audit.assert_not_called()


def test_template_requires_authentication_and_create_right(setup) -> None:
    world, _ = setup
    params = {"company_id": str(world.company.pk)}
    employee, _ = sessions.login(world.emp.user)
    with patch(AUDIT) as audit:
        assert APIClient().get(URL, params).status_code in (401, 403)
        assert employee.get(URL, params).status_code == 403
    audit.assert_not_called()


def test_foreign_and_inactive_companies_are_denied(setup, other_tenant) -> None:
    world, _ = setup
    client, _ = sessions.login(world.admin)
    with tenant_context(other_tenant.id):
        foreign = Company.objects.create(name="External example")
    with tenant_context(world.tenant.id):
        inactive = Company.objects.create(name="Inactive example", is_active=False)
    with patch(AUDIT) as audit:
        for company in (foreign, inactive):
            response = client.get(URL, {"company_id": str(company.pk)})
            assert response.status_code == 403
    audit.assert_not_called()
