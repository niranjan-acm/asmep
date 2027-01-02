import json

from cryptography.fernet import InvalidToken
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import get_current_tenant_id
from modules.hrms import models as m
from modules.hrms.services.employee_records import cipher
from modules.hrms.services.onboarding_auth import _available
from modules.hrms.services.onboarding_validation import FLAGS, GROUPS, MASTERS, SECRET, SECTIONS


def current_case(session, *, lock=False):
    if not session or session.tenant_id != get_current_tenant_id():
        raise AuthenticationFailed("Onboarding session unavailable.")
    cases = m.OnboardingCase.objects
    if lock:
        cases = cases.select_for_update()
    case = cases.filter(pk=session.credential.invitation.case_id).first()
    if (
        not case
        or not m.OnboardingSession.objects.filter(
            pk=session.pk,
            revoked_at=None,
            expires_at__gt=timezone.now(),
            credential__tenant_id=session.tenant_id,
            credential__invitation__in=_available().filter(case=case, accepted_at__isnull=False),
        ).exists()
    ):
        raise AuthenticationFailed("Onboarding session unavailable.")
    return case


def open_value(value):
    if not value:
        return ""
    try:
        return cipher().decrypt(value.encode()).decode()
    except InvalidToken as exc:
        raise DomainError("Protected information unavailable. Contact HR.") from exc


def records(employee, group):
    model = GROUPS[group][0]
    if group == "personal":
        return [employee]
    qs = model.objects.filter(employee=employee, is_active=True)
    if group == "bank":
        qs = qs.filter(is_primary=True)
    if group == "emergency":
        return list(qs.order_by("-is_primary", "created_at", "pk"))
    return list(qs.order_by("created_at", "pk"))


def values(group, obj):
    row = {"id": str(obj.pk)}
    docs = json.loads(open_value(obj.identity_documents_ciphertext) or "{}") if group == "kyc" else {}
    for key in GROUPS[group][1].split():
        if key.startswith(("passport_", "licence_")):
            value = docs.get(key, "")
        elif key in SECRET:
            value = open_value(getattr(obj, key + "_ciphertext"))
        else:
            value = getattr(obj, key + "_id" if key in MASTERS else key)
        if key in FLAGS and value is not None:
            value = "yes" if value else "no"
        row[key] = "" if value is None else str(value)
    return row


def initial(employee, section, progress):
    if progress and progress.draft_ciphertext:
        return json.loads(open_value(progress.draft_ciphertext))
    data = {group: [values(group, obj) for obj in records(employee, group)] for group in SECTIONS[section]}
    for key in ("details", "bank", "kyc", "other"):
        if key in data and not data[key]:
            data[key] = [{}]
    if section == "addresses":
        by_type = {row["address_type"]: row for row in data[section]}
        data[section] = [
            by_type.get(
                kind, {"address_type": kind, "mobile": employee.phone, "personal_email": employee.personal_email}
            )
            for kind in ("present", "permanent")
        ]
    return data


def required_identity():
    codes = m.DocumentType.objects.filter(is_active=True, is_mandatory=True).values_list("document_code", flat=True)
    mapping = {
        "PAN": "pan",
        "PANCARD": "pan",
        "AADHAAR": "aadhaar",
        "AADHAR": "aadhaar",
        "AADHAARCARD": "aadhaar",
        "AADHARCARD": "aadhaar",
        "PASSPORT": "passport_number",
        "DRIVINGLICENCE": "licence_number",
        "DRIVINGLICENSE": "licence_number",
        "DL": "licence_number",
    }
    keys = {code.upper().replace("_", "").replace("-", "").replace(" ", "") for code in codes}
    return sorted({mapping[code] for code in keys if code in mapping})


def summary(case):
    states = {
        p.section: {"status": p.status, "revision": p.revision, "saved": p.updated_at}
        for p in m.OnboardingSectionProgress.objects.filter(case=case, section__in=SECTIONS)
    }
    total = len(SECTIONS) - sum(s["status"] == "not_applicable" for s in states.values())
    done = sum(s["status"] in ("completed", "verified", "submitted") for s in states.values())
    employee = case.employee
    return {
        "states": states,
        "completed": done,
        "total": total,
        "percent": done * 100 // max(1, total),
        "email": employee.personal_email,
        "code": employee.employee_code,
        "company": employee.company.name,
        "joining": case.expected_joining,
        "position": case.application.job.title,
    }


def read(*, session, section=None):
    case = current_case(session)
    if not section:
        from modules.hrms.selectors.onboarding_documents import checklist
        from modules.hrms.selectors.onboarding_review import corrections, state

        review = state(case)
        return dict(
            summary(case),
            stage=review.stage,
            outstanding=sum(r["status"] in ("missing", "rejected") for r in checklist(case)),
            corrections=corrections(case),
        )
    if section not in SECTIONS:
        raise DomainError("Unknown section.")
    progress = m.OnboardingSectionProgress.objects.filter(case=case, section=section).first()
    from modules.hrms.selectors.onboarding_review import corrections, state

    review = state(case)
    notes = corrections(case)
    data = initial(case.employee, section, progress)
    masked = []
    for rows in data.values():
        for row in rows:
            for key in SECRET.intersection(row):
                if row.pop(key):
                    masked.append(key)
    choices = {}
    for key, (model, label) in MASTERS.items():
        if any(key in GROUPS[g][1].split() for g in data):
            choices[key] = list(model.objects.filter(is_active=True).order_by(label).values_list("pk", label))
    return {
        "data": data,
        "masked": masked,
        "required_identity": required_identity() if section == "kyc" else [],
        "choices": choices,
        "revision": progress.revision if progress else 0,
        "previous_address": case.employee.address if section == "addresses" else "",
        "locked": review.stage != "editing" and section not in notes,
        "correction": notes.get(section, ""),
    }
