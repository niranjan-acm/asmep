"""Verify access checks and query construction without database access."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.db.models.functions import Lower

from modules.hrms.selectors import employee_import_selectors as selectors


@pytest.mark.parametrize("case", ["missing", "foreign", "restricted", "denied", "inactive"])
def test_rejects_unauthorized_company(case: str) -> None:
    tenant = uuid4()
    actor = SimpleNamespace(tenant_id=uuid4() if case == "foreign" else tenant)
    if case == "restricted":
        actor.active_assignment = SimpleNamespace(scope_type="branch")
    with (
        patch.object(selectors, "get_current_tenant_id", return_value=None if case == "missing" else tenant),
        patch.object(selectors, "allowed", return_value=case != "denied"),
        patch.object(selectors, "Company") as company,
        patch.object(selectors, "Designation") as designation,
    ):
        company.objects.filter.return_value.first.return_value = None
        with pytest.raises(PermissionDenied):
            selectors.employee_import_masters(actor=actor, company_id=uuid4())
        if case != "inactive":
            company.objects.filter.assert_not_called()
        designation.objects.filter.assert_not_called()


def test_master_scope_and_labels() -> None:
    tenant, company_id = uuid4(), uuid4()
    actor = SimpleNamespace(tenant_id=tenant)
    active = {"tenant_id": tenant, "is_active": True}
    local = {**active, "company_id": company_id}
    models = {
        name: MagicMock()
        for name in (
            "Company",
            "Branch",
            "Department",
            "Grade",
            "Location",
            "Designation",
            "EmploymentType",
            "EmployeeStatus",
            "Shift",
        )
    }
    models["Company"].objects.filter.return_value.first.return_value = SimpleNamespace(
        pk=company_id, name="Example", tenant_id=tenant
    )
    branches = models["Branch"].objects.filter.return_value
    branch = SimpleNamespace(branch_name="Office", branch_code="001")
    branches.order_by.return_value = [branch]
    with (
        patch.multiple(selectors, **models),
        patch.object(selectors, "get_current_tenant_id", return_value=tenant),
        patch.object(selectors, "allowed", return_value=True) as allowed,
    ):
        result = selectors.employee_import_masters(actor=actor, company_id=company_id)
    allowed.assert_called_once_with(actor, "employee.create")
    models["Company"].objects.filter.assert_called_once_with(pk=company_id, **active)
    for name in ("Branch", "Department", "Grade"):
        models[name].objects.filter.assert_called_once_with(**local)
    for name in ("EmploymentType", "EmployeeStatus", "Shift"):
        models[name].objects.filter.assert_called_once_with(**active)
    models["Designation"].objects.filter.assert_called_once_with(
        Q(company_id=company_id) | Q(company__isnull=True), **active
    )
    models["Location"].objects.filter.assert_called_once_with(
        Q(branch__isnull=True) | Q(branch__tenant_id=tenant, branch__company_id=company_id, branch__is_active=True),
        **local,
    )
    branches.order_by.assert_called_once_with(Lower("branch_name"), "pk")
    assert result["Company"] == ["Example"]
    assert result["Branch"] == ["Office [001]"]


def test_reference_labels_keep_ambiguous_records() -> None:
    rows = MagicMock()
    first = SimpleNamespace(name="Shared")
    second = SimpleNamespace(name="Shared")
    rows.order_by.return_value = [first, second]
    pairs = selectors._references(rows, "name")
    assert len(pairs) == 2
    assert pairs[0][1] is first
    assert pairs[1][1] is second


def test_import_matches_scope_and_redaction() -> None:
    tenant, company, employee = uuid4(), uuid4(), uuid4()
    actor = SimpleNamespace(tenant_id=tenant)
    codes = {"001", "002", "003"}
    with (
        patch.object(selectors, "get_current_tenant_id", return_value=tenant),
        patch.object(selectors, "allowed", return_value=True),
        patch.object(selectors, "Company") as companies,
        patch.object(selectors, "Employee") as employees,
    ):
        companies.objects.filter.return_value.first.return_value = SimpleNamespace(tenant_id=tenant, pk=company)
        employees.objects.filter.return_value.values_list.return_value = [
            ("001", company, employee),
            ("002", uuid4(), uuid4()),
        ]
        result = selectors.employee_import_matches(actor=actor, company_id=company, codes=codes)
    employees.objects.filter.assert_called_once_with(tenant_id=tenant, is_deleted=False, employee_code__in=codes)
    assert result == {"001": employee, "002": None}


def test_import_matches_denies_foreign_actor_before_lookup() -> None:
    with (
        patch.object(selectors, "get_current_tenant_id", return_value=uuid4()),
        patch.object(selectors, "Employee") as employees,
        pytest.raises(PermissionDenied),
    ):
        selectors.employee_import_matches(actor=SimpleNamespace(tenant_id=uuid4()), company_id=uuid4(), codes={"001"})
    employees.objects.filter.assert_not_called()


def test_reporting_graph_is_scoped_and_retains_ineligible_links() -> None:
    actor = object()
    company = SimpleNamespace(pk=uuid4(), tenant_id=uuid4())
    manager = uuid4()
    with (
        patch.object(selectors, "_authorized_company", return_value=company) as authorize,
        patch.object(selectors.Employee.objects, "filter") as query,
    ):
        query.return_value.values_list.return_value = [
            ("01", uuid4(), manager, "active", None),
            ("02", manager, None, "resigned", False),
            ("03", uuid4(), None, "terminated", False),
            ("04", uuid4(), None, "active", True),
        ]
        records = selectors.employee_reporting_records(actor=actor, company_id=company.pk)
    authorize.assert_called_once_with(actor, company.pk)
    query.assert_called_once_with(tenant_id=company.tenant_id, company_id=company.pk, is_deleted=False)
    assert records["01"].manager_id == manager
    assert records["01"].eligible
    assert all(not records[key].eligible for key in ("02", "03", "04"))
