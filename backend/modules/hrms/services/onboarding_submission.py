import json

from django.utils import timezone

from kernel.common.exceptions import DomainError
from modules.hrms import models as m
from modules.hrms.selectors import onboarding_profile as profile
from modules.hrms.selectors.onboarding_documents import checklist, ready
from modules.hrms.selectors.onboarding_review import corrections, settings_for
from modules.hrms.services.onboarding_documents import persist
from modules.hrms.services.onboarding_profile import seal
from modules.hrms.services.onboarding_statutory import FIELDS, latest
from modules.hrms.services.onboarding_validation import MASTERS, SECRET, SECTIONS

DECLARATION = (
    "I declare that the information and documents submitted are true and complete. "
    "I authorize HR to verify them and confirm my applicable nominations."
)


def profile_data(case, private=False):
    result = {}
    for key in SECTIONS:
        for group, rows in profile.initial(case.employee, key, None).items():
            result[group] = [
                {k: v for k, v in row.items() if k != "id" and (private or k not in SECRET)} for row in rows
            ]
    return result


def reviewed_profile(case, review, *, private=False):
    if review.stage in ("editing", "returned"):
        data = profile_data(case, True)
    else:
        submission = m.OnboardingSubmission.objects.filter(case=case).latest("revision")
        data = json.loads(profile.open_value(submission.section_versions["profile"]))
    if private:
        return data
    for rows in data.values():
        for row in rows:
            for key in SECRET:
                value = row.pop(key, None)
                if value and key in ("account_number", "pan", "aadhaar"):
                    row[key] = "Ending in " + value[-4:]
            for key in MASTERS.keys() & row.keys():
                if row[key]:
                    model, field = MASTERS[key]
                    row[key] = model.objects.filter(pk=row[key]).values_list(field, flat=True).first() or "Unavailable"
    return data


def submit(case, review, place, confirmed):
    if review.stage not in ("editing", "returned") or not confirmed or not place:
        raise DomainError("Review your declaration and enter the place.")
    summary = profile.summary(case)
    if summary["completed"] != summary["total"] or corrections(case) or not ready(case):
        raise DomainError("Complete profile, corrections and required uploads.")
    config = settings_for(review)
    versions = {k: v["revision"] for k, v in summary["states"].items()}
    for key in FIELDS:
        if config.get(key) not in ("yes", "no"):
            raise DomainError("HR must confirm EPF and ESIC applicability.")
        if config[key] == "yes":
            item = latest(case, key)
            if not item or not item.completed:
                raise DomainError("Complete " + key.upper() + ".")
            versions[key] = str(item.pk)
    versions["files"] = {r["key"]: str(r["versions"][0]["id"]) for r in checklist(case)}
    proof = dict(
        place=place, date=timezone.now().isoformat(), signature=versions["files"]["signature"], text=DECLARATION
    )
    review.acceptance_ciphertext = seal(json.dumps(proof))
    versions["declaration"] = review.acceptance_ciphertext
    versions["profile"] = seal(json.dumps(profile_data(case, True)))
    persist(m.OnboardingSubmission(case=case, revision=review.revision + 1, section_versions=versions))
    review.stage = "submitted"
    case.employee.profile_status = "submitted"
    persist(case.employee)


def return_for_changes(case, review, actor, sections, reason):
    if not reason or not sections:
        raise DomainError("Choose sections and provide the correction reason.")
    keys = set(sections)
    if any(r["status"] == "rejected" for r in checklist(case)):
        keys.add("documents")
    if "personal" in keys:
        keys.add("family")
    available = set(SECTIONS) | {"documents"} | {k for k in FIELDS if settings_for(review).get(k) == "yes"}
    if keys - available:
        raise DomainError("Unknown correction section.")
    if "documents" in keys and all(r["status"] == "verified" for r in checklist(case)):
        raise DomainError("Reject the specific document before returning it.")
    submission = m.OnboardingSubmission.objects.filter(case=case).latest("revision")
    for key in keys:
        progress = m.OnboardingSectionProgress.objects.filter(case=case, section=key).first()
        if progress:
            progress.status = "correction_required"
            progress.revision += 1
            persist(progress, actor)
        persist(m.OnboardingCorrection(submission=submission, section=key, reason_ciphertext=seal(reason)), actor)
    review.stage = "returned"
    case.employee.profile_status = "returned"
    persist(case.employee, actor)


def verify(case, review, actor, checks):
    if (
        not ready(case, verified=True)
        or corrections(case)
        or not all(checks.get(k) is True for k in ("background", "references", "photos", "declaration"))
    ):
        raise DomainError("Verify all uploads, physical photos, declaration, background and references.")
    row = m.OfferVerification.objects.filter(offer=case.offer).first() or m.OfferVerification(
        offer=case.offer, created_by=actor
    )
    row.background = row.references = True
    row.updated_by = actor
    persist(row, actor)
    config = settings_for(review)
    statutory = m.EmployeeStatutoryDetails.objects.filter(employee=case.employee).first()
    if statutory:
        statutory.pf_applicable = config["epf"] == "yes"
        statutory.esi_applicable = config["esic"] == "yes"
        for kind, key, field in (
            ("epf", "uan", "uan_ciphertext"),
            ("esic", "insurance_number", "esi_insurance_no_ciphertext"),
        ):
            if config[kind] == "yes":
                number = json.loads(profile.open_value(latest(case, kind).payload)).get(key)
                if number:
                    setattr(statutory, field, seal(number))
        statutory.updated_by = actor
        statutory.verified_by = actor
        statutory.verified_at = timezone.now()
        statutory.verification_status = "verified"
        persist(statutory, actor)
    bank = m.BankDetail.objects.filter(employee=case.employee, is_active=True, is_primary=True).first()
    if bank:
        bank.verification_status = "verified"
        bank.verified_by = actor
        bank.verified_at = timezone.now()
        persist(bank, actor)
    review.stage = "approved"
    review.reviewer = actor.pk
    case.employee.profile_status = "approved"
    case.employee.profile_verified_at = timezone.now()
    case.employee.profile_verified_by = actor
    persist(case.employee, actor)
