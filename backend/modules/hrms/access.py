"""Tenant HR permissions, delegated rights and employee visibility."""

from django.db.models import F, Q
from django.utils import timezone

from kernel.rbac.policy import Policy, administrator, current_role, hr_rights
from kernel.rbac.roles import HR_ROLES, Role
from kernel.tenancy.context import get_current_tenant_id, tenant_context
from modules.hrms.models import Department, Employee, EmployeeAccess, ScopedRole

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


SCOPED_RIGHTS = frozenset({"employee.view", "attendance.approve", "leave.approve"})


def active_assignments(user):
    if hasattr(user, "active_assignment"):
        return ScopedRole.objects.none()
    now = timezone.now()
    return (
        ScopedRole.objects.filter(
            employee__user_id=user.id,
            employee__tenant_id=user.tenant_id,
            employee__is_deleted=False,
            role__tenant_id=user.tenant_id,
            revoked_at=None,
            is_active=True,
            # Unsupported scopes must never widen access to the whole company.
            branch_id=None,
            project_id=None,
            valid_from__lte=now,
        )
        .filter(Q(user_id=None) | Q(user_id=user.id))
        .filter(Q(expires_at=None) | Q(expires_at__gt=now))
        .filter(
            Q(scope__in=["self", "team"])
            | Q(scope="company", company__tenant_id=user.tenant_id, company__is_active=True)
            | Q(
                scope="department",
                company__tenant_id=user.tenant_id,
                company__is_active=True,
                department__tenant_id=user.tenant_id,
                department__is_active=True,
                department__company_id=F("company_id"),
            )
        )
        .select_related("role")
    )


def scoped_filter(user, me, right: str) -> Q:
    permitted = Q(pk__in=[])
    selected = getattr(user, "active_assignment", None)
    if selected:
        if right not in SCOPED_RIGHTS or right not in hr_rights(selected):
            return permitted
        if selected.scope_type == "branch":
            return Q(branch_id=selected.scope_id, branch__company_id=F("company_id"), branch__is_active=True)
        if selected.scope_type == "company":
            return Q(company_id=selected.scope_id)
        if selected.scope_type == "department":
            return Q(department_id=selected.scope_id)
        if selected.scope_type == "team" and me:
            return Q(pk__in=team_employee_ids(me))
        return permitted
    if right not in SCOPED_RIGHTS:
        return permitted
    for grant in active_assignments(user):
        if right not in grant.role.permissions:
            continue
        if grant.scope == "company":
            permitted |= Q(company_id=grant.company_id)
        elif grant.scope == "department":
            permitted |= Q(company_id=grant.company_id, department_id=grant.department_id)
        elif grant.scope == "team":
            permitted |= Q(pk__in=team_employee_ids(me))
        elif grant.scope == "self":
            permitted |= Q(pk=me.pk)
    return permitted


def is_admin(user) -> bool:
    return administrator(user)


def effective_rights(user) -> set[str]:
    if not user.is_active or not user.tenant_id:
        return set()
    if is_hr(user):
        return set(RIGHTS)
    grant = getattr(user, "active_assignment", None)
    if grant:
        with tenant_context(user.tenant_id):
            return hr_rights(grant) if grant.scope_type == "tenant" else set()
    rights = {"employee.view"} if current_role(user) in (Role.CEO, Role.DIRECTOR) else set()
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
            for role in grant.roles.filter(tenant_id=user.tenant_id):
                rights.update(role.permissions)
    return rights.intersection(RIGHTS)


def allowed(user, right: str) -> bool:
    return right in effective_rights(user)


def ctc_rights(user) -> set[str]:
    if not user.is_active or not user.tenant_id or user.tenant_id != get_current_tenant_id():
        return set()
    grant = getattr(user, "active_assignment", None)
    if grant and (grant.scope_type != "tenant" or grant.user_id != user.pk or grant.role.tenant_id != user.tenant_id):
        return set()
    if not grant and not is_hr(user):
        return set()
    policy = Policy(grant) if grant else None

    def permits(menu, verb):
        return policy is None or policy.permits("HRMS", menu, verb)

    rights = set()
    if permits("ctc-configuration", "view"):
        rights.add("ctc.view")
        if permits("ctc-configuration", "add"):
            rights.add("ctc.create")
        if permits("ctc-configuration", "approve"):
            rights.add("ctc.activate")
    if permits("ctc-calculation", "view") and permits("selected-candidates", "view") and permits("candidates", "edit"):
        rights.add("ctc.calculate")
        if permits("ctc-calculation", "add"):
            rights.add("ctc.save")
        if permits("ctc-calculation", "approve"):
            rights.add("ctc.finalize")
    return rights


def offer_rights(user) -> set[str]:
    if "ctc.calculate" not in ctc_rights(user):
        return set()
    grant = getattr(user, "active_assignment", None)
    policy = Policy(grant) if grant else None
    if policy and not policy.permits("HRMS", "offers", "view"):
        return set()
    return {
        "offer." + action
        for action in ("view", "add", "edit", "approve")
        if not policy or policy.permits("HRMS", "offers", action)
    }


def onboarding_rights(user) -> set[str]:
    if not is_hr(user) or "offer.view" not in offer_rights(user):
        return set()
    grant = getattr(user, "active_assignment", None)
    policy = Policy(grant) if grant else None

    def permits(menu, action):
        return not policy or policy.permits("HRMS", menu, action)

    if not permits("pre-onboarding", "view"):
        return set()
    rights = {"onboarding.view"}
    if permits("pre-onboarding", "add") and permits("employee-master", "add"):
        rights.add("onboarding.start")
    if permits("pre-onboarding", "approve"):
        rights.add("onboarding.approve")
    return rights


JOINING_MENUS = (
    "joining-forms",
    "document-verification",
    "joining-confirmation",
    "appointment-letters",
    "employee-activation",
)


def joining_rights(user) -> set[str]:
    grant = getattr(user, "active_assignment", None)
    if "onboarding.view" not in onboarding_rights(user) or (grant and grant.scope_type != "tenant"):
        return set()
    policy = Policy(grant) if grant else None
    rights = set()
    for menu in JOINING_MENUS:
        if menu == "employee-activation" and not is_admin(user):
            continue
        if policy and not policy.permits("HRMS", menu, "view"):
            continue
        rights.add(menu + ".view")
        if policy and not policy.permits("HRMS", menu, "approve"):
            continue
        if menu == "employee-activation" and policy and not policy.permits("GLOBAL", "users", "add"):
            continue
        rights.add(menu + ".approve")
    return rights


def profile_permissions(user) -> dict:
    rights = effective_rights(user)
    if user.tenant_id:
        with tenant_context(user.tenant_id):
            rights.update(ctc_rights(user))
            rights.update(offer_rights(user))
            rights.update(onboarding_rights(user))
            rights.update(joining_rights(user))
    selected = getattr(user, "active_assignment", None)
    if selected and selected.scope_type in ("team", "company", "department", "branch"):
        rights.update(SCOPED_RIGHTS.intersection(hr_rights(selected)))
    # Navigation hints only. Never turn a scoped role into a tenant-wide authorization.
    if user.is_active:
        for grant in active_assignments(user):
            eligible = {"employee.view"} if grant.scope == "self" else SCOPED_RIGHTS
            rights.update(eligible.intersection(grant.role.permissions))
    return {
        "manage_hr": is_hr(user),
        "manage_access": is_admin(user),
        "rights": sorted(rights),
        "approve_team_requests": current_role(user) in (Role.MANAGER, Role.DEPARTMENT_HEAD)
        or bool(rights & {"leave.approve", "attendance.approve"}),
    }


def department_ids(employee: Employee):
    return Department.objects.filter(head=employee).values_list("id", flat=True)


def is_hr(user) -> bool:
    return current_role(user) in HR_ROLES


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
    if not user.is_active or user.tenant_id != get_current_tenant_id():
        return qs.none()
    if is_hr(user) or (right and allowed(user, right)):
        return qs
    me = get_employee(user)
    if getattr(getattr(user, "active_assignment", None), "scope_type", None) == "branch" and right:
        ids = Employee.objects.filter(scoped_filter(user, me, right), is_deleted=False).values("pk")
        return qs.filter(**{_lookup(employee_field): ids})
    if me is None:
        return qs.none()
    ids = {me.id}
    if current_role(user) == Role.MANAGER:
        ids |= team_employee_ids(me)
    if current_role(user) == Role.DEPARTMENT_HEAD:
        ids.update(
            Employee.objects.filter(department_id__in=department_ids(me), is_deleted=False).values_list("id", flat=True)
        )
    visible = Employee.objects.filter(Q(pk__in=ids) | scoped_filter(user, me, right), is_deleted=False)
    return qs.filter(**{_lookup(employee_field): visible.values("pk")})


def scope_self(user, qs, employee_field: str | None = "employee"):
    """HR: all. Everyone else (managers included): only their own records."""
    if not user.is_active or user.tenant_id != get_current_tenant_id():
        return qs.none()
    if is_hr(user):
        return qs
    me = get_employee(user)
    if me is None:
        return qs.none()
    return qs.filter(**{_lookup(employee_field): {me.id}})


def can_decide_for(user, target: Employee, *, right: str = "") -> bool:
    """May `user` approve/reject requests made by `target`? Nobody approves their own."""
    if not user.is_active or user.tenant_id != get_current_tenant_id() or target.is_deleted:
        return False
    me = get_employee(user)
    if target.tenant_id != user.tenant_id or target.user_id == user.id or (me and me.id == target.id):
        return False
    if is_hr(user) or (right and allowed(user, right)):
        return True
    if me and Employee.objects.filter(scoped_filter(user, me, right), pk=target.pk).exists():
        return True
    if me and current_role(user) == Role.DEPARTMENT_HEAD:
        return target.department_id in department_ids(me)
    if current_role(user) == Role.MANAGER and me is not None:
        return target.id in team_employee_ids(me)
    return False


def can_act_for(user, target: Employee) -> bool:
    """May `user` create/modify self-service data (documents, bank, leave) for `target`?"""
    return (
        user.is_active
        and target.tenant_id == user.tenant_id == get_current_tenant_id()
        and (is_hr(user) or target.user_id == user.id)
    )


def can_review_leave(user, employee: Employee, stage: str) -> bool:
    if not can_decide_for(user, employee, right="leave.approve"):
        return False
    if stage == "hr":
        return is_hr(user)
    reviewer = get_employee(user)
    if stage == "head":
        return bool(reviewer and employee.department_id in department_ids(reviewer))
    if stage == "manager":
        return bool(reviewer and employee.reports_to_id == reviewer.pk)
    return stage == "approver"


def interview_employee(user):
    if not user.is_active or user.tenant_id != get_current_tenant_id():
        return None
    employee = get_employee(user)
    if not employee or employee.status in (Employee.Status.RESIGNED, Employee.Status.TERMINATED):
        return None
    return employee


def payroll_access(user, *, menu, action="view"):
    if not user.is_active or user.tenant_id != get_current_tenant_id():
        return False
    grant = getattr(user, "active_assignment", None)
    rights = effective_rights(user)
    if grant:
        if grant.scope_type != "tenant":
            return False
        policy = Policy(grant)
        if not policy.permits("HRMS", menu, action):
            return False
        rights = hr_rights(grant)
    if action == "view":
        return bool(rights.intersection({"payroll.generate", "payroll.publish"}))
    return ("payroll.publish" if action == "approve" else "payroll.generate") in rights


def compliance_access(*, actor, menu: str, action: str, personal: bool = False) -> bool:
    from kernel.rbac.policy import COMPLIANCE_PERSONAL, assignments, enabled, valid_scope

    if not actor.is_active or actor.tenant_id != get_current_tenant_id():
        return False
    if personal and menu not in COMPLIANCE_PERSONAL:
        return False
    grant = getattr(actor, "active_assignment", None)
    if grant is None:
        return not enabled() and (personal or is_hr(actor))
    current = assignments(actor).filter(pk=grant.pk).first()
    if not current or not valid_scope(current) or current.scope_type == "project":
        return False
    if not personal and (current.scope_type != "tenant" or not is_hr(actor)):
        return False
    return Policy(current).permits("HRMS", menu, action)


def engagement_rights(*, actor, menu: str):
    """Return valid menu actions and whether the selected role can manage company data."""
    from kernel.rbac.policy import ACTIONS, ENGAGEMENT_PERSONAL, assignments, enabled, valid_scope

    if not actor.is_active or actor.tenant_id != get_current_tenant_id():
        return set(), False
    grant = getattr(actor, "active_assignment", None)
    if not grant:
        if enabled():
            return set(), False
        if is_hr(actor):
            return set(ACTIONS), True
        return ({"view", "add", "edit"} if menu in ENGAGEMENT_PERSONAL else set()), False
    current = assignments(actor).filter(pk=grant.pk).first()
    if not current or not valid_scope(current) or current.scope_type == "project":
        return set(), False
    policy = Policy(current)
    module = policy.modules.get("HRMS")
    child = next((m for m in policy.menus if m.menu_code == menu and module and m.module_id == module.pk), None)
    if not child:
        return set(), False
    actions = set(policy.actions(module, child))
    manager = current.scope_type == "tenant" and (is_hr(actor) or (module.pk, child.pk) in policy.rules)
    if not manager and menu not in ENGAGEMENT_PERSONAL:
        return set(), False
    return actions, manager


def exit_rights(*, actor, menu: str):
    """Return valid menu actions and whether the selected role can manage company data."""
    from kernel.rbac.policy import ACTIONS, EXIT_PERSONAL, assignments, enabled, valid_scope

    if not actor.is_active or actor.tenant_id != get_current_tenant_id():
        return set(), False
    grant = getattr(actor, "active_assignment", None)
    if not grant:
        if enabled():
            return set(), False
        if is_hr(actor):
            return set(ACTIONS), True
        return ({"view", "add", "edit", "approve"} if menu in EXIT_PERSONAL else set()), False
    current = assignments(actor).filter(pk=grant.pk).first()
    if not current or not valid_scope(current) or current.scope_type == "project":
        return set(), False
    policy = Policy(current)
    module = policy.modules.get("HRMS")
    child = next((m for m in policy.menus if m.menu_code == menu and module and m.module_id == module.pk), None)
    if not child:
        return set(), False
    actions = set(policy.actions(module, child))
    manager = current.scope_type == "tenant" and (is_hr(actor) or (module.pk, child.pk) in policy.rules)
    if menu in {"exit-interview", "employee-account-closure"}:
        manager = manager and is_hr(actor)
    if not manager and menu not in EXIT_PERSONAL:
        return set(), False
    return actions, manager
