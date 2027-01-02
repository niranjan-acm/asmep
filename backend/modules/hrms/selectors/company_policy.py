from django.db.models import Q

from modules.hrms.models import Employee


def staff(company, day):
    return Employee.objects.filter(
        company=company,
        is_deleted=False,
        profile_status="active",
        status__in=["active", "probation", "on_notice"],
        date_of_joining__lte=day,
    ).filter(Q(date_of_leaving=None) | Q(date_of_leaving__gte=day))


SCOPES = ("company", "branch", "department", "designation", "grade", "employment_type", "employee")


def audience(query, scope, value):
    if scope == "company":
        return query
    if scope == "employee":
        return query.filter(pk=value)
    field = scope if scope == "employment_type" else scope + "_id"
    return query.filter(**{field: value})
