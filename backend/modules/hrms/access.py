"""Tenant HR permissions, delegated rights and employee visibility."""

from django.db.models import Q
from django.utils import timezone

from kernel.rbac.roles import HR_ROLES, Role
from kernel.tenancy.context import tenant_context
from modules.hrms.models import Department, Employee, EmployeeAccess

# Only these rights may be delegated. Login administration stays separate.
RIGHTS = {
    "employee.view": "Read the employee directory",
    "employee.create": "Create employee profiles",
    "leave.approve": "Review and decide leave requests",
    "attendance.approve": "View attendance and decide corrections",
    "recruitment.manage": "Manage jobs, applicants and hiring",
    "payroll.generate": "View all payslips and generate drafts",
    "payroll.publish": "View all payslips and publish drafts",
}


def is_admin(user) -> bool:
    return user.role == Role.ADMIN and user.is_active and bool(user.tenant_id)


def effective_rights(user) -> set[str]:
    if not user.is_active or not user.tenant_id:
        return set()
    if is_hr(user):
        return set(RIGHTS)
    rights = {"employee.view"} if user.role in (Role.CEO, Role.DIRECTOR) else set()
    # DRF checks permissions before TenantScopedMixin.initial binds the tenant.
    with tenant_context(user.tenant_id):
        grant = (
            EmployeeAccess.objects.filter(
                employee__user_id=user.id, employee__tenant_id=user.tenant_id, employee__is_deleted=False
            )
            .filter(Q(expires_at=None) | Q(expires_at__gt=timezone.now()))
            .first()
        )
        if grant:
            rights.update(grant.permissions)
            for role in grant.roles.all():
                rights.update(role.permissions)
    return rights.intersection(RIGHTS)


def allowed(user, right: str) -> bool:
    return right in effective_rights(user)


def profile_permissions(user) -> dict:
    rights = effective_rights(user)
    return {
        "manage_hr": is_hr(user),
        "manage_access": is_admin(user),
        "rights": sorted(rights),
        "approve_team_requests": user.role in (Role.MANAGER, Role.DEPARTMENT_HEAD)
        or bool(rights & {"leave.approve", "attendance.approve"}),
    }


def department_ids(employee: Employee):
    return Department.objects.filter(head=employee).values_list("id", flat=True)


def is_hr(user) -> bool:
    return getattr(user, "role", None) in HR_ROLES


def get_employee(user) -> Employee | None:
    if not getattr(user, "is_authenticated", False):
        return None
    return Employee.objects.filter(user_id=user.id, is_deleted=False).first()


def team_employee_ids(manager: Employee) -> set:
    """All employees below `manager` in the reporting line (direct + indirect)."""
    seen: set = set()
    frontier = {manager.id}
    while frontier:
        found = set(Employee.objects.filter(reports_to_id__in=frontier, is_deleted=False).values_list("id", flat=True))
        frontier = found - seen - {manager.id}
        seen |= frontier
    return seen


def _lookup(employee_field: str | None) -> str:
    return "id__in" if employee_field is None else f"{employee_field}_id__in"


def scope_team(user, qs, employee_field: str | None = "employee", *, right: str = ""):
    """HR: all. Manager: self + team. Employee: self. Pass employee_field=None for Employee querysets."""
    if is_hr(user) or (right and allowed(user, right)):
        return qs
    me = get_employee(user)
    if me is None:
        return qs.none()
    ids = {me.id}
    if user.role == Role.MANAGER:
        ids |= team_employee_ids(me)
    if user.role == Role.DEPARTMENT_HEAD:
        ids.update(
            Employee.objects.filter(department_id__in=department_ids(me), is_deleted=False).values_list("id", flat=True)
        )
    return qs.filter(**{_lookup(employee_field): ids})


def scope_self(user, qs, employee_field: str | None = "employee"):
    """HR: all. Everyone else (managers included): only their own records."""
    if is_hr(user):
        return qs
    me = get_employee(user)
    if me is None:
        return qs.none()
    return qs.filter(**{_lookup(employee_field): {me.id}})


def can_decide_for(user, target: Employee, *, right: str = "") -> bool:
    """May `user` approve/reject requests made by `target`? Nobody approves their own."""
    me = get_employee(user)
    if target.tenant_id != user.tenant_id or target.user_id == user.id or (me and me.id == target.id):
        return False
    if is_hr(user) or (right and allowed(user, right)):
        return True
    if me and user.role == Role.DEPARTMENT_HEAD:
        return target.department_id in department_ids(me)
    if user.role == Role.MANAGER and me is not None:
        return target.id in team_employee_ids(me)
    return False


def can_act_for(user, target: Employee) -> bool:
    """May `user` create/modify self-service data (documents, bank, leave) for `target`?"""
    return is_hr(user) or target.user_id == user.id
