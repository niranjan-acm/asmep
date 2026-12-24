"""Isolated confirmation tests with synthetic workbooks and real batch records."""

from io import BytesIO
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.core.exceptions import PermissionDenied
from openpyxl import load_workbook

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.selectors import employee_import_selectors as selectors
from modules.hrms.services import employee_import_batch as batches
from modules.hrms.services import employee_import_confirmation as confirmation
from modules.hrms.services.employee_import_batch import register_import_batch, validate_import_batch
from modules.hrms.services.employee_import_template import build_employee_import_template

pytestmark = pytest.mark.django_db


@pytest.fixture
def ready(world):
    company = world.company
    book = load_workbook(BytesIO(build_employee_import_template({"Company": [company.name]})))
    sheet = book["Employee Master"]
    for number in (2, 5):
        values = [f"NEW{number}", "Example", None, "Demo", "01-01-2025", company.name]
        for column, value in enumerate(values, 1):
            sheet.cell(number, column).value = value
    output = BytesIO()
    book.save(output)
    book.close()
    with (
        tenant_context(world.tenant.id),
        patch.object(selectors, "allowed", return_value=True),
    ):
        data = dict(actor=world.admin, company_id=company.pk, content=output.getvalue())
        batch, _ = register_import_batch(**data, mode="create", idempotency_key=uuid4())
        data.update(batch_id=batch.pk, filename="sample.xlsx")
        batch = validate_import_batch(**data)
        assert batch.status == "ready"
        yield batch, {**data, "mode": "create", "confirmed": True}


def test_confirmation_claims_once(ready) -> None:
    batch, args = ready
    assert list(batch.rows.order_by("row_number").values_list("row_number", "action")) == [(2, "create"), (5, "create")]
    claimed = confirmation.confirm_import_batch(**args)
    assert claimed.status == "processing" and claimed.confirmed_at is not None
    with pytest.raises(DomainError):
        confirmation.confirm_import_batch(**args)


@pytest.mark.parametrize("changes", [{"confirmed": False}, {"confirmed": 1}, {"mode": "update"}, {"content": b"other"}])
def test_reject_changed_request(ready, changes) -> None:
    batch, args = ready
    with pytest.raises(DomainError):
        confirmation.confirm_import_batch(**{**args, **changes})
    batch.refresh_from_db()
    assert batch.status == "ready" and batch.confirmed_at is None


def test_recheck_access(ready, world) -> None:
    _, args = ready
    with pytest.raises(PermissionDenied):
        confirmation.confirm_import_batch(**{**args, "actor": world.hr.user})
    with pytest.raises(PermissionDenied):
        confirmation.confirm_import_batch(**{**args, "company_id": uuid4()})
    with patch.object(selectors, "allowed", return_value=False), pytest.raises(PermissionDenied):
        confirmation.confirm_import_batch(**args)


@pytest.mark.parametrize("status", ["completed", "cancelled", "invalid", "failed"])
def test_non_ready_batch(ready, status: str) -> None:
    batch, args = ready
    batch.status = status
    batch.save(update_fields=["status"])
    with pytest.raises(DomainError):
        confirmation.confirm_import_batch(**args)


def test_validate_only_cannot_execute(ready) -> None:
    batch, args = ready
    batch.import_mode = "validate"
    batch.save(update_fields=["import_mode"])
    with pytest.raises(DomainError):
        confirmation.confirm_import_batch(**{**args, "mode": "validate"})


def test_revalidation_failure(ready) -> None:
    _, args = ready
    with (
        patch.object(confirmation, "preview_employee_import", return_value={"can_confirm": False}),
        pytest.raises(DomainError, match="Validation failed"),
    ):
        confirmation.confirm_import_batch(**args)


def test_same_counts_changed_target(ready, world) -> None:
    batch, args = ready
    row = batch.rows.get(row_number=2)
    row.employee = world.emp
    row.save(update_fields=["employee"])
    with pytest.raises(DomainError, match="targets changed"):
        confirmation.confirm_import_batch(**args)


def test_missing_snapshot_blocks_confirmation(ready) -> None:
    _, args = ready
    with (
        patch.object(confirmation, "locked_preview_rows", return_value=[]),
        pytest.raises(DomainError, match="preview rows"),
    ):
        confirmation.confirm_import_batch(**args)


@pytest.mark.parametrize("status", ["submitted", "approved"])
def test_protected_profile_blocks_update_snapshot(ready, world, status: str) -> None:
    batch, args = ready
    target = world.emp
    target.profile_status = status
    preview = {
        "rows": [
            {"row_number": 2, "action": "update"},
            {"row_number": 5, "action": "create"},
        ]
    }
    with (
        patch.object(batches, "locked_import_targets", return_value={"NEW2": target}),
        pytest.raises(DomainError, match="submitted or approved"),
    ):
        batches._snapshot(batch=batch, filename=args["filename"], content=args["content"], preview=preview)


def test_audit_failure_rolls_back_claim(ready) -> None:
    batch, args = ready
    with (
        patch.object(confirmation, "_audit", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        confirmation.confirm_import_batch(**args)
    batch.refresh_from_db()
    assert batch.status == "ready" and batch.confirmed_at is None
