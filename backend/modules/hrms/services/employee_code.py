"""Permanent tenant code claims, shared by onboarding and regular employee writes."""

import re

from django.db import IntegrityError, transaction

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import Employee, EmployeeCodeReservation, EmployeeCodeSequence


def _audit(actor, item, action):
    record_audit(actor=actor, entity_type=item._meta.label, entity_id=item.pk, action=action)


def _next(sequence):
    prefix = sequence.prefix if sequence else "AS"
    width = sequence.width if sequence else 4
    number = sequence.next_number if sequence else 1
    if not 1 <= width <= 18 or not re.fullmatch(r"[A-Z0-9-]{1,12}", prefix):
        raise DomainError("Review the employee code sequence.")
    # Accommodate existing codes and manual assignments above the counter.
    for model, field in ((Employee, "employee_code"), (EmployeeCodeReservation, "code")):
        rows = model.objects.filter(**{field + "__istartswith": prefix}).values_list(field, flat=True)
        for code in rows.iterator():
            suffix = code[len(prefix) :]
            if suffix.isascii() and suffix.isdigit() and len(suffix) <= 18:
                number = max(number, int(suffix) + 1)
    if number >= 10**18:
        raise DomainError("Employee code sequence exhausted.")
    return prefix + str(number).zfill(width), number


def preview():
    return _next(EmployeeCodeSequence.objects.first())[0]


@transaction.atomic
def reserve(*, actor, code):
    if code is None:
        sequence, created = EmployeeCodeSequence.objects.select_for_update().get_or_create(tenant_id=actor.tenant_id)
        code, number = _next(sequence)
        sequence.next_number = number + 1
        sequence.save(update_fields=["next_number", "updated_at"])
        _audit(actor, sequence, "create" if created else "update")
    code = code.strip().upper()
    if not code or len(code) > 32 or Employee.objects.filter(employee_code__iexact=code).exists():
        raise DomainError("Employee code is unavailable.")
    try:
        with transaction.atomic():
            claim = EmployeeCodeReservation.objects.create(code=code)
    except IntegrityError as error:
        raise DomainError("Employee code was already allocated.") from error
    _audit(actor, claim, "create")
    return claim
