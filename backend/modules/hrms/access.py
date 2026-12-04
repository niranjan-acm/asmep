"""Who can see / decide what. The ONE place where role rules live.

Admin/HR : everything.
Manager  : themselves + their whole reporting line (direct and indirect reports); can decide
           leave and attendance for them. Cannot see payroll, bank details or documents of others.
Employee : themselves only.
"""

from kernel.rbac.roles import HR_ROLES, Role
from modules.hrms.models import Employee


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


def scope_team(user, qs, employee_field: str | None = "employee"):
    """HR: all. Manager: self + team. Employee: self. Pass employee_field=None for Employee querysets."""
    if is_hr(user):
        return qs
    me = get_employee(user)
    if me is None:
        return qs.none()
    ids = {me.id}
    if user.role == Role.MANAGER:
        ids |= team_employee_ids(me)
    return qs.filter(**{_lookup(employee_field): ids})


def scope_self(user, qs, employee_field: str | None = "employee"):
    """HR: all. Everyone else (managers included): only their own records."""
    if is_hr(user):
        return qs
    me = get_employee(user)
    if me is None:
        return qs.none()
    return qs.filter(**{_lookup(employee_field): {me.id}})


def can_decide_for(user, target: Employee) -> bool:
    """May `user` approve/reject requests made by `target`? Nobody approves their own."""
    me = get_employee(user)
    if me is not None and me.id == target.id:
        return False
    if is_hr(user):
        return True
    if user.role == Role.MANAGER and me is not None:
        return target.id in team_employee_ids(me)
    return False


def can_act_for(user, target: Employee) -> bool:
    """May `user` create/modify self-service data (documents, bank, leave) for `target`?"""
    return is_hr(user) or target.user_id == user.id
