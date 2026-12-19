"""Swagger descriptions and examples for HRMS account administration."""

from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema

from kernel.rbac.roles import Role
from modules.hrms.access import RIGHTS

from .serializers.access import CatalogSerializer, GrantSerializer, RoleSerializer
from .serializers.employee import EmployeeSerializer, ProfileSerializer

TAG = ["HRMS access"]
ROLE_ID = "cebe9c79-d1e6-4071-b60f-fc931cff428c"
ROLE = {"name": "Recruitment coordinator", "permissions": ["recruitment.manage"]}
BASE_ROLES = ", ".join(f"`{value}`" for value in Role.values)
PERMISSIONS = "\n".join(f"- `{code}` {label}" for code, label in RIGHTS.items())
AUTH_ERRORS = {
    401: OpenApiResponse(description="Sign in again or provide a valid access token."),
    403: OpenApiResponse(description="Tenant membership or the required permission is missing."),
}
ADMIN_ERRORS = {
    **AUTH_ERRORS,
    400: OpenApiResponse(description="Invalid fields or a business rule failed. Check the field errors or detail."),
}
EMPLOYEE_ERRORS = {
    **ADMIN_ERRORS,
    404: OpenApiResponse(description="Employee not found in this tenant."),
}


def example(name: str, /, **fields) -> OpenApiExample:
    return OpenApiExample(name, value=fields, request_only=True)


profile = extend_schema(
    tags=TAG,
    summary="Check my login and effective HRMS permissions",
    description=(
        "Any tenant member. Check user.role for the base role, permissions.rights for effective rights "
        "and manage_access for login administration. Manager and department approvals also depend on "
        "the employee relationship. Refresh this request after access changes."
    ),
    responses={200: ProfileSerializer, **AUTH_ERRORS},
)

create_login = extend_schema(
    tags=TAG,
    summary="Create an employee login",
    description=(
        "Admin only. Use the employee UUID from GET /api/v1/hrms/employees/. "
        "Choose a unique username and replace the password placeholder with a new password. "
        "The employee must still be employed and have no existing login. The default role is employee. "
        "The response excludes the password.\n\nBase roles include " + BASE_ROLES
    ),
    examples=[example("Junior HR login", username="junior01", password="<enter a unique password>", role="junior_hr")],
    responses={201: EmployeeSerializer, **EMPLOYEE_ERRORS},
)

set_role = extend_schema(
    tags=TAG,
    summary="Change an employee's base role",
    description=(
        "Admin only. Choose another employee with an existing login. Extra roles and direct grants "
        "remain assigned. Use the access endpoint to revoke them separately. "
        "Super Admin uses `admin` and Head HR uses `hr`.\n\nSupported values include " + BASE_ROLES
    ),
    examples=[example("Assign Junior HR", role="junior_hr"), example("Assign Manager", role="manager")],
    responses={200: EmployeeSerializer, **EMPLOYEE_ERRORS},
)

catalog = extend_schema(
    tags=TAG,
    summary="List custom roles and available permissions",
    description=(
        "Admin only. Copy custom role UUIDs from roles and permission codes from permissions. "
        "Custom roles belong to this tenant.\n\n" + PERMISSIONS
    ),
    responses={200: CatalogSerializer, **AUTH_ERRORS},
)

save_role = extend_schema(
    tags=TAG,
    summary="Create or update a custom role",
    description=(
        "Admin only. Omit id to create a role. Include its UUID to replace the name and complete "
        "permission list for every assignee. Role names must be unique within the tenant. "
        "Use GET /api/v1/hrms/roles/ to find valid permission codes."
    ),
    examples=[
        example("Create role", **ROLE),
        example(
            "Update existing role", id=ROLE_ID, name=ROLE["name"], permissions=["recruitment.manage", "employee.view"]
        ),
    ],
    responses={200: RoleSerializer, **ADMIN_ERRORS},
)

read_access = extend_schema(
    methods=["GET"],
    tags=TAG,
    summary="Read an employee's additional roles and direct permissions",
    description=(
        "Admin only. Use the employee UUID. Returns the saved assignment, including its expiry. "
        "Expired assignments remain visible here. Base role privileges are separate."
    ),
    responses={200: GrantSerializer, **AUTH_ERRORS, 404: EMPLOYEE_ERRORS[404]},
)

write_access = extend_schema(
    methods=["POST"],
    tags=TAG,
    summary="Grant, replace or revoke additional HRMS access",
    description=(
        "Admin only. Choose another employee with an active login. This replaces the entire assignment. "
        "Read the current assignment first to keep existing rights. Replace example role IDs with UUIDs "
        "from GET /api/v1/hrms/roles/. All additional rights apply across the tenant. "
        "One future timestamp covers both lists. Omitting expires_at or sending null removes expiry. "
        "Empty lists revoke tenant-wide extras only. Scoped roles and base access are separate. "
        "Payroll rights include access to all payslips. Self-approval remains blocked."
    ),
    examples=[
        example("Assign role and direct permission", roles=[ROLE_ID], permissions=["employee.view"], expires_at=None),
        example("Temporary leave approval", roles=[], permissions=["leave.approve"], expires_at="2030-01-01T00:00:00Z"),
        example("Revoke additional access", roles=[], permissions=[], expires_at=None),
    ],
    responses={200: GrantSerializer, **EMPLOYEE_ERRORS},
)

password = extend_schema(
    tags=TAG,
    summary="Change my password",
    description=(
        "Any tenant member. Enter your current password and a different new password of at least eight "
        "characters. Common and entirely numeric passwords are rejected. After success, sign in again "
        "and replace the access token in Authorize."
    ),
    examples=[example("Change password", current_password="<current password>", new_password="<new password>")],
    responses={204: OpenApiResponse(description="Password changed. No response body."), **ADMIN_ERRORS},
)
