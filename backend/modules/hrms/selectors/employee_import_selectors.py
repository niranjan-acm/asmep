"""Reference lists for a single company's employee import workbook."""

from dataclasses import dataclass
from uuid import UUID

from django.core.exceptions import PermissionDenied
from django.db.models import Model, Q, QuerySet
from django.db.models.functions import Lower

from kernel.tenancy.context import get_current_tenant_id
from modules.hrms.access import allowed
from modules.hrms.models.core import (
    Branch,
    Company,
    Department,
    Designation,
    EmployeeStatus,
    EmploymentType,
    Grade,
    Location,
    Shift,
)
from modules.hrms.models.employee import Employee
from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow


def _references(rows: QuerySet, name: str, code: str | None = None) -> list[tuple[str, Model]]:
    references = []
    for record in rows.order_by(Lower(name), "pk"):
        label = getattr(record, name)
        if code:
            label = f"{label} [{getattr(record, code)}]"
        references.append((label, record))
    return references


def employee_import_masters(*, actor: object, company_id: UUID) -> dict[str, list[str]]:
    references = employee_import_references(actor=actor, company_id=company_id)
    return {key: [label for label, _ in items] for key, items in references.items()}


def _authorized_company(actor: object, company_id: UUID) -> Company:
    """Use the existing employee creation right without expanding narrower grants."""
    tenant_id = get_current_tenant_id()
    if not tenant_id or getattr(actor, "tenant_id", None) != tenant_id:
        raise PermissionDenied
    assignment = getattr(actor, "active_assignment", None)
    if assignment is not None and assignment.scope_type != "tenant":
        raise PermissionDenied
    if not allowed(actor, "employee.create"):
        raise PermissionDenied

    active = {"tenant_id": tenant_id, "is_active": True}
    company = Company.objects.filter(pk=company_id, **active).first()
    if company is None:
        raise PermissionDenied
    return company


@dataclass(frozen=True, repr=False)
class ReportingRecord:
    employee_id: UUID
    manager_id: UUID | None
    eligible: bool


def employee_reporting_records(*, actor: object, company_id: UUID) -> dict[str, ReportingRecord]:
    """Load the company graph once. Never follow manager links outside this scope."""
    company = _authorized_company(actor, company_id)
    rows = Employee.objects.filter(tenant_id=company.tenant_id, company_id=company.pk, is_deleted=False).values_list(
        "employee_code", "pk", "reports_to_id", "status", "employee_status__is_terminal"
    )
    inactive = {Employee.Status.RESIGNED, Employee.Status.TERMINATED}
    return {
        code: ReportingRecord(pk, manager, status not in inactive and not terminal)
        for code, pk, manager, status, terminal in rows
    }


def owned_import_batch(
    *, actor: object, company_id: UUID, batch_id: UUID, for_update: bool = False
) -> EmployeeImportBatch:
    """Resolve an uploader's own batch. Lock only inside the caller's transaction."""
    company = _authorized_company(actor, company_id)
    rows = EmployeeImportBatch.objects.filter(
        pk=batch_id, tenant_id=company.tenant_id, company_id=company.pk, imported_by=actor
    )
    if for_update:
        rows = rows.select_for_update()
    batch = rows.first()
    if batch is None:
        raise PermissionDenied
    return batch


def locked_import_targets(*, batch: EmployeeImportBatch, codes: set[str]) -> dict[str, Employee]:
    """Lock existing targets in stable order within the authorized batch transaction."""
    employees = (
        Employee.objects.select_for_update()
        .filter(tenant_id=batch.tenant_id, is_deleted=False, employee_code__in=codes)
        .only(
            "employee_code",
            "company_id",
            "profile_status",
            "updated_at",
            "first_name",
            "middle_name",
            "last_name",
            "date_of_joining",
            "date_of_leaving",
            "branch_id",
            "department_id",
            "designation_id",
            "location_id",
            "grade_id",
            "employment_type_master_id",
            "employee_status_id",
            "shift_id",
        )
        .order_by("pk")
    )
    return {employee.employee_code: employee for employee in employees}


def locked_reporting_employees(*, batch: EmployeeImportBatch, ids: set[UUID]) -> dict[UUID, Employee]:
    """Lock just the relevant reporting chains in a deterministic order."""
    rows = (
        Employee.objects.select_for_update()
        .filter(tenant_id=batch.tenant_id, company_id=batch.company_id, is_deleted=False, pk__in=ids)
        .order_by("pk")
    )
    return {employee.pk: employee for employee in rows}


def locked_preview_rows(*, batch: EmployeeImportBatch) -> list[EmployeeImportRow]:
    return list(
        EmployeeImportRow.objects.select_for_update()
        .filter(tenant_id=batch.tenant_id, batch_id=batch.pk)
        .order_by("row_number")
    )


def employee_import_matches(*, actor: object, company_id: UUID, codes: set[str]) -> dict[str, UUID | None]:
    """Return local employee IDs. A present key with no ID denotes a company conflict."""
    company = _authorized_company(actor, company_id)
    if not codes:
        return {}
    matches = Employee.objects.filter(
        tenant_id=company.tenant_id, is_deleted=False, employee_code__in=codes
    ).values_list("employee_code", "company_id", "pk")
    return {code: employee_id if owner == company.pk else None for code, owner, employee_id in matches}


def employee_import_references(*, actor: object, company_id: UUID) -> dict[str, list[tuple[str, Model]]]:
    company = _authorized_company(actor, company_id)
    tenant_id = company.tenant_id
    active = {"tenant_id": tenant_id, "is_active": True}

    local = {**active, "company_id": company.pk}
    designations = Designation.objects.filter(Q(company_id=company.pk) | Q(company__isnull=True), **active)
    locations = Location.objects.filter(
        Q(branch__isnull=True) | Q(branch__tenant_id=tenant_id, branch__company_id=company.pk, branch__is_active=True),
        **local,
    )
    return {
        "Company": [(company.name, company)],
        "Branch": _references(Branch.objects.filter(**local), "branch_name", "branch_code"),
        "Department": _references(Department.objects.filter(**local), "name", "code"),
        "Designation": _references(designations, "name"),
        "Location": _references(locations, "name"),
        "Grade": _references(Grade.objects.filter(**local), "grade_name", "grade_code"),
        "Employment Type": _references(EmploymentType.objects.filter(**active), "type_name", "type_code"),
        "Employee Status": _references(EmployeeStatus.objects.filter(**active), "status_name", "status_code"),
        "Shift": _references(Shift.objects.filter(**active), "name"),
    }
