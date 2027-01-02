import json

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms import models as m
from modules.hrms.selectors import onboarding_profile as queries
from modules.hrms.services import onboarding_validation as rules
from modules.hrms.services.employee_records import cipher
from modules.hrms.services.profile_service import _validate_periods


def seal(value):
    return cipher().encrypt(value.encode()).decode("ascii") if value else ""


def persist(obj, case):
    creating = obj._state.adding
    obj.full_clean()
    if getattr(obj, "is_active", True):
        _validate_periods(obj)
    obj.save()
    record_audit(
        action="create" if creating else "update",
        entity_type=obj._meta.label,
        entity_id=obj.pk,
        changes={"case": str(case.pk), "source": "onboarding"},
    )


def assign(obj, group, row):
    for key in rules.GROUPS[group][1].split():
        value = row.get(key, "")
        if key.startswith(("passport_", "licence_")):
            continue
        if key in rules.SECRET:
            setattr(obj, key + "_ciphertext", seal(value))
            continue
        field = obj._meta.get_field(key)
        if key in rules.MASTERS:
            if value:
                value = rules.MASTERS[key][0].objects.filter(pk=value, is_active=True).first()
                if not value:
                    raise DomainError("Choose an active option.")
            else:
                value = None
        elif key in rules.FLAGS:
            value = value == "yes"
        elif not value and field.null:
            value = None
        setattr(obj, key, value)
    if group in ("bank", "kyc"):
        obj.verification_status = "pending"
        obj.verified_by = None
        obj.verified_at = None
    if group == "bank":
        obj.account_number_last4 = row["account_number"][-4:]
        obj.is_primary = True
        obj.effective_from = obj.effective_from or timezone.localdate()
    if group == "kyc":
        docs = {k: v for k, v in row.items() if k.startswith(("passport_", "licence_")) and v}
        obj.identity_documents_ciphertext = seal(json.dumps(docs)) if docs else ""


def apply_group(case, employee, group, rows):
    existing = {str(o.pk): o for o in queries.records(employee, group)}
    incoming = {r.get("id") for r in rows if r.get("id")}
    if incoming - set(existing) or (group in rules.SINGLE and existing and incoming != set(existing)):
        raise DomainError("Record changed. Reload the section.")
    for key in set(existing) - incoming:
        obj = existing[key]
        obj.is_active = False
        persist(obj, case)
    for i, row in enumerate(rows):
        obj = existing.get(row.get("id"))
        if obj is None:
            if group == "personal":
                raise DomainError("Invalid profile.")
            model = rules.GROUPS[group][0]
            if group in ("skills", "languages"):
                key = "skill" if group == "skills" else "language"
                obj = model.objects.filter(employee=employee, is_active=False, **{key + "_id": row[key]}).first()
            if obj is None:
                obj = model(employee=employee, tenant_id=case.tenant_id)
            obj.is_active = True
        assign(obj, group, row)
        if group == "emergency":
            obj.is_primary = i == 0
        persist(obj, case)


def check_family(employee, data, section, case):
    if section == "personal":
        previous = m.EmployeePersonalDetails.objects.filter(employee=employee).first()
        if (previous.marital_status if previous else "") != data["details"][0]["marital_status"]:
            family = m.OnboardingSectionProgress.objects.filter(
                case=case, section="family", status__in=["completed", "not_applicable"]
            ).first()
            if family:
                family.status = "in_progress"
                family.revision += 1
                persist(family, case)
    if (
        section == "family"
        and m.EmployeePersonalDetails.objects.filter(employee=employee, marital_status__iexact="married").exists()
    ):
        ids = [row["relationship"] for row in data["family"]]
        names = m.Relationship.objects.filter(pk__in=ids, is_active=True).values_list("relationship_name", flat=True)
        if not any(name.strip().lower() in ("spouse", "husband", "wife") for name in names):
            raise DomainError("Include your spouse in Family Details.")


@transaction.atomic
def save(*, session, section, revision, operation, data):
    rules.check_shape(section, data)
    from modules.hrms.selectors.onboarding_review import editable
    from modules.hrms.services.onboarding_documents import resolve

    case = queries.current_case(session, lock=True)
    editable(case, section)
    employee = m.Employee.objects.select_for_update().get(pk=case.employee_id)
    progress = m.OnboardingSectionProgress.objects.select_for_update().filter(case=case, section=section).first()
    if revision != (progress.revision if progress else 0):
        raise DomainError("This section changed. Reload before saving.")
    if progress and progress.status in ("submitted", "verified"):
        raise DomainError("This section is locked.")
    if m.OnboardingSubmission.objects.filter(case=case).exists() and not (
        progress and progress.status == "correction_required"
    ):
        raise DomainError("This profile is locked.")
    if operation not in ("draft", "complete", "skip"):
        raise DomainError("Unknown action.")
    prior = queries.initial(employee, section, progress)
    for group, rows in data.items():
        valid_ids = {str(o.pk) for o in queries.records(employee, group)}
        for row in rows:
            if row.get("id") and row["id"] not in valid_ids:
                raise DomainError("Invalid profile row.")
            if group in rules.SINGLE and prior[group]:
                for key in rules.SECRET.intersection(prior[group][0]):
                    if not row.get(key):
                        row[key] = prior[group][0][key]
    progress = progress or m.OnboardingSectionProgress(tenant_id=case.tenant_id, case=case, section=section)
    progress.revision = revision + 1
    try:
        if operation == "draft":
            if progress.status != "correction_required":
                progress.status = "in_progress"
            progress.draft_ciphertext = seal(json.dumps(data))
        else:
            skip = operation == "skip"
            rules.validate(section, data, skip)
            if section == "kyc":
                for key in queries.required_identity():
                    if not data["kyc"][0].get(key):
                        raise DomainError(f"Provide {key.replace('_', ' ')} as required by HR.")
            check_family(employee, data, section, case)
            for group, rows in data.items():
                apply_group(case, employee, group, rows)
            progress.status = "not_applicable" if skip else "completed"
            progress.draft_ciphertext = ""
        persist(progress, case)
        from modules.hrms.selectors.onboarding_review import state
        from modules.hrms.services.onboarding_documents import persist as save_review

        review = state(case)
        review.revision += 1
        save_review(review)
        if operation != "draft":
            resolve(case, section)
    except (ValidationError, IntegrityError, ValueError, OverflowError) as exc:
        raise DomainError("Check field formats, dates and duplicate entries. Reload if the section changed.") from exc
    return queries.summary(case)
