from datetime import timedelta

from django.db import transaction

from modules.hrms import models as m
from modules.hrms.selectors.company_policy import audience, staff
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.compliance_master import audit, find, identifier, log, require


def distribute(*, actor, rule, day, employees):
    for employee in audience(employees, rule.scope, rule.value):
        assignment, created = m.PolicyAssignment.objects.get_or_create(
            company=rule.company,
            version=rule.version,
            employee=employee,
            defaults={"deadline": max(day, rule.version.effective) + timedelta(days=rule.days)},
        )
        if created:
            audit(actor, assignment, "assign")


@transaction.atomic
def enroll(*, actor, employee):
    company = employee.company
    day = today(company)
    employees = staff(company, day).filter(pk=employee.pk)
    for rule in m.PolicyAudience.objects.filter(company=company, version__status="published").select_related("version"):
        distribute(actor=actor, rule=rule, day=day, employees=employees)


def assign(*, ctx):
    data = ctx.data
    version = find(ctx.rows(m.PolicyVersion).filter(status="published"), data["version"])
    scope = data["scope"]
    value = data.get("value", "")
    if scope == "company":
        require(not value, "Leave the target empty for company-wide assignment.")
    elif scope == "employment_type":
        require(value in m.Employee.EmploymentType.values)
    else:
        value = str(identifier(value))
        require(audience(ctx.staff, scope, value).exists(), "Choose a matching employee or group.")
    rule, created = m.PolicyAudience.objects.get_or_create(
        company=ctx.company,
        version=version,
        scope=scope,
        value=value,
        defaults={"days": data["days"]},
    )
    require(created or rule.days == data["days"], "The audience already has a deadline.")
    if created:
        log(ctx, rule)
    distribute(actor=ctx.actor, rule=rule, day=ctx.day, employees=ctx.staff)


def reconcile(*, ctx):
    for rule in ctx.rows(m.PolicyAudience).filter(version__status="published").select_related("version"):
        distribute(actor=ctx.actor, rule=rule, day=ctx.day, employees=ctx.staff)
