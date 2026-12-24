"""Owner-run employee update and mixed batch regression tests."""

from io import BytesIO
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.core.exceptions import PermissionDenied
from openpyxl import load_workbook

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models.employee import Employee
from modules.hrms.selectors import employee_import_selectors as selectors
from modules.hrms.services import employee_import_update, employee_service
from modules.hrms.services.employee_import_batch import register_import_batch, validate_import_batch
from modules.hrms.services.employee_import_creation import confirm_and_apply_employees
from modules.hrms.services.employee_import_template import build_employee_import_template

pytestmark = pytest.mark.django_db


@pytest.fixture
def prepare_update(world):
    def build(*, mixed=False, unchanged=False):
        emp = world.emp
        emp.middle_name = "Preserved"
        emp.last_name = "Example"
        emp.save(update_fields=["middle_name", "last_name", "updated_at"])
        mode = "upsert" if mixed else "update"
        book = load_workbook(BytesIO(build_employee_import_template({})))
        sheet = book["Employee Master"]
        codes = [emp.employee_code, "NEW042"] if mixed else [emp.employee_code]
        for number, code in enumerate(codes, 2):
            values = [
                code,
                emp.first_name if unchanged else "PRIVATE_MARKER",
                None,
                emp.last_name,
                emp.date_of_joining,
                world.company.name,
            ]
            for column, value in enumerate(values, 1):
                sheet.cell(number, column).value = value
        output = BytesIO()
        book.save(output)
        book.close()
        data = dict(actor=world.admin, company_id=world.company.pk, content=output.getvalue())
        batch, _ = register_import_batch(**data, mode=mode, idempotency_key=uuid4())
        data.update(batch_id=batch.pk, filename="sample.xlsx")
        batch = validate_import_batch(**data)
        assert batch.status == "ready"
        return batch, {**data, "mode": mode, "confirmed": True}

    with (
        tenant_context(world.tenant.id),
        patch.object(selectors, "allowed", return_value=True),
        patch("modules.hrms.services.employee_import_batch.is_hr", return_value=True),
    ):
        yield build


def test_update_preserves_identity_and_blank_fields(prepare_update, world) -> None:
    batch, args = prepare_update()
    emp = world.emp
    identity = (emp.employee_code, emp.company_id, emp.user_id, emp.reports_to_id, emp.department_id)
    with patch.object(employee_service, "record_audit", wraps=employee_service.record_audit) as audit:
        result = confirm_and_apply_employees(**args)
    emp.refresh_from_db()
    assert identity == (emp.employee_code, emp.company_id, emp.user_id, emp.reports_to_id, emp.department_id)
    assert emp.first_name == "PRIVATE_MARKER" and emp.middle_name == "Preserved"
    assert result.updated_count == 1 and result.created_count == 0
    assert batch.rows.get().status == "imported"
    assert audit.call_args.kwargs["changes"] == {"import_batch_id": str(batch.pk), "fields": ["first_name"]}
    with pytest.raises(DomainError):
        confirm_and_apply_employees(**args)


def test_unchanged_row_skips_employee_write(prepare_update, world) -> None:
    batch, args = prepare_update(unchanged=True)
    before = world.emp.updated_at
    with patch.object(employee_import_update, "update_employee") as update:
        result = confirm_and_apply_employees(**args)
    update.assert_not_called()
    world.emp.refresh_from_db()
    assert world.emp.updated_at == before
    assert result.updated_count == 0 and batch.rows.get().status == "skipped"


@pytest.mark.parametrize("status", ["submitted", "approved", "active"])
def test_profile_change_after_preview_blocks_update(prepare_update, world, status: str) -> None:
    batch, args = prepare_update()
    world.emp.profile_status = status
    world.emp.last_name = "Concurrent"
    world.emp.save(update_fields=["profile_status", "last_name", "updated_at"])
    with pytest.raises(DomainError):
        confirm_and_apply_employees(**args)
    batch.refresh_from_db()
    assert batch.status == "ready" and not batch.updated_count


def test_revoked_permission(prepare_update) -> None:
    _, args = prepare_update()
    with patch.object(selectors, "allowed", return_value=False), pytest.raises(PermissionDenied):
        confirm_and_apply_employees(**args)


def test_mixed_failure_rolls_back_create_and_update(prepare_update, world) -> None:
    batch, args = prepare_update(mixed=True)
    before = world.emp.first_name
    with (
        patch.object(employee_import_update, "record_audit", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        confirm_and_apply_employees(**args)
    batch.refresh_from_db()
    world.emp.refresh_from_db()
    assert not Employee.objects.filter(employee_code="NEW042").exists()
    assert world.emp.first_name == before
    assert batch.status == "ready" and batch.confirmed_at is None
    assert batch.created_count == batch.updated_count == 0
    assert batch.rows.filter(status="valid").count() == 2
