"""Owner-run integration checks for terminal outcomes and rollback boundaries."""

from unittest.mock import patch

import pytest
from django.core.exceptions import PermissionDenied

from kernel.common.exceptions import DomainError
from modules.hrms.models.employee import Employee
from modules.hrms.services import employee_import_creation as creation
from modules.hrms.services import employee_import_execution as execution
from modules.hrms.services import employee_import_update as updates

from . import test_employee_import_creation as creation_tests
from . import test_employee_import_update as update_tests

prepare = creation_tests.prepare
prepare_update = update_tests.prepare_update
pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("mode", ["create", "upsert"])
def test_completed_counts_and_replay(prepare, mode: str) -> None:
    batch, args = prepare(mode)
    result = execution.execute_employee_import(**args)
    batch.refresh_from_db()
    assert batch.status == result.status == "completed"
    assert batch.confirmed_at <= batch.completed_at
    assert result.created == 2 and result.updated == int(mode == "upsert")
    assert result.total == result.created + result.updated
    assert not result.skipped and not result.failed and result.error_code is None
    assert batch.rows.filter(status="imported").count() == result.total
    with pytest.raises(DomainError):
        execution.execute_employee_import(**args)
    assert Employee.objects.filter(employee_code__in=["00071", "00072"]).count() == 2


def test_unchanged_update_completes_as_skipped(prepare_update) -> None:
    batch, args = prepare_update(unchanged=True)
    result = execution.execute_employee_import(**args)
    assert result.status == "completed"
    assert result.skipped == result.total == 1
    assert result.created == result.updated == result.failed == 0
    assert batch.rows.get().status == "skipped"


def test_rejected_claim_leaves_ready(prepare) -> None:
    batch, args = prepare()
    with pytest.raises(DomainError):
        execution.execute_employee_import(**{**args, "confirmed": False})
    batch.refresh_from_db()
    assert batch.status == "ready" and batch.confirmed_at is None


@pytest.mark.parametrize("stage", ["create", "update", "manager", "counts", "completion"])
def test_failed_execution_is_atomic(prepare, world, stage: str) -> None:
    batch, args = prepare("upsert")
    original_name = world.emp.first_name
    failure = RuntimeError("PRIVATE_MARKER")
    if stage == "create":
        fault = patch.object(creation, "create_employee", side_effect=failure)
    elif stage == "update":
        fault = patch.object(updates, "update_employee", side_effect=failure)
    elif stage == "manager":
        fault = patch.object(creation, "_assign_managers", side_effect=failure)
    elif stage == "counts":
        apply = execution._apply_confirmed_employees

        def corrupt_count(**kwargs):
            changed = apply(**kwargs)
            changed.updated_count = 99
            changed.save(update_fields=["updated_count"])
            return changed

        fault = patch.object(execution, "_apply_confirmed_employees", side_effect=corrupt_count)
    else:
        audit = execution.record_audit

        def reject_completion(**kwargs):
            if kwargs["action"] == "import_completed":
                raise failure
            return audit(**kwargs)

        fault = patch.object(execution, "record_audit", side_effect=reject_completion)

    with fault:
        result = execution.execute_employee_import(**args)
    batch.refresh_from_db()
    world.emp.refresh_from_db()
    assert batch.status == result.status == "failed"
    assert result.failed == result.total == 3
    assert result.created == result.updated == result.skipped == 0
    assert batch.created_count == batch.updated_count == 0
    assert batch.completed_at and batch.confirmed_at
    assert "PRIVATE_MARKER" not in repr(result)
    assert result.error_code == {"counts": "EXEC_COUNTS", "completion": "EXEC_FINALIZE"}.get(stage, "EXEC_WRITE")
    assert world.emp.first_name == original_name
    assert not Employee.objects.filter(employee_code__in=["00071", "00072"]).exists()
    assert batch.rows.filter(status="valid").count() == 3
    with pytest.raises(DomainError):
        execution.execute_employee_import(**args)


def test_permission_loss_reverts_claim(prepare) -> None:
    batch, args = prepare()
    with (
        patch.object(creation, "_assign_managers", side_effect=PermissionDenied),
        pytest.raises(PermissionDenied),
    ):
        execution.execute_employee_import(**args)
    batch.refresh_from_db()
    assert batch.status == "ready" and batch.confirmed_at is None
    assert not Employee.objects.filter(employee_code="00071").exists()


def test_failure_audit_error_reverts_entire_claim(prepare) -> None:
    batch, args = prepare()
    with (
        patch.object(execution, "record_audit", side_effect=RuntimeError("Audit unavailable")),
        pytest.raises(RuntimeError, match="Audit unavailable"),
    ):
        execution.execute_employee_import(**args)
    batch.refresh_from_db()
    assert batch.status == "ready" and batch.completed_at is None
    assert not Employee.objects.filter(employee_code="00071").exists()
