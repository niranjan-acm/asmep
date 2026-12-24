"""Multipart preview integration tests using synthetic workbooks."""

from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import load_workbook
from rest_framework.test import APIClient

from kernel.tenancy.context import tenant_context
from modules.hrms.models import Company, Employee
from modules.hrms.services.employee_import_parser import MAX_UPLOAD
from modules.hrms.services.employee_import_template import build_employee_import_template

from . import test_role_sessions as sessions

setup = sessions.setup
pytestmark = pytest.mark.django_db
URL = "/api/v1/hrms/employees/import-preview/"


def _data(company, mode="create", code="PREVIEW001"):
    template = build_employee_import_template({"Company": [company.name]})
    book = load_workbook(BytesIO(template))
    sheet = book["Employee Master"]
    for column, value in enumerate([code, "PRIVATE_MARKER", None, "Example", "29-02-2024", company.name], 1):
        sheet.cell(2, column).value = value
    output = BytesIO()
    book.save(output)
    book.close()
    return {
        "file": SimpleUploadedFile("PRIVATE_MARKER.xlsx", output.getvalue()),
        "import_mode": mode,
        "company_id": str(company.pk),
    }


@pytest.mark.parametrize("mode", ["create", "validate", "update", "upsert"])
def test_preview_modes_leave_employees_unchanged(setup, mode: str) -> None:
    world, _ = setup
    client, _ = sessions.login(world.admin)
    response = client.post(URL, _data(world.company, mode), format="multipart")
    assert response.status_code == 200, response.content
    assert response["Cache-Control"] == "private, no-store"
    assert b"PRIVATE_MARKER" not in response.content
    assert response.data["mode"] == mode
    assert "batch_id" not in response.data
    assert response.data["summary"]["total_rows"] == 1
    assert response.data["can_confirm"] == (mode in ("create", "upsert"))
    if mode == "update":
        assert response.data["errors"][0]["code"] == "DUP_004"
    with tenant_context(world.tenant.id):
        assert not Employee.objects.filter(employee_code="PREVIEW001").exists()


def test_invalid_row_returns_sanitized_preview(setup) -> None:
    world, _ = setup
    client, _ = sessions.login(world.admin)
    response = client.post(URL, _data(world.company, code=None), format="multipart")
    assert response.status_code == 200
    assert not response.data["can_confirm"]
    assert response.data["errors"][0]["code"] == "ROW_001"
    assert response.data["rows"][0]["action"] is None
    assert b"PRIVATE_MARKER" not in response.content


@pytest.mark.parametrize("key", ["company_id", "import_mode", "file"])
def test_required_fields(setup, key: str) -> None:
    world, _ = setup
    client, _ = sessions.login(world.admin)
    data = _data(world.company)
    data.pop(key)
    response = client.post(URL, data, format="multipart")
    assert response.status_code == 400
    assert key in response.data


def test_invalid_mode_and_company(setup) -> None:
    world, _ = setup
    client, _ = sessions.login(world.admin)
    data = _data(world.company, "unsupported")
    data["company_id"] = "invalid"
    response = client.post(URL, data, format="multipart")
    assert response.status_code == 400
    assert {"company_id", "import_mode"}.issubset(response.data)


@pytest.mark.parametrize(
    ("filename", "status", "code"),
    [("sample.xls", 400, "FILE_001"), ("sample.xlsx", 400, "FILE_003"), ("large.xlsx", 413, "FILE_002")],
)
def test_file_errors(setup, filename: str, status: int, code: str) -> None:
    world, _ = setup
    client, _ = sessions.login(world.admin)
    data = _data(world.company)
    content = b"x" * (MAX_UPLOAD + 1) if status == 413 else b"PRIVATE_MARKER"
    data["file"] = SimpleUploadedFile(filename, content)
    response = client.post(URL, data, format="multipart")
    assert response.status_code == status
    assert response.data["code"] == code
    assert b"PRIVATE_MARKER" not in response.content


def test_single_multipart_file_required(setup) -> None:
    world, _ = setup
    client, _ = sessions.login(world.admin)
    data = _data(world.company)
    data["file"] = [data["file"], SimpleUploadedFile("second.xlsx", b"x")]
    assert client.post(URL, data, format="multipart").status_code == 400
    assert client.post(URL, {"import_mode": "create"}, format="json").status_code == 415


def test_denies_anonymous_and_employee(setup) -> None:
    world, _ = setup
    employee, _ = sessions.login(world.emp.user)
    for client in (APIClient(), employee):
        response = client.post(URL, _data(world.company), format="multipart")
        assert response.status_code in (401, 403)
        assert b"PRIVATE_MARKER" not in response.content


def test_denies_other_tenant_and_inactive_company(setup, other_tenant) -> None:
    world, _ = setup
    client, _ = sessions.login(world.admin)
    with tenant_context(other_tenant.id):
        foreign = Company.objects.create(name="External example")
    with tenant_context(world.tenant.id):
        inactive = Company.objects.create(name="Inactive example", is_active=False)
    for company in (foreign, inactive):
        response = client.post(URL, _data(company), format="multipart")
        assert response.status_code == 403
