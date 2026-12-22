"""Application wiring for business scopes outside the shared kernel."""

from modules.hrms.models import Branch, Company, Department, Employee
from modules.pmg.interfaces import project_exists


def valid_scope(grant) -> bool:
    match grant.scope_type:
        case "self" | "team":
            return (
                grant.scope_id is None
                and Employee.objects.filter(user_id=grant.user_id, is_deleted=False)
                .exclude(status__in=["resigned", "terminated"])
                .exists()
            )
        case "project":
            return bool(grant.scope_id and project_exists(grant.scope_id))
        case "department":
            return Department.objects.filter(pk=grant.scope_id, is_active=True, company__is_active=True).exists()
        case "branch":
            return Branch.objects.filter(pk=grant.scope_id, is_active=True, company__is_active=True).exists()
        case "company":
            return Company.objects.filter(pk=grant.scope_id, is_active=True).exists()
        case _:
            return False


def scope_labels(grants):
    """Resolve display data in batches after validating the user's assignments."""
    from modules.pmg.interfaces import project_labels

    def ids(scope):
        return [grant.scope_id for grant in grants if grant.scope_type == scope]

    branches = {row.pk: (row.branch_code, row.branch_name) for row in Branch.objects.filter(pk__in=ids("branch"))}
    projects = project_labels(ids("project"))
    companies = dict(Company.objects.filter(pk__in=ids("company"), is_active=True).values_list("pk", "name"))
    departments = dict(Department.objects.filter(pk__in=ids("department"), is_active=True).values_list("pk", "name"))
    labels = {"self": "Self Service", "team": "My Team", "tenant": "Entire Organization"}
    result = {}
    for grant in grants:
        scope, key = grant.scope_type, grant.scope_id
        code, label = None, labels.get(scope, scope.title())
        if scope == "project":
            code, label = projects.get(key, (None, "Project"))
        elif scope == "branch":
            code, label = branches.get(key, (None, "Branch"))
        elif scope == "company":
            label = companies.get(key, "Company")
        elif scope == "department":
            label = departments.get(key, "Department")
        result[grant.pk] = {"scope_code": code, "scope_label": label}
    return result


def account_employees(tenant_id):
    return (
        Employee.objects.filter(tenant_id=tenant_id, user_id=None, is_deleted=False, profile_status="active")
        .exclude(status__in=["resigned", "terminated"])
        .order_by("employee_code")
    )


def link_account(actor, user, employee_id):
    from rest_framework.exceptions import ValidationError

    from kernel.audit.services import record_audit

    existing = Employee.objects.select_for_update().filter(tenant_id=actor.tenant_id, user_id=user.pk).first()
    if existing and user.is_active and (existing.is_deleted or existing.status in ("resigned", "terminated")):
        raise ValidationError("This employee has left the company.")
    if not employee_id:
        return
    employee = account_employees(actor.tenant_id).select_for_update().filter(pk=employee_id).first()
    if existing or not employee:
        raise ValidationError("Employee link unavailable.")
    employee.user = user
    employee.save(update_fields=["user", "updated_at"])
    record_audit(
        actor=actor, action="link_user", entity_type="hrms.Employee", entity_id=employee.pk, target_user_id=user.pk
    )


def employee_code(tenant_id):
    from django.db.models import OuterRef, Subquery

    return Subquery(
        Employee.objects.filter(tenant_id=tenant_id, user_id=OuterRef("pk"), is_deleted=False).values("employee_code")[
            :1
        ]
    )
