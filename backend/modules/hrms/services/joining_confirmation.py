import json
from datetime import date

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Q
from django.utils import timezone

from kernel.common.exceptions import DomainError
from modules.hrms import models as m
from modules.hrms.services.onboarding_documents import persist
from modules.hrms.services.onboarding_profile import seal

LINKS = {
    "branch": (m.Branch, "branch_name"),
    "grade": (m.Grade, "grade_name"),
    "department": (m.Department, "name"),
    "designation": (m.Designation, "name"),
}


def choices(employee):
    result = {}
    for key, (model, label) in LINKS.items():
        scope = Q(company=employee.company)
        if key == "designation":
            scope |= Q(company=None)
        result[key] = [
            {"id": str(pk), "name": name}
            for pk, name in model.objects.filter(scope, is_active=True).values_list("pk", label)
        ]
    return result


def configure(review, data):
    result = {}
    for key in ("epf", "esic"):
        value = data.get(key)
        code = data.get(key + "_code", "")
        if (
            value not in ("yes", "no")
            or not isinstance(code, str)
            or len(code) > 60
            or (value == "yes" and not code.strip())
        ):
            raise DomainError("Confirm applicability and employer codes.")
        result[key] = value
        result[key + "_code"] = code.strip() if value == "yes" else ""
    review.settings_ciphertext = seal(json.dumps(result))


def confirm(case, review, actor, data):
    employee = case.employee
    try:
        when = date.fromisoformat(str(data.get("date", "")))
        email = str(data.get("work_email", "")).strip()
        validate_email(email)
    except (ValidationError, ValueError) as exc:
        raise DomainError("Check joining date and work email.") from exc
    if when > timezone.localdate() or when < case.offer.offer_date or len(email) > 254:
        raise DomainError("Check joining date and work email.")
    if m.Employee.objects.filter(work_email__iexact=email).exclude(pk=employee.pk).exists():
        raise DomainError("Work email already assigned.")
    for key, options in choices(employee).items():
        if data.get(key) not in [r["id"] for r in options]:
            raise DomainError("Select an active " + key + ".")
        setattr(employee, key + "_id", data[key])
    employee.work_email = email
    employee.date_of_joining = when
    persist(employee, actor)
    review.joined_on = when
    review.stage = "joined"
