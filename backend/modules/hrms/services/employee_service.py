from uuid import UUID

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from kernel.accounts.models import AccessRole, UserRole
from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.events.publisher import publish
from kernel.rbac.roles import Role
from kernel.tenancy.context import get_current_tenant_id
from modules.hrms.access import is_admin, team_employee_ids
from modules.hrms.models import BankDetail, Employee, EmployeeDocument, EmployeeStatus, EmploymentType, Grade
from modules.hrms.services import employee_records as records
from modules.hrms.services import leave_service

User = get_user_model()
SELF_EDITABLE = {
    "phone",
    "personal_email",
    "address",
    "emergency_contact_name",
    "emergency_contact_phone",
}


def _check_profile_links(actor, data, employee=None):
    tenant = get_current_tenant_id()
    if not tenant or actor.tenant_id != tenant or (employee and employee.tenant_id != tenant):
        raise DomainError("Invalid tenant.")

    if data.get("date_of_birth") and data["date_of_birth"] > timezone.localdate():
        raise DomainError("Birth date cannot be in the future.")

    if data.get("status") != "pre_onboarding" and data.get("date_of_joining"):
        if data["date_of_joining"] > timezone.localdate():
            raise DomainError("Actual joining date cannot be in the future.")

    if {"grade_id", "employment_type_master_id", "employee_status_id"}.intersection(data):
        raise DomainError("Use resolved HR master records.")

    def current(field):
        return data.get(field, getattr(employee, field, None))

    company = current("company")
    if not company or company.tenant_id != tenant:
        raise DomainError("Invalid employee company.")
    for key, model in (
        ("grade", Grade),
        ("employment_type_master", EmploymentType),
        ("employee_status", EmployeeStatus),
    ):
        if key not in data and not (key == "grade" and "company" in data):
            continue
        link = current(key)
        if link is None:
            continue
        if not isinstance(link, model) or not model.objects.filter(pk=link.pk, is_active=True).exists():
            raise DomainError("Select an active HR master in this tenant.")
        if key == "grade" and link.company_id != company.pk:
            raise DomainError("Grade belongs to another company.")
    if employee:
        for legacy, link in (("employment_type", "employment_type_master"), ("status", "employee_status")):
            if legacy in data and data[legacy] != getattr(employee, legacy) and link not in data:
                data[link] = None
    dates = ("confirmation_date", "contract_end_date")
    if "date_of_joining" in data or any(field in data for field in dates):
        for field in dates:
            if current(field) and current(field) < current("date_of_joining"):
                raise DomainError("Confirmation and contract end cannot precede joining.")
    if data.get("notice_period_days") is not None and data["notice_period_days"] < 0:
        raise DomainError("Notice period cannot be negative.")


def _check_organization(data, employee=None):
    if employee and not {"company", "department", "branch", "designation", "location", "shift"}.intersection(data):
        return
    company = data.get("company", getattr(employee, "company", None))
    branch = data.get("branch", getattr(employee, "branch", None))
    if not company or not company.is_active:
        raise DomainError("Select an active company.")
    for key in ("branch", "designation", "department", "location", "shift"):
        row = data.get(key, getattr(employee, key, None))
        if not row:
            continue
        if (
            row.tenant_id != company.tenant_id
            or getattr(row, "company_id", None) not in (None, company.pk)
            or key in data
            and not row.is_active
        ):
            raise DomainError("Invalid organization selection.")
        if key == "location" and branch and row.branch_id and row.branch_id != branch.id:
            raise DomainError("Location belongs to another branch.")


def _check_manager(employee: Employee | None, reports_to: Employee | None) -> None:
    if reports_to is None:
        return
    if reports_to.is_deleted or reports_to.status in ("resigned", "terminated", "pre_onboarding", "not_joined"):
        raise DomainError("The selected manager is not an active employee.")
    if employee is not None:
        if reports_to.id == employee.id:
            raise DomainError("An employee cannot report to themselves.")
        if reports_to.id in team_employee_ids(employee):
            raise DomainError("This would create a circular reporting line.")


@transaction.atomic
def create_employee(*, actor, import_batch_id: UUID | None = None, onboarding_reservation=None, **data) -> Employee:
    _check_profile_links(actor, data)
    _check_organization(data)
    _check_manager(None, data.get("reports_to"))
    leaving, joining = data.get("date_of_leaving"), data["date_of_joining"]
    if leaving and leaving < joining:
        raise DomainError("date_of_leaving cannot be before date_of_joining.")
    if Employee.objects.filter(employee_code=data["employee_code"], is_deleted=False).exists():
        if import_batch_id is not None:
            raise DomainError("Employee code already exists. Repeat import validation.")
        raise DomainError(f"Employee code '{data['employee_code']}' already exists.")

    from modules.hrms.services.employee_code import reserve

    if onboarding_reservation is None:
        if data.get("status") in ("pre_onboarding", "not_joined"):
            raise DomainError("Start pre-onboarding from a signed offer.")
        reserve(actor=actor, code=data["employee_code"])
    elif (
        onboarding_reservation.tenant_id != actor.tenant_id
        or onboarding_reservation.code != data["employee_code"]
        or data["profile_status"] != "draft"
        or data["status"] != "pre_onboarding"
    ):
        raise DomainError("Invalid onboarding reservation.")
    employee = Employee.objects.create(**data)
    records.log_changes(employee=employee, actor=actor, previous={}, effective_date=joining)
    if employee.profile_status == "active":
        leave_service.allocate_balances(year=timezone.localdate().year, employee=employee, actor=actor)
    record_audit(
        action="create",
        entity_type="hrms.Employee",
        entity_id=employee.id,
        actor=actor,
        changes=(
            {"import_batch_id": str(import_batch_id)}
            if import_batch_id is not None
            else {"employee_code": employee.employee_code, "name": employee.full_name}
        ),
    )
    if onboarding_reservation is not None:
        return employee
    publish(
        "hrms.employee.created.v1",
        {"employee_id": str(employee.id), "employee_code": employee.employee_code},
    )
    from modules.hrms.services.policy_assignment import enroll

    enroll(actor=actor, employee=employee)
    return employee


@transaction.atomic
def update_employee(*, actor, employee: Employee, import_batch_id: UUID | None = None, **data) -> Employee:
    employee = Employee.objects.select_for_update().get(pk=employee.pk, is_deleted=False)
    previous = records.snapshot(employee)
    if {"status", "company", "date_of_joining", "date_of_leaving"}.intersection(data):
        from modules.hrms.models import EmployeeSeparation

        if EmployeeSeparation.objects.filter(employee=employee).exclude(status__in=["withdrawn", "rejected"]).exists():
            if any(
                getattr(employee, key) != data[key]
                for key in ("status", "company", "date_of_joining", "date_of_leaving")
                if key in data
            ):
                raise DomainError("Resolve the exit case before changing employment details.")
    if employee.status in ("not_joined", "pre_onboarding") or data.get("status") in ("not_joined", "pre_onboarding"):
        raise DomainError("Manage pending employees through Pre-Onboarding.")
    if "employee_code" in data and data["employee_code"] != employee.employee_code:
        from modules.hrms.services.employee_code import reserve

        reserve(actor=actor, code=data["employee_code"])
    if employee.profile_status in ("submitted", "approved"):
        raise DomainError("Return the profile for correction before editing.")
    _check_profile_links(actor, data, employee)
    _check_organization(data, employee)
    if "reports_to" in data:
        _check_manager(employee, data["reports_to"])
    if "employee_code" in data and (
        Employee.objects.filter(employee_code=data["employee_code"], is_deleted=False).exclude(pk=employee.pk).exists()
    ):
        raise DomainError(f"Employee code '{data['employee_code']}' already exists.")
    changes = {}
    for field, value in data.items():
        if getattr(employee, field) != value:
            changes[field] = (
                "[redacted]" if field in {"official_phone", "middle_name"} else str(getattr(value, "pk", value))
            )
            setattr(employee, field, value)
    if changes:
        employee.save()
        records.log_changes(employee=employee, actor=actor, previous=previous, effective_date=timezone.localdate())
        record_audit(
            action="update",
            entity_type="hrms.Employee",
            entity_id=employee.id,
            actor=actor,
            changes=(
                {"import_batch_id": str(import_batch_id), "fields": sorted(changes)}
                if import_batch_id is not None
                else changes
            ),
        )
    return employee


@transaction.atomic
def update_own_profile(*, actor, employee: Employee, **data) -> Employee:
    if employee.user_id != actor.id:
        raise PermissionDeniedError("You can only edit your own profile.")
    forbidden = set(data) - SELF_EDITABLE
    if forbidden:
        raise PermissionDeniedError(f"You cannot edit: {', '.join(sorted(forbidden))}.")
    return update_employee(actor=actor, employee=employee, **data)


@transaction.atomic
def offboard_employee(*, actor, employee: Employee, date_of_leaving, status: str, closure=None) -> Employee:
    from modules.hrms.models import EmployeeSeparation, SeparationType
    from modules.hrms.services.attendance_policy import today

    if date_of_leaving > today(employee.company):
        raise DomainError("Schedule future departures through Exit Management.")
    if closure is None:
        if (
            SeparationType.objects.filter(company=employee.company).exists()
            or EmployeeSeparation.objects.filter(employee=employee).exists()
        ):
            raise DomainError("Use Employee Account Closure for managed exits.")
    elif closure.case.employee_id != employee.pk or closure.case.last != date_of_leaving:
        raise DomainError("Invalid exit closure.")
    employee = Employee.objects.select_for_update().get(pk=employee.pk, is_deleted=False)
    previous = records.snapshot(employee)
    if employee.profile_status != "active":
        raise DomainError("Only active profiles can be offboarded.")
    if status not in (Employee.Status.RESIGNED, Employee.Status.TERMINATED):
        raise DomainError("status must be 'resigned' or 'terminated'.")
    if date_of_leaving < employee.date_of_joining:
        raise DomainError("date_of_leaving cannot be before date_of_joining.")
    if (
        Employee.objects.filter(reports_to=employee, is_deleted=False)
        .exclude(status__in=["resigned", "terminated"])
        .exists()
    ):
        raise DomainError("Reassign this employee's direct reports before offboarding.")

    leave_service.cancel_pending_for(employee, actor=actor)
    if employee.user_id and (
        employee.user_id == actor.id or (employee.user.role == Role.ADMIN and not is_admin(actor))
    ):
        raise PermissionDeniedError("You cannot disable this login.")
    employee.status, employee.date_of_leaving = status, date_of_leaving
    employee.employee_status = None
    employee.save(update_fields=["status", "employee_status", "date_of_leaving", "updated_at"])
    records.log_changes(employee=employee, actor=actor, previous=previous, effective_date=date_of_leaving)
    if employee.user_id:
        User.objects.filter(pk=employee.user_id).update(is_active=False)
    record_audit(
        action="offboard",
        target_user_id=employee.user_id,
        entity_type="hrms.Employee",
        entity_id=employee.id,
        actor=actor,
        changes={"status": status, "date_of_leaving": str(date_of_leaving)},
    )
    publish("hrms.employee.offboarded.v1", {"employee_id": str(employee.id)})
    return employee


def _assert_can_grant(actor, role: str) -> None:
    if role not in Role.values:
        raise DomainError(f"Unknown role '{role}'.")
    if not is_admin(actor):
        raise PermissionDeniedError("Only an Admin can manage login roles.")


def _check_login_target(actor, employee: Employee, role: str) -> None:
    _assert_can_grant(actor, role)
    if employee.tenant_id != actor.tenant_id:
        raise PermissionDeniedError("Invalid tenant.")
    Employee.objects.select_for_update().get(pk=employee.pk, tenant_id=actor.tenant_id, is_deleted=False)
    employee.refresh_from_db()
    if employee.profile_status != "active":
        raise DomainError("Activate the profile before linking a login.")
    if employee.status in ("resigned", "terminated"):
        raise DomainError("This employee has left the company.")


@transaction.atomic
def create_login(*, actor, employee: Employee, username: str, password: str, role: str) -> Employee:
    _check_login_target(actor, employee, role)
    if employee.user_id:
        raise DomainError("This employee already has a login.")
    if User.objects.filter(username=username).exists():
        raise DomainError(f"Username '{username}' is taken.")
    try:
        validate_password(password)
    except DjangoValidationError as exc:
        raise DomainError(" ".join(exc.messages)) from exc
    try:
        with transaction.atomic():
            user = User.objects.create_user(
                username=username,
                password=password,
                email=employee.work_email,
                first_name=employee.first_name,
                last_name=employee.last_name,
                tenant_id=employee.tenant_id,
                role=role,
            )
    except IntegrityError as exc:
        raise DomainError("Could not create the login.") from exc
    employee.user = user
    employee.save(update_fields=["user", "updated_at"])
    baseline = AccessRole.objects.filter(is_system=True, code="EMPLOYEE", is_active=True).first()
    if baseline:
        grant = UserRole.objects.create(user=user, role=baseline, scope_type="self", assigned_by=actor)
        record_audit(
            action="assign_employee",
            actor=actor,
            target_user_id=user.pk,
            entity_type="accounts.UserRole",
            entity_id=grant.pk,
        )
    record_audit(
        action="create_login",
        target_user_id=employee.user_id,
        entity_type="hrms.Employee",
        entity_id=employee.id,
        actor=actor,
        changes={"username": username, "role": role},
    )
    return employee


@transaction.atomic
def set_role(*, actor, employee: Employee, role: str) -> Employee:
    _check_login_target(actor, employee, role)
    if not employee.user_id:
        raise DomainError("This employee has no login yet.")
    if employee.user_id == actor.id:
        raise DomainError("You cannot change your own role.")
    if employee.user.tenant_id != actor.tenant_id:
        raise PermissionDeniedError("Invalid login tenant.")
    old = employee.user.role
    employee.user.role = role
    employee.user.save(update_fields=["role"])
    record_audit(
        action="set_role",
        target_user_id=employee.user_id,
        entity_type="hrms.Employee",
        entity_id=employee.id,
        actor=actor,
        changes={"from": old, "to": role},
    )
    return employee


@transaction.atomic
def add_document(*, actor, employee: Employee, **data) -> EmployeeDocument:
    return records.upload(actor=actor, employee=employee, **data)


@transaction.atomic
def verify_document(*, actor, document: EmployeeDocument) -> EmployeeDocument:
    return records.verify(actor=actor, record=document)


@transaction.atomic
def upsert_bank_detail(*, actor, employee: Employee, **data) -> BankDetail:
    return records.save_bank(actor=actor, employee=employee, **data)


@transaction.atomic
def update_profile_photo(*, actor, employee: Employee, photo) -> Employee:
    if employee.user_id != actor.id:
        raise PermissionDeniedError("You can only change your own profile photo.")
    old_photo = employee.profile_photo
    employee.profile_photo = photo
    employee.save(update_fields=["profile_photo", "updated_at"])
    if old_photo:
        old_photo.delete(save=False)
    record_audit(
        action="update_profile_photo",
        entity_type="hrms.Employee",
        entity_id=employee.id,
        actor=actor,
        changes={"profile_photo": employee.profile_photo.name},
    )
    return employee


@transaction.atomic
def remove_profile_photo(*, actor, employee: Employee) -> Employee:
    if employee.user_id != actor.id:
        raise PermissionDeniedError("You can only change your own profile photo.")
    if not employee.profile_photo:
        return employee
    old_photo = employee.profile_photo
    employee.profile_photo = None
    employee.save(update_fields=["profile_photo", "updated_at"])
    old_photo.delete(save=False)
    record_audit(
        action="remove_profile_photo",
        entity_type="hrms.Employee",
        entity_id=employee.id,
        actor=actor,
        changes={"profile_photo": None},
    )
    return employee
