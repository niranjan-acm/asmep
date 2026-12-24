"""Employee import schema and model regression checks."""

import uuid

import pytest
from django.core.exceptions import ValidationError
from django.db import models

from kernel.common.models import TenantOwnedModel
from kernel.tenancy.managers import TenantManager
from modules.hrms.models import EmployeeImportBatch, EmployeeImportRow


@pytest.mark.parametrize("model", [EmployeeImportBatch, EmployeeImportRow])
def test_import_models_are_tenant_scoped(model):
    assert issubclass(model, TenantOwnedModel)
    assert isinstance(model.objects, TenantManager)
    assert model._meta.get_field("tenant").null is False


def test_batch_defaults():
    batch = EmployeeImportBatch()
    assert isinstance(batch.pk, uuid.UUID)
    assert batch.import_mode == EmployeeImportBatch.Mode.CREATE
    assert batch.status == EmployeeImportBatch.Status.UPLOADED
    assert batch.template_version == "1.0"
    assert batch.confirmed_at is None
    assert batch.completed_at is None


def test_batch_initial_counts():
    batch = EmployeeImportBatch()
    for field in (
        "total_rows",
        "valid_rows",
        "error_rows",
        "warning_rows",
        "created_count",
        "updated_count",
    ):
        assert getattr(batch, field) == 0


def test_batch_unique_constraints():
    constraints = {
        tuple(constraint.fields)
        for constraint in EmployeeImportBatch._meta.constraints
        if isinstance(constraint, models.UniqueConstraint)
    }
    assert ("tenant", "batch_number") in constraints
    assert ("tenant", "idempotency_key") in constraints


def test_import_modes():
    assert set(EmployeeImportBatch.Mode.values) == {
        "create",
        "update",
        "upsert",
        "validate",
    }


def test_invalid_import_mode():
    field = EmployeeImportBatch._meta.get_field("import_mode")
    with pytest.raises(ValidationError):
        field.clean("unsupported", EmployeeImportBatch())


def test_row_defaults():
    row = EmployeeImportRow()
    assert isinstance(row.pk, uuid.UUID)
    assert row.status == EmployeeImportRow.Status.PENDING
    assert row.employee_id is None
    assert row.error_message == ""
    assert row.warning_message == ""


def test_row_identity_constraint():
    constraints = {
        tuple(constraint.fields)
        for constraint in EmployeeImportRow._meta.constraints
        if isinstance(constraint, models.UniqueConstraint)
    }
    assert ("batch", "sheet_name", "row_number") in constraints


def test_positive_row_constraint():
    constraints = {constraint.name: constraint for constraint in EmployeeImportRow._meta.constraints}
    assert constraints["hr_imp_positive_row"].condition == models.Q(row_number__gte=1)


@pytest.mark.parametrize(
    ("model", "field"),
    [
        (EmployeeImportBatch, "tenant"),
        (EmployeeImportBatch, "company"),
        (EmployeeImportBatch, "imported_by"),
        (EmployeeImportRow, "tenant"),
        (EmployeeImportRow, "batch"),
        (EmployeeImportRow, "employee"),
    ],
)
def test_import_relations_are_protected(model, field):
    relation = model._meta.get_field(field)
    assert relation.remote_field.on_delete is models.PROTECT


@pytest.mark.parametrize("model", [EmployeeImportBatch, EmployeeImportRow])
def test_no_raw_workbook_storage(model):
    field_names = {field.name for field in model._meta.fields}
    assert field_names.isdisjoint({"raw_payload", "raw_data", "workbook", "file_content", "password"})
