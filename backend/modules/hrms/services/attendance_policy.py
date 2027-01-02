from datetime import date
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import AttendancePolicy, Company, Employee, Location


def today(company: Company) -> date:
    return timezone.localdate(timezone=ZoneInfo(company.timezone))


def policy_for(employee: Employee, day: date) -> AttendancePolicy | None:
    rows = AttendancePolicy.objects.filter(company=employee.company, effective__lte=day).order_by("-effective")
    return rows.filter(location_id=employee.location_id).first() or rows.filter(location=None).first()


@transaction.atomic
def activate(*, actor, company: Company, location: Location | None, **rules) -> AttendancePolicy:
    Company.objects.select_for_update().get(pk=company.pk)
    if location and location.company_id != company.pk:
        raise DomainError("Choose a location in this company.")
    if rules["effective"] <= today(company):
        raise DomainError("New policies start tomorrow or later to preserve prior calculations.")
    start, end = rules["start"], rules["end"]
    span = (end.hour - start.hour) * 60 + end.minute - start.minute
    if not 0 < rules["half"] < rules["full"] <= span or rules["grace"] >= span:
        raise DomainError("Check office hours, thresholds and grace.")
    if AttendancePolicy.objects.filter(company=company, location=location, effective=rules["effective"]).exists():
        raise DomainError("A policy already starts on this date.")
    policy = AttendancePolicy.objects.create(company=company, location=location, **rules)
    record_audit(actor=actor, action="activate", entity_type="hrms.AttendancePolicy", entity_id=policy.pk)
    return policy
