"""Shared authorization for a single selected assignment."""

from django.conf import settings
from django.db.models import Q
from django.utils import timezone
from django.utils.module_loading import import_string
from rest_framework.permissions import BasePermission

from kernel.accounts.models import AccessRole, MenuMaster, ModuleMaster, RolePermission, UserRole
from kernel.rbac.roles import Role
from kernel.tenancy.context import tenant_context

ACTIONS = ("view", "add", "edit", "delete", "approve")


def enabled() -> bool:
    return AccessRole.objects.filter(is_system=True, code="EMPLOYEE").exists()


def valid_scope(grant: UserRole) -> bool:
    if grant.role.is_system and grant.role.code == "SUPER_ADMIN":
        return grant.scope_type == "tenant" and grant.scope_id is None and grant.user.role == Role.ADMIN
    if grant.scope_type == "tenant":
        return grant.scope_id is None
    return import_string(settings.ROLE_SCOPE_VALIDATOR)(grant)


def assignments(user):
    now = timezone.now()
    return (
        UserRole.objects.filter(
            user=user,
            role__tenant_id=user.tenant_id,
            role__is_active=True,
            is_active=True,
            revoked_at=None,
            valid_from__lte=now,
        )
        .filter(Q(expires_at=None) | Q(expires_at__gt=now))
        .select_related("role", "user")
        .order_by("-is_default", "role__name", "pk")
    )


def current_role(user) -> str:
    grant = getattr(user, "active_assignment", None)
    if grant is None:
        return user.role
    if (
        grant.role.is_system
        and grant.role.code == "SUPER_ADMIN"
        and grant.scope_type == "tenant"
        and user.role == Role.ADMIN
    ):
        return Role.ADMIN
    if grant.scope_type == "tenant" and grant.role.code == "HR" and grant.role.is_system and user.role == Role.HR:
        return Role.HR
    return Role.EMPLOYEE


def administrator(user) -> bool:
    return bool(user.is_active and user.tenant_id and current_role(user) == Role.ADMIN)


class Policy:
    def __init__(self, grant: UserRole):
        self.grant = grant
        self.modules = {
            m.module_code: m for m in ModuleMaster.objects.filter(is_active=True).order_by("sort_order", "pk")
        }
        self.menus = list(MenuMaster.objects.filter(is_active=True).order_by("sort_order", "pk"))
        self.by_id = {m.pk: m for m in self.menus}
        self.rules = {
            (r.module_id, r.menu_id): r for r in RolePermission.objects.filter(role_id=grant.role_id, is_active=True)
        }

    def actions(self, module, menu=None) -> list[str]:
        if self.grant.scope_type == "project" and module.module_code not in ("PMG", "ENGINEERING"):
            return []
        if (
            self.grant.scope_type in ("self", "team", "company", "department", "branch")
            and module.module_code != "HRMS"
        ):
            return []
        keys = []
        if menu:
            if menu.module_id != module.pk:
                return []
            keys.append(menu.pk)
            if menu.parent_id:
                parent = self.by_id.get(menu.parent_id)
                if not parent or parent.module_id != module.pk or parent.parent_id:
                    return []
                keys.append(parent.pk)
        keys.append(None)
        for key in keys:
            rule = self.rules.get((module.pk, key))
            if rule:
                return [action for action in ACTIONS if getattr(rule, "can_" + action)] if rule.can_view else []
        return []

    def permits(self, code, menu_code, action):
        module = self.modules.get(code)
        if not module:
            return False
        menu = next((m for m in self.menus if m.module_id == module.pk and m.menu_code == menu_code), None)
        if menu_code and not menu:
            return False
        return action in self.actions(module, menu)

    def navigation(self):
        modules = []
        actions = {}
        for module in self.modules.values():
            menus = []
            for parent in self.menus:
                if parent.module_id != module.pk or parent.parent_id:
                    continue
                children = []
                for child in self.menus:
                    if child.parent_id != parent.pk:
                        continue
                    rights = self.actions(module, child)
                    if rights:
                        children.append(child.label)
                        actions[str(child.pk)] = rights
                rights = self.actions(module, parent)
                if rights:
                    actions[str(parent.pk)] = rights
                if children or rights:
                    menus.append(
                        {
                            "id": str(parent.pk),
                            "label": parent.label,
                            "menuCode": parent.menu_code or "",
                            "icon": parent.icon,
                            "subMenus": children,
                            "subMenuCodes": [
                                m.menu_code or ""
                                for m in self.menus
                                if m.parent_id == parent.pk and str(m.pk) in actions
                            ],
                            "subMenuIds": [
                                str(m.pk) for m in self.menus if m.parent_id == parent.pk and str(m.pk) in actions
                            ],
                        }
                    )
            rights = self.actions(module)
            if rights:
                actions[str(module.pk)] = rights
            if menus or rights:
                modules.append(
                    {
                        "id": str(module.pk),
                        "code": module.module_code,
                        "name": module.module_name,
                        "icon": module.icon,
                        "menus": menus,
                    }
                )
        return {"modules": modules, "actions": actions}


# API resource keys match the canonical menu codes from the seed manifest.
MASTER_RESOURCES = (
    "CompanyViewSet",
    "BranchViewSet",
    "DepartmentViewSet",
    "DesignationViewSet",
    "GradeViewSet",
    "EmploymentTypeViewSet",
    "EmployeeStatusViewSet",
    "ProjectMasterViewSet",
    "LocationViewSet",
    "DocumentTypeViewSet",
    "RelationshipViewSet",
    "QualificationViewSet",
    "SkillViewSet",
    "RecruitmentSourceViewSet",
    "InterviewTypeViewSet",
)
RESOURCES = {
    "CompanyViewSet": "company-master",
    "BranchViewSet": "branches",
    "GradeViewSet": "grades",
    "EmploymentTypeViewSet": "employment-types",
    "EmployeeStatusViewSet": "employee-statuses",
    "ProjectMasterViewSet": "project-sites",
    "DocumentTypeViewSet": "document-types",
    "RelationshipViewSet": "relationships",
    "QualificationViewSet": "qualifications",
    "SkillViewSet": "skills",
    "RecruitmentSourceViewSet": "recruitment-sources",
    "InterviewTypeViewSet": "interview-types",
    "DepartmentViewSet": "departments",
    "DesignationViewSet": "designations",
    "LocationViewSet": "work-locations",
    "ShiftViewSet": "shifts",
    "EmployeeViewSet": "employee-master",
    "EmployeeDocumentViewSet": "document-verification",
    "BankDetailViewSet": "employee-master",
    "AttendanceViewSet": "mobile-punch",
    "WebPunchView": "mobile-punch",
    "RegularizationViewSet": "regularization",
    "BiometricDeviceViewSet": "attendance-shift-management",
    "LeaveTypeViewSet": "leave-management",
    "HolidayViewSet": "leave-management",
    "LeaveBalanceViewSet": "leave-balance",
    "LeaveRequestViewSet": "applications",
    "SalaryStructureViewSet": "ctc",
    "PayslipViewSet": "payslips",
    "JobPostingViewSet": "vacancy-management",
    "CandidateViewSet": "candidates",
    "JobApplicationViewSet": "job-applications",
    "SelectedCandidateViewSet": "selected-candidates",
    "CTCConfigurationViewSet": "ctc-configuration",
    "CTCProposalViewSet": "ctc-calculation",
    "OfferViewSet": "offers",
    "PreOnboardingViewSet": "pre-onboarding",
    "InterviewViewSet": "interview-schedule",
    "ApplicantViewSet": "candidates",
}
METHODS = {
    "GET": "view",
    "HEAD": "view",
    "OPTIONS": "view",
    "POST": "add",
    "PUT": "edit",
    "PATCH": "edit",
    "DELETE": "delete",
}
CUSTOM = {
    "reschedule": "edit",
    "delivery": "edit",
    "feedback": "edit",
    "parse_resume": "view",
    "duplicates": "view",
    "approve": "approve",
    "reject": "approve",
    "publish": "approve",
    "verify": "approve",
    "move": "edit",
    "open": "edit",
    "close": "edit",
    "cancel": "edit",
    "offboard": "edit",
    "set_role": "edit",
    "revoke_scope": "delete",
    "reset_login": "edit",
}


def hr_rights(grant) -> set[str]:
    policy = Policy(grant)
    resources = {
        "employee.view": ("employee-master", "view"),
        "employee.create": ("employee-master", "add"),
        "leave.approve": ("approvals", "approve"),
        "attendance.approve": ("regularization", "approve"),
        "recruitment.manage": ("candidates", "edit"),
        "payroll.generate": ("payslips", "add"),
        "payroll.publish": ("payslips", "approve"),
    }
    return {key for key, (code, action) in resources.items() if policy.permits("HRMS", code, action)}


class HasRolePermission(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated or not user.tenant_id or not user.is_active or not user.tenant.is_active:
            return False
        with tenant_context(user.tenant_id):
            grant = getattr(user, "active_assignment", None)
            if grant is None:
                return not enabled()
            name = type(view).__name__
            if name in ("MeView", "PasswordView", "MeProfilePhotoView"):
                return True
            action = getattr(view, "action", "")
            verb = METHODS.get(request.method)
            if verb != "view":
                verb = CUSTOM.get(action, verb)
            policy = Policy(grant)
            if name == "JoiningViewSet":
                menu = view.kwargs.get("menu")
                return (
                    grant.scope_type == "tenant"
                    and menu
                    in {
                        "joining-forms",
                        "document-verification",
                        "joining-confirmation",
                        "appointment-letters",
                        "employee-activation",
                    }
                    and policy.permits("HRMS", menu, "view")
                )
            if name == "PreOnboardingViewSet":
                operation = {
                    "start": "add",
                    "cancel": "approve",
                    "no_show": "approve",
                    "manage_invitation": "approve",
                }.get(action, verb)
                return grant.scope_type == "tenant" and policy.permits("HRMS", "pre-onboarding", operation)
            if name == "OfferViewSet":
                return grant.scope_type == "tenant" and policy.permits("HRMS", "offers", "view")
            if name in ("CTCConfigurationViewSet", "CTCProposalViewSet"):
                key = RESOURCES[name]
                if grant.scope_type != "tenant" or not policy.permits("HRMS", key, "view"):
                    return False
                if name == "CTCProposalViewSet" and not policy.permits("HRMS", "selected-candidates", "view"):
                    return False
                required = {
                    "activate": "approve",
                    "deactivate": "approve",
                    "finalize": "approve",
                    "preview": "view",
                }
                return policy.permits("HRMS", key, required.get(action, verb))
            if name == "ApplicantViewSet" and action == "move":
                return grant.scope_type == "tenant" and policy.permits("HRMS", "job-applications", "edit")
            if name == "MyInterviewViewSet":
                return (
                    grant.scope_type in ("self", "tenant")
                    and action in ("list", "feedback")
                    and policy.permits("HRMS", "my-interviews", verb)
                )
            if name == "JobPostingViewSet" and grant.scope_type == "self":
                return (
                    action in ("list", "retrieve")
                    and verb == "view"
                    and policy.permits("HRMS", "vacancy-management", "view")
                )
            if name == "EmployeeViewSet" and action in (
                "import_template",
                "import_preview",
                "import_confirm",
                "import_cancel",
                "import_history",
                "import_history_detail",
            ):
                return (
                    grant.scope_type == "tenant"
                    and policy.permits("HRMS", "employee-master", "view")
                    and policy.permits("HRMS", "employee-master", "add")
                )
            if name == "EmployeeWorkspaceView":
                # HR section and workflow actions are checked inside the workspace service.
                if grant.scope_type == "tenant" and current_role(user) in ("hr", "admin"):
                    return policy.permits("HRMS", "employee-master", "view")
                return grant.scope_type == "self" and grant.role.is_system and grant.role.code == "EMPLOYEE"
            if name == "ProjectListCreateView":
                return (grant.scope_type != "project" or verb == "view") and policy.permits(
                    "PMG", "project-master", verb
                )
            if name == "DisciplineListView":
                return (
                    any(m["id"] == str(policy.modules["ENGINEERING"].pk) for m in policy.navigation()["modules"])
                    if "ENGINEERING" in policy.modules
                    else False
                )
            if name in ("RoleView", "DashboardView") or action in (
                "scopes",
                "revoke_scope",
                "reset_login",
                "access",
                "create_login",
                "set_role",
            ):
                key = "roles" if name == "RoleView" else "users"
                return administrator(user) and policy.permits("GLOBAL", key, verb)
            if (
                name in MASTER_RESOURCES
                and request.method == "PATCH"
                and isinstance(request.data, dict)
                and "is_active" in request.data
            ):
                if set(request.data) != {"is_active"}:
                    return False
                if request.data["is_active"] is False:
                    verb = "delete"
                elif request.data["is_active"] is not True:
                    return False
            key = RESOURCES.get(name)
            if not key:
                return False
            if name == "LeaveRequestViewSet" and action in ("approve", "reject"):
                key = "approvals"
            if name == "LeaveRequestViewSet" and verb == "view" and policy.permits("HRMS", "approvals", "view"):
                return True
            if name in ("LeaveTypeViewSet", "HolidayViewSet") and verb == "view":
                return policy.permits("HRMS", "applications", "view") or policy.permits(
                    "HRMS", "leave-management", "view"
                )
            if grant.scope_type != "tenant" and name not in {
                "EmployeeViewSet",
                "AttendanceViewSet",
                "WebPunchView",
                "RegularizationViewSet",
                "LeaveRequestViewSet",
                "LeaveBalanceViewSet",
                "PayslipViewSet",
                "EmployeeDocumentViewSet",
                "BankDetailViewSet",
            }:
                return False
            return policy.permits("HRMS", key, verb)
