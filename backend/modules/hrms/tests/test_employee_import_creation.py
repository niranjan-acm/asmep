"""Owner-run isolated tests for creation, privacy and atomic rollback."""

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
from modules.hrms.services import employee_import_creation as creation
from modules.hrms.services import employee_service
from modules.hrms.services.employee_import_batch import register_import_batch, validate_import_batch
from modules.hrms.services.employee_import_template import build_employee_import_template

pytestmark = pytest.mark.django_db


@pytest.fixture
def prepare(world):
    def build(mode: str = "create"):
        company = world.company
        book = load_workbook(BytesIO(build_employee_import_template({"Company": [company.name]})))
        sheet = book["Employee Master"]
        codes = ["00071", "00072"]
        if mode == "upsert":
            codes.append(world.emp.employee_code)
        for number, code in enumerate(codes, 2):
            values = [code, "Synthetic", None, "Example", "01-01-2025", company.name]
            for column, value in enumerate(values, 1):
                sheet.cell(number, column).value = value
        sheet["O2"] = "00072"
        output = BytesIO()
        book.save(output)
        book.close()
        args = dict(actor=world.admin, company_id=company.pk, content=output.getvalue())
        batch, _ = register_import_batch(**args, mode=mode, idempotency_key=uuid4())
        args.update(batch_id=batch.pk, filename="sample.xlsx")
        batch = validate_import_batch(**args)
        assert batch.status == "ready"
        return batch, {**args, "mode": mode, "confirmed": True}

    with (
        tenant_context(world.tenant.id),
        patch.object(selectors, "allowed", return_value=True),
        patch("modules.hrms.services.employee_import_batch.is_hr", return_value=True),
    ):
        yield build


def test_draft_links_audit_and_event(prepare) -> None:
    batch, args = prepare()
    with (
        patch.object(employee_service, "record_audit", wraps=employee_service.record_audit) as audit,
        patch.object(employee_service, "publish", wraps=employee_service.publish) as publish,
    ):
        result = creation.confirm_and_create_employees(**args)
    assert result.created_count == 2 and result.status == "processing"
    assert publish.call_count == 2
    assert audit.call_count == 3
    for call in audit.call_args_list[:2]:
        assert call.kwargs["changes"] == {"import_batch_id": str(batch.pk)}
    assert audit.call_args.kwargs["changes"] == {"import_batch_id": str(batch.pk), "fields": ["reports_to"]}
    for call in publish.call_args_list:
        assert call.args[0] == "hrms.employee.created.v1"
    rows = list(batch.rows.select_related("employee").order_by("row_number"))
    assert [row.employee.employee_code for row in rows] == ["00071", "00072"]
    for row in rows:
        assert row.status == "imported"
        assert row.employee.profile_status == "draft"
        assert row.employee.company_id == batch.company_id
        assert row.employee.user_id is None
    assert rows[0].employee.reports_to_id == rows[1].employee_id
    assert rows[1].employee.reports_to_id is None
    with pytest.raises(DomainError):
        creation.confirm_and_create_employees(**args)


def test_upsert_creates_and_updates_in_one_claim(prepare, world) -> None:
    batch, args = prepare("upsert")
    result = creation.confirm_and_create_employees(**args)
    assert result.created_count == 2 and result.updated_count == 1
    existing = batch.rows.get(row_number=4)
    assert existing.employee_id == world.emp.pk and existing.status == "imported"
    world.emp.refresh_from_db()
    assert world.emp.first_name == "Synthetic"


def test_second_failure_rolls_back_claim_and_first_employee(prepare) -> None:
    batch, args = prepare()
    original = creation.create_employee

    def fail_second(**data):
        if data["employee_code"] == "00072":
            raise DomainError("Synthetic failure")
        return original(**data)

    with (
        patch.object(creation, "create_employee", side_effect=fail_second),
        pytest.raises(DomainError, match="Synthetic failure"),
    ):
        creation.confirm_and_create_employees(**args)
    batch.refresh_from_db()
    assert batch.status == "ready" and batch.confirmed_at is None and not batch.created_count
    assert not Employee.objects.filter(employee_code="00071").exists()
    assert batch.rows.filter(status="valid", employee_id=None).count() == 2


@pytest.mark.parametrize(
    "changes",
    [{"mode": "validate"}, {"mode": "update"}, {"confirmed": False}, {"content": b"changed"}],
)
def test_rejects_invalid_execution(prepare, changes) -> None:
    batch, args = prepare()
    with pytest.raises(DomainError):
        creation.confirm_and_create_employees(**{**args, **changes})
    batch.refresh_from_db()
    assert batch.status == "ready" and not batch.created_count


def test_rejects_wrong_company(prepare) -> None:
    _, args = prepare()
    with pytest.raises(PermissionDenied):
        creation.confirm_and_create_employees(**{**args, "company_id": uuid4()})
