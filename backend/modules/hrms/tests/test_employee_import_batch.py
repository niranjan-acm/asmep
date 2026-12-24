"""Batch metadata, replay and lifecycle checks for the isolated Django test database."""

from types import SimpleNamespace
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest
from django.core.exceptions import PermissionDenied

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import Company
from modules.hrms.selectors import employee_import_selectors as selectors
from modules.hrms.services import employee_import_batch as service
from modules.hrms.services.employee_import_parser import ImportFileError

pytestmark = pytest.mark.django_db


@pytest.fixture
def request_data(world):
    with (
        tenant_context(world.tenant.id),
        patch.object(selectors, "allowed", return_value=True),
    ):
        yield {
            "actor": world.admin,
            "company_id": world.company.pk,
            "mode": "create",
            "idempotency_key": uuid4(),
            "content": b"PRIVATE_MARKER",
        }


def _target(data, batch):
    return {"actor": data["actor"], "company_id": data["company_id"], "batch_id": batch.pk}


def test_replay_is_read_only_and_audit_is_sanitized(request_data) -> None:
    with patch.object(service, "record_audit") as audit:
        batch, created = service.register_import_batch(**request_data)
        replay, repeated = service.register_import_batch(**request_data)
    assert created and not repeated and batch.pk == replay.pk
    assert batch.status == "uploaded" and len(batch.batch_number) <= 40
    assert len(batch.file_digest) == 64
    audit.assert_called_once()
    assert audit.call_args.kwargs["changes"] == {"status": "uploaded", "mode": "create"}


@pytest.mark.parametrize("key", ["content", "mode", "company_id", "actor"])
def test_key_conflicts(request_data, world, key: str) -> None:
    service.register_import_batch(**request_data)
    replacements = {
        "content": b"changed",
        "mode": "validate",
        "company_id": Company.objects.create(name="Second example").pk,
        "actor": world.hr.user,
    }
    with pytest.raises(DomainError, match="Idempotency"):
        service.register_import_batch(**{**request_data, key: replacements[key]})


@pytest.mark.parametrize("changes", [{"mode": "unknown"}, {"content": b""}, {"idempotency_key": UUID(int=0)}])
def test_invalid_registration(request_data, changes) -> None:
    with pytest.raises(DomainError):
        service.register_import_batch(**{**request_data, **changes})


def test_permission_and_ownership(request_data, world) -> None:
    batch, _ = service.register_import_batch(**request_data)
    target = _target(request_data, batch)
    with pytest.raises(PermissionDenied):
        service.cancel_import_batch(**{**target, "actor": world.hr.user})
    with patch.object(selectors, "allowed", return_value=False), pytest.raises(PermissionDenied):
        service.cancel_import_batch(**target)
    foreign = SimpleNamespace(tenant_id=uuid4())
    with pytest.raises(PermissionDenied):
        service.register_import_batch(**{**request_data, "actor": foreign})


@pytest.mark.parametrize(
    ("mode", "invalid", "expected"),
    [("create", 0, "ready"), ("create", 1, "invalid"), ("validate", 0, "completed")],
)
def test_validation_outcomes(request_data, mode: str, invalid: int, expected: str) -> None:
    data = {**request_data, "mode": mode}
    batch, _ = service.register_import_batch(**data)
    target = _target(data, batch)
    preview = {
        "summary": {"total_rows": 2, "valid_rows": 2 - invalid, "invalid_rows": invalid},
        "can_confirm": mode != "validate" and not invalid,
        "warnings": [{"row_number": 2}, {"row_number": 2}],
    }
    args = {**target, "filename": "sample.xlsx", "content": data["content"]}
    with (
        patch.object(service, "preview_employee_import", return_value=preview) as validate,
        patch.object(service, "_snapshot", return_value=[]) as snapshot,
    ):
        result = service.validate_import_batch(**args)
        with pytest.raises(DomainError):
            service.validate_import_batch(**args)
    validate.assert_called_once()
    assert snapshot.call_count == int(expected == "ready")
    assert result.status == expected
    assert result.warning_rows == 1 and result.error_rows == invalid
    assert result.confirmed_at is None
    assert (result.completed_at is not None) == (mode == "validate")
    if expected == "ready":
        assert service.cancel_import_batch(**target).status == "cancelled"


def test_changed_file_and_cancelled_replay(request_data) -> None:
    batch, _ = service.register_import_batch(**request_data)
    target = _target(request_data, batch)
    with pytest.raises(DomainError):
        service.validate_import_batch(**target, filename="sample.xlsx", content=b"other")
    for _ in range(2):
        assert service.cancel_import_batch(**target).status == "cancelled"
    replay, created = service.register_import_batch(**request_data)
    assert not created and replay.status == "cancelled"


def test_file_failure_is_invalid(request_data) -> None:
    batch, _ = service.register_import_batch(**request_data)
    with patch.object(service, "preview_employee_import", side_effect=ImportFileError("FILE_003", "Invalid")):
        result = service.validate_import_batch(
            **_target(request_data, batch), filename="sample.xlsx", content=request_data["content"]
        )
    assert result.status == "invalid"


def test_audit_failure_rolls_back_registration(request_data) -> None:
    with patch.object(service, "record_audit", side_effect=RuntimeError), pytest.raises(RuntimeError):
        service.register_import_batch(**request_data)
    _, created = service.register_import_batch(**request_data)
    assert created
