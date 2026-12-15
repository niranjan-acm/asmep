from modules.hrms.access import RIGHTS
from modules.hrms.models import AccessRole, Employee, EmployeeAccess


def catalog() -> dict:
    return {"roles": AccessRole.objects.order_by("name"), "permissions": RIGHTS}


def assignment(employee: Employee) -> dict:
    grant = EmployeeAccess.objects.filter(employee=employee).first()
    if not grant:
        return {"permissions": [], "roles": [], "expires_at": None}
    return {
        "permissions": grant.permissions,
        "roles": list(grant.roles.values_list("id", flat=True)),
        "expires_at": grant.expires_at,
    }
