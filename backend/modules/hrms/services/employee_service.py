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
from modules.hrms.access import can_act_for, is_admin, is_hr, team_employee_ids
from modules.hrms.models import BankDetail, Employee, EmployeeDocument
from modules.hrms.services import leave_service

User = get_user_model()
SELF_EDITABLE = {
    "phone",
    "personal_email",
    "address",
    "emergency_contact_name",
    "emergency_contact_phone",
}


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
    if reports_to.is_deleted or reports_to.status in ("resigned", "terminated"):
        raise DomainError("The selected manager is not an active employee.")
    if employee is not None:
        if reports_to.id == employee.id:
            raise DomainError("An employee cannot report to themselves.")
        if reports_to.id in team_employee_ids(employee):
            raise DomainError("This would create a circular reporting line.")


@transaction.atomic
def create_employee(*, actor, **data) -> Employee:
    _check_organization(data)
    _check_manager(None, data.get("reports_to"))
    leaving, joining = data.get("date_of_leaving"), data["date_of_joining"]
    if leaving and leaving < joining:
        raise DomainError("date_of_leaving cannot be before date_of_joining.")
    if Employee.objects.filter(employee_code=data["employee_code"], is_deleted=False).exists():
        raise DomainError(f"Employee code '{data['employee_code']}' already exists.")

    employee = Employee.objects.create(**data)
    leave_service.allocate_balances(year=timezone.localdate().year, employee=employee)
    record_audit(
        action="create",
        entity_type="hrms.Employee",
        entity_id=employee.id,
        actor=actor,
        changes={"employee_code": employee.employee_code, "name": employee.full_name},
    )
    publish(
        "hrms.employee.created.v1",
        {"employee_id": str(employee.id), "employee_code": employee.employee_code},
    )
    return employee


@transaction.atomic
def update_employee(*, actor, employee: Employee, **data) -> Employee:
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
            changes[field] = str(getattr(value, "pk", value))
            setattr(employee, field, value)
    if changes:
        employee.save()
        record_audit(
            action="update",
            entity_type="hrms.Employee",
            entity_id=employee.id,
            actor=actor,
            changes=changes,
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
def offboard_employee(*, actor, employee: Employee, date_of_leaving, status: str) -> Employee:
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
    employee.save(update_fields=["status", "date_of_leaving", "updated_at"])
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
    if not can_act_for(actor, employee):
        raise PermissionDeniedError("You can only upload your own documents.")
    doc = EmployeeDocument.objects.create(employee=employee, uploaded_by=actor, **data)
    record_audit(
        action="upload_document",
        entity_type="hrms.EmployeeDocument",
        entity_id=doc.id,
        actor=actor,
        changes={"employee": str(employee.id), "title": doc.title},
    )
    return doc


@transaction.atomic
def verify_document(*, actor, document: EmployeeDocument) -> EmployeeDocument:
    if not is_hr(actor):
        raise PermissionDeniedError("Only HR can verify documents.")
    document.is_verified = True
    document.save(update_fields=["is_verified", "updated_at"])
    record_audit(action="verify", entity_type="hrms.EmployeeDocument", entity_id=document.id, actor=actor)
    return document


@transaction.atomic
def upsert_bank_detail(*, actor, employee: Employee, **data) -> BankDetail:
    if not can_act_for(actor, employee):
        raise PermissionDeniedError("You can only manage your own bank details.")
    bank, created = BankDetail.objects.update_or_create(employee=employee, defaults=data)
    record_audit(
        action="create" if created else "update",
        entity_type="hrms.BankDetail",
        entity_id=bank.id,
        actor=actor,
        changes={"employee": str(employee.id), "bank_name": bank.bank_name},
    )
    return bank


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
