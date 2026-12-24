"""Isolated history checks for ownership, pagination, outcomes and redaction."""

import json
from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.core.exceptions import PermissionDenied
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import Company
from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow
from modules.hrms.selectors import employee_import_history as selectors
from modules.hrms.services.employee_import_history import get_import_history, list_import_history

pytestmark = pytest.mark.django_db


@pytest.fixture
def history(world):
    with (
        tenant_context(world.tenant.id),
        patch.object(selectors, "effective_rights", return_value={"employee.view", "employee.create"}),
        patch.object(selectors, "hr_rights", return_value={"employee.view", "employee.create"}),
    ):

        def make(number, **kwargs):
            return EmployeeImportBatch.objects.create(
                company=kwargs.pop("company", world.company),
                imported_by=kwargs.pop("actor", world.admin),
                batch_number=number,
                file_digest="PRIVATE_MARKER",
                idempotency_key=uuid4(),
                **kwargs,
            )

        yield make


def test_list_filters_and_pagination(history, world) -> None:
    other = Company.objects.create(name="Other example")
    first = history("EMP-FIRST", status="completed", total_rows=3, created_count=2)
    history("EMP-SECOND", company=other, import_mode="update")
    history("EMP-THIRD", actor=world.hr.user)
    today = timezone.localdate(first.created_at)
    response = list_import_history(
        actor=world.admin,
        company_id=world.company.pk,
        search="first",
        mode="create",
        status="completed",
        date_from=today,
        date_to=today,
    )
    assert response["count"] == 1
    item = response["results"][0]
    assert item["id"] == str(first.pk) and item["skipped"] == 1
    assert item["imported_by_id"] == str(world.admin.pk)
    assert str(first.idempotency_key) not in json.dumps(response)
    assert "PRIVATE_MARKER" not in json.dumps(response)
    pages = [list_import_history(actor=world.admin, page=n, page_size=1) for n in (1, 2, 3)]
    assert pages[0]["count"] == 2
    assert pages[0]["results"] != pages[1]["results"]
    assert not pages[2]["results"]
    assert not list_import_history(actor=world.admin, date_to=today - timedelta(days=1))["count"]


def test_access_boundaries(history, world, other_tenant) -> None:
    batch = history("EMP-ONE")
    with pytest.raises(PermissionDenied):
        get_import_history(actor=world.hr.user, batch_id=batch.pk)
    with tenant_context(other_tenant.id), pytest.raises(PermissionDenied):
        get_import_history(actor=world.admin, batch_id=batch.pk)
    with (
        patch.object(selectors, "effective_rights", return_value=set()),
        patch.object(selectors, "hr_rights", return_value=set()),
        pytest.raises(PermissionDenied),
    ):
        list_import_history(actor=world.admin)


@pytest.mark.parametrize("code", ["EXEC_WRITE", "EXEC_COUNTS", "EXEC_FINALIZE", "PRIVATE_MARKER"])
def test_rolled_back_rows_and_safe_failure(history, world, code: str) -> None:
    batch = history("EMP-FAILED", status="failed", total_rows=2)
    for number in (8, 2):
        EmployeeImportRow.objects.create(
            batch=batch,
            row_number=number,
            sheet_name="Employee Master",
            status="valid",
            action="create",
            source_ref="PRIVATE_MARKER",
            error_message="PRIVATE_MARKER",
            warning_message="PRIVATE_MARKER",
        )
    record_audit(
        actor=world.admin,
        action="import_failed",
        entity_type="hrms.EmployeeImportBatch",
        entity_id=batch.pk,
        changes={"error_code": code, "detail": "PRIVATE_MARKER"},
    )
    detail = get_import_history(actor=world.admin, batch_id=batch.pk, page_size=1)
    assert detail["failure"]["code"] == ("EXEC_FAILED" if code == "PRIVATE_MARKER" else code)
    assert detail["batch"]["failed"] == 2
    assert detail["rows"]["count"] == 2
    assert detail["rows"]["results"] == [{"row_number": 2, "action": "create", "status": "rolled_back"}]
    assert "PRIVATE_MARKER" not in json.dumps(detail)


def test_completed_row_outcomes(history, world) -> None:
    batch = history("EMP-DONE", status="completed", total_rows=2, updated_count=1)
    for number, status in enumerate(("imported", "skipped"), 2):
        EmployeeImportRow.objects.create(
            batch=batch,
            row_number=number,
            sheet_name="Employee Master",
            status=status,
            action="update",
        )
    detail = get_import_history(actor=world.admin, batch_id=batch.pk)
    assert detail["failure"] is None
    assert [row["status"] for row in detail["rows"]["results"]] == ["imported", "skipped"]


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page_size": 101},
        {"mode": "bad"},
        {"status": "bad"},
        {"date_from": timezone.localdate(), "date_to": timezone.localdate() - timedelta(days=1)},
    ],
)
def test_invalid_filters(history, world, params) -> None:
    with pytest.raises(DomainError):
        list_import_history(actor=world.admin, **params)
