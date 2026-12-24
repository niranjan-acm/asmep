"""Owner-run multipart confirmation and sanitized history API checks."""

from unittest.mock import patch
from uuid import uuid4

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from kernel.tenancy.context import tenant_context
from modules.hrms.models import Employee
from modules.hrms.services import employee_import_execution as execution
from modules.hrms.services.employee_import_parser import MAX_UPLOAD

from . import test_employee_import_preview_api as previews
from . import test_role_sessions as sessions

setup = sessions.setup
pytestmark = pytest.mark.django_db
ROOT = "/api/v1/hrms/employees/"
CONFIRM = ROOT + "import-confirm/"
CANCEL = ROOT + "import-cancel/"
HISTORY = ROOT + "import-history/"


@pytest.fixture
def ready(setup):
    world, _ = setup
    client, _ = sessions.login(world.admin)
    data = previews._data(world.company)
    content = data["file"].read()
    key = str(uuid4())

    def upload(**changes):
        return {
            "company_id": str(world.company.pk),
            "import_mode": "create",
            "file": SimpleUploadedFile("sample.xlsx", content),
            **changes,
        }

    response = client.post(previews.URL, upload(idempotency_key=key), format="multipart")
    assert response.status_code == 200, response.content
    assert response.data["batch_status"] == "ready"
    assert b"PRIVATE_MARKER" not in response.content
    return world, client, upload, response.data["batch_id"], key


def test_confirm_once_and_read_history(ready) -> None:
    world, client, upload, batch, key = ready
    replay = client.post(previews.URL, upload(idempotency_key=key), format="multipart")
    assert replay.data["batch_id"] == batch
    for status in (200, 409):
        response = client.post(CONFIRM, upload(batch_id=batch, confirmed=True), format="multipart")
        assert response.status_code == status, response.content
        if status == 200:
            assert response.data["status"] == "completed"
            assert response.data["created"] == 1
    with tenant_context(world.tenant.id):
        employees = Employee.objects.filter(employee_code="PREVIEW001", profile_status="draft")
        assert employees.count() == 1
    history = client.get(HISTORY, {"status": "completed", "page_size": 1})
    assert history.status_code == 200
    assert history.data["results"][0]["id"] == batch
    detail = client.get(f"{HISTORY}{batch}/")
    assert detail.status_code == 200
    assert detail.data["rows"]["results"][0]["status"] == "imported"
    for result in (history, detail):
        assert result["Cache-Control"] == "private, no-store"
        assert key.encode() not in result.content and b"PRIVATE_MARKER" not in result.content


@pytest.mark.parametrize(("mode", "status"), [("validate", "completed"), ("update", "invalid")])
def test_non_executable_preview(setup, mode: str, status: str) -> None:
    world, _ = setup
    client, _ = sessions.login(world.admin)
    data = previews._data(world.company, mode)
    content = data["file"].read()
    data["file"].seek(0)
    response = client.post(previews.URL, {**data, "idempotency_key": str(uuid4())}, format="multipart")
    assert response.status_code == 200
    assert response.data["batch_status"] == status and not response.data["can_confirm"]
    data.update(
        batch_id=response.data["batch_id"],
        confirmed=True,
        file=SimpleUploadedFile("sample.xlsx", content),
    )
    assert client.post(CONFIRM, data, format="multipart").status_code == 409


def test_cancel_and_block_confirmation(ready) -> None:
    world, client, upload, batch, _ = ready
    payload = {"company_id": str(world.company.pk), "batch_id": batch}
    for _ in range(2):
        response = client.post(CANCEL, payload, format="json")
        assert response.status_code == 200 and response.data["status"] == "cancelled"
    blocked = client.post(CONFIRM, upload(batch_id=batch, confirmed=True), format="multipart")
    assert blocked.status_code == 409


def test_invalid_claims_leave_batch_ready(ready) -> None:
    _, client, upload, batch, key = ready
    changed = SimpleUploadedFile("changed.xlsx", b"changed")
    assert client.post(previews.URL, upload(idempotency_key=key, file=changed), format="multipart").status_code == 409
    for changes, status in [
        ({}, 400),
        ({"confirmed": False}, 400),
        ({"confirmed": True, "import_mode": "upsert"}, 409),
        ({"confirmed": True, "file": SimpleUploadedFile("x.xlsx", b"changed")}, 409),
        ({"confirmed": True, "file": SimpleUploadedFile("x.xlsx", b"x" * (MAX_UPLOAD + 1))}, 413),
    ]:
        response = client.post(CONFIRM, upload(batch_id=batch, **changes), format="multipart")
        assert response.status_code == status
    assert client.get(f"{HISTORY}{batch}/").data["batch"]["status"] == "ready"


def test_denied_employee_and_invalid_history_filters(ready) -> None:
    world, client, upload, batch, _ = ready
    employee, _ = sessions.login(world.emp.user)
    for url in (HISTORY, f"{HISTORY}{batch}/"):
        assert employee.get(url).status_code == 403
    assert employee.post(CONFIRM, upload(batch_id=batch, confirmed=True), format="multipart").status_code == 403
    assert employee.post(CANCEL, {}, format="json").status_code == 403
    assert client.get(HISTORY, {"page_size": 101}).status_code == 400
    assert client.get(f"{HISTORY}bad/").status_code == 400
    assert client.get(f"{HISTORY}{uuid4()}/").status_code == 403


def test_failed_execution_returns_sanitized_outcome(ready) -> None:
    _, client, upload, batch, _ = ready
    with patch.object(execution, "_reconcile", side_effect=RuntimeError("PRIVATE_MARKER")):
        response = client.post(CONFIRM, upload(batch_id=batch, confirmed=True), format="multipart")
    assert response.status_code == 200 and response.data["status"] == "failed"
    assert response.data["error_code"] == "EXEC_COUNTS"
    detail = client.get(f"{HISTORY}{batch}/")
    assert detail.data["failure"]["code"] == "EXEC_COUNTS"
    assert b"PRIVATE_MARKER" not in response.content + detail.content
