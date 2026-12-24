"""Second-pass reporting assignment and atomic rollback checks."""

from io import BytesIO
from unittest.mock import patch
from uuid import uuid4

import pytest
from openpyxl import load_workbook

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from modules.hrms.models.employee import Employee
from modules.hrms.selectors import employee_import_selectors as selectors
from modules.hrms.services import employee_import_assignment as assignment
from modules.hrms.services.employee_import_batch import register_import_batch, validate_import_batch
from modules.hrms.services.employee_import_creation import confirm_and_apply_employees
from modules.hrms.services.employee_import_template import build_employee_import_template

pytestmark = pytest.mark.django_db


@pytest.fixture
def prepare_links(world):
    def build(pairs, mode="update", change_name=False):
        book = load_workbook(BytesIO(build_employee_import_template({})))
        sheet = book["Employee Master"]
        for number, (employee, manager) in enumerate(pairs, 2):
            employee.last_name = "Example"
            employee.save(update_fields=["last_name", "updated_at"])
            code = employee.employee_code if mode == "update" else f"NEW{number}"
            values = [
                code,
                "Changed" if change_name else employee.first_name,
                None,
                employee.last_name,
                employee.date_of_joining,
                world.company.name,
            ]
            for column, value in enumerate(values, 1):
                sheet.cell(number, column).value = value
            sheet.cell(number, 15).value = manager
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


@pytest.mark.parametrize("change_name", [True, False])
def test_manager_change_counted_once(prepare_links, world, change_name) -> None:
    batch, args = prepare_links([(world.emp, "M2")], change_name=change_name)
    result = confirm_and_apply_employees(**args)
    world.emp.refresh_from_db()
    assert world.emp.reports_to_id == world.other_mgr.pk
    assert result.updated_count == 1 and batch.rows.get().status == "imported"


@pytest.mark.parametrize("target", [None, "M1"])
def test_blank_and_unchanged_manager(prepare_links, world, target) -> None:
    batch, args = prepare_links([(world.emp, target)])
    with patch.object(assignment, "update_employee") as update:
        result = confirm_and_apply_employees(**args)
    update.assert_not_called()
    world.emp.refresh_from_db()
    assert world.emp.reports_to_id == world.mgr.pk
    assert result.updated_count == 0 and batch.rows.get().status == "skipped"


def test_move_report_before_reversing_link(prepare_links, world) -> None:
    # E1 currently reports to M1. Move E1 to M2 before assigning M1 to E1.
    _, args = prepare_links([(world.mgr, "E1"), (world.emp, "M2")])
    result = confirm_and_apply_employees(**args)
    world.mgr.refresh_from_db()
    world.emp.refresh_from_db()
    assert world.mgr.reports_to_id == world.emp.pk
    assert world.emp.reports_to_id == world.other_mgr.pk
    assert result.updated_count == 2


def test_assignment_failure_rolls_back_creation(prepare_links, world) -> None:
    batch, args = prepare_links([(world.emp, "NEW3"), (world.emp2, None)], mode="create")
    with (
        patch.object(assignment, "update_employee", side_effect=DomainError("Synthetic failure")),
        pytest.raises(DomainError, match="Synthetic failure"),
    ):
        confirm_and_apply_employees(**args)
    batch.refresh_from_db()
    assert batch.status == "ready" and batch.confirmed_at is None
    assert batch.created_count == 0 and batch.rows.filter(employee_id=None).count() == 2
    assert not Employee.objects.filter(employee_code__in=["NEW2", "NEW3"]).exists()


def test_graph_includes_unchanged_intermediate_links() -> None:
    a, b, c, d = uuid4(), uuid4(), uuid4(), uuid4()
    current = {a: None, b: c, c: a, d: None}
    order = assignment._assignment_order(current=current, proposed={a: b, c: d})
    assert order.index(c) < order.index(b) < order.index(a)
    with pytest.raises(DomainError, match="cycle"):
        assignment._assignment_order(current=current, proposed={a: b})


def test_out_of_scope_ancestor_blocks_assignment() -> None:
    a, b = uuid4(), uuid4()
    with pytest.raises(DomainError, match="unavailable"):
        assignment._assignment_order(current={a: None, b: uuid4()}, proposed={a: b})
