import secrets

from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError

from kernel.accounts.models import AccessRole, UserRole
from kernel.common.exceptions import DomainError
from kernel.events.publisher import publish
from kernel.rbac.roles import Role
from modules.hrms.selectors.onboarding_review import latest_letter
from modules.hrms.services import (
    access_service,
    employee_service,
    onboarding,
    onboarding_invitation,
    pre_onboarding,
    recruitment_service,
)
from modules.hrms.services.onboarding_documents import persist


def activate(case, review, actor, username):
    app = case.application
    job = app.job
    employee = case.employee
    item = latest_letter(case)
    if (
        not item
        or item.status != "signed"
        or not item.signed
        or not review.joined_on
        or employee.profile_status != "approved"
    ):
        raise DomainError("Confirm joining and collect the signed appointment first.")
    if (
        not username
        or len(username) > 150
        or not AccessRole.objects.filter(is_system=True, code="EMPLOYEE", is_active=True).exists()
    ):
        raise DomainError("Check username and the active Employee role.")
    try:
        UnicodeUsernameValidator()(username)
    except ValidationError as exc:
        raise DomainError("Invalid username.") from exc
    if recruitment_service._filled(job) + recruitment_service._reserved(job) > job.openings:
        raise DomainError("Check reserved openings.")
    onboarding_invitation.revoke_current(actor=actor, case=case)
    employee.status = "active"
    persist(employee, actor)
    onboarding.transition(actor=actor, employee_id=employee.pk, command="activate")
    employee_service.create_login(
        actor=actor, employee=employee, username=username, password=secrets.token_urlsafe(36), role=Role.EMPLOYEE
    )
    grant = UserRole.objects.get(user=employee.user, role__code="EMPLOYEE", scope_type="self")
    grant.is_default = True
    persist(grant, actor)
    token = access_service.issue_reset(actor=actor, employee=employee)
    app.status = "hired"
    case.status = "activated"
    case.save(update_fields=["status", "updated_at"])
    pre_onboarding._record(actor, case, app)
    if recruitment_service._filled(job) == job.openings:
        job.status = "closed"
        persist(job, actor)
    review.stage = "activated"
    publish("hrms.employee.created.v1", {"employee_id": str(employee.pk), "employee_code": employee.employee_code})
    return {"username": username, "setup": token}
