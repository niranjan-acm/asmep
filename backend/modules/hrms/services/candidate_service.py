import re

from django.db import transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import (
    Candidate,
    CandidateExperience,
    CandidateLanguage,
    CandidateQualification,
    CandidateResume,
    CandidateSkill,
    JobPosting,
)
from modules.hrms.selectors import candidate_selectors as selectors
from modules.hrms.services import recruitment_service, resume_parser


def normalize_phone(value):
    if not value:
        return ""
    digits = re.sub(r"[\s()+-]", "", value)
    if not re.fullmatch(r"[0-9]{7,15}", digits):
        raise DomainError("Enter a valid phone number.")
    return digits


def _check_master(actor, row):
    if row.tenant_id != actor.tenant_id or not row.is_active:
        raise DomainError("Select an active master in this tenant.")


def _audit(actor, obj, action):
    record_audit(actor=actor, action=action, entity_type=obj._meta.label, entity_id=obj.pk)


def save(*, actor, data, candidate=None, upload=None):
    recruitment_service._authorize(actor)
    document = resume_parser.extract(upload) if upload is not None else None
    return _store(actor=actor, data=dict(data), candidate=candidate, document=document)


@transaction.atomic
def _store(*, actor, data, candidate, document):
    if {"id", "pk", "tenant_id", "tenant", "submitted", "created_at", "updated_at"}.intersection(data):
        raise DomainError("Candidate identity and submission state are managed by the system.")
    if candidate and candidate.tenant_id != actor.tenant_id:
        raise DomainError("Candidate unavailable.")
    submit = data.pop("submit", False)
    if not data.pop("reviewed", False):
        raise DomainError("Review the candidate details before saving.")
    reviewed_duplicates = data.pop("duplicates_reviewed", False)
    revision = data.pop("revision", None)
    job = data.pop("draft_job", None)
    if job and (job.tenant_id != actor.tenant_id or job.status != JobPosting.Status.OPEN):
        raise DomainError("Select an open vacancy.")
    if submit and (not job or not data.get("email")):
        raise DomainError("Select a vacancy and enter an email to submit.")
    if data.get("source"):
        _check_master(actor, data["source"])
    for key in ("phone", "alternate_phone"):
        data[key] = normalize_phone(data.get(key, ""))
    data["email"] = data.get("email", "").strip().lower()
    if data.get("birth_date") and data["birth_date"] >= timezone.localdate():
        raise DomainError("Birth date must be in the past.")
    for key in ("current_ctc", "expected_ctc", "experience_years", "notice_days"):
        if (data.get(key) or 0) < 0:
            raise DomainError("Experience, compensation and notice period cannot be negative.")
    education = data.pop("education")
    experience = data.pop("experience")
    skills = data.pop("skills")
    languages = data.pop("languages")
    for master in skills + languages + [e["qualification"] for e in education]:
        _check_master(actor, master)
    for values in (skills, languages):
        if len(set(values)) != len(values):
            raise DomainError("Remove repeated skills or languages.")
    today = timezone.localdate()
    for row in experience:
        if any(row.get(key) and row[key] > today for key in ("started_on", "ended_on")):
            raise DomainError("Previous employment dates cannot be in the future.")
        if row.get("started_on") and row.get("ended_on") and row["started_on"] > row["ended_on"]:
            raise DomainError("Check employment dates.")
    for row in education:
        if row.get("passing_year") is not None and not 1900 <= row["passing_year"] <= today.year:
            raise DomainError("Check passing year.")
    if candidate:
        candidate = Candidate.objects.select_for_update().get(pk=candidate.pk)
        if candidate.revision != revision:
            raise DomainError("This candidate changed. Reload before editing.")
        candidate.revision += 1
    else:
        candidate = Candidate(tenant_id=actor.tenant_id)
    if not reviewed_duplicates and selectors.duplicates(data["email"], data["phone"], candidate.pk).exists():
        raise DomainError("Review potential duplicate candidates before saving.")
    for key, value in data.items():
        setattr(candidate, key, value)
    candidate.draft_job = None if submit else job
    candidate.submitted = candidate.submitted or submit
    candidate.save()
    for model, entries in (
        (CandidateQualification, education),
        (CandidateExperience, experience),
        (CandidateSkill, [{"skill": skill} for skill in skills]),
        (CandidateLanguage, [{"language": language} for language in languages]),
    ):
        for entry in entries:
            model.objects.create(candidate=candidate, revision=candidate.revision, **entry)
    resume = candidate.resumes.defer("content").order_by("-version").first()
    if document:
        extension, raw, _ = document
        resume = CandidateResume.objects.create(
            candidate=candidate, version=resume.version + 1 if resume else 1, extension=extension, content=raw
        )
        _audit(actor, resume, "upload_resume")
    if submit:
        name = " ".join(filter(None, [candidate.first_name, candidate.middle_name, candidate.last_name]))
        if len(name) > 160:
            raise DomainError("Application name exceeds 160 characters.")
        recruitment_service.add_applicant(
            actor=actor,
            job=job,
            candidate=candidate,
            resume_version=resume,
            full_name=name,
            email=candidate.email,
            phone=candidate.phone,
            source=candidate.source.source_code if candidate.source else "",
            expected_salary=candidate.expected_ctc,
            notes=candidate.remarks,
        )
    _audit(actor, candidate, "submit_candidate" if submit else "save_candidate")
    return candidate
