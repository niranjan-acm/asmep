from hashlib import sha256
from pathlib import Path

from cryptography.fernet import InvalidToken
from django.db import transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms import models as m
from modules.hrms.selectors.onboarding_documents import checklist, evidence
from modules.hrms.selectors.onboarding_review import editable
from modules.hrms.services import resume_parser
from modules.hrms.services.employee_records import cipher
from modules.hrms.services.onboarding_profile import seal


def audit(row, action, actor=None):
    record_audit(actor=actor, action=action, entity_type=row._meta.label, entity_id=row.pk)


def persist(row, actor=None):
    creating = row._state.adding
    row.save()
    audit(row, "create" if creating else "update", actor)
    return row


def resolve(case, key):
    for row in m.OnboardingCorrection.objects.filter(submission__case=case, section=key, resolved_at=None):
        row.resolved_at = timezone.now()
        persist(row)


def decrypt(value):
    try:
        return cipher().decrypt(bytes(value))
    except InvalidToken as exc:
        raise DomainError("Cannot read protected file.") from exc


def validate_file(code, ext, raw):
    allowed = {"pdf", "jpg", "jpeg", "png"}
    size = 5
    if code == "RESUME":
        allowed = {"pdf", "docx"}
    if code in ("PHOTO", "SIGNATURE"):
        allowed = {"jpg", "jpeg", "png"}
        size = 2
    if code == "SIGNED":
        allowed = {"pdf"}
    kind = m.DocumentType.objects.filter(document_code=code).first()
    if kind:
        if not kind.is_active:
            raise DomainError("This document type is inactive.")
        if kind.allowed_file_types:
            allowed &= {s.lower().lstrip(".") for s in kind.allowed_file_types}
        size = min(size, kind.max_file_size_mb)
    if ext not in allowed or not 0 < len(raw) <= size * 1024 * 1024:
        raise DomainError(f"Check file type or size (maximum {size} MiB).")
    try:
        if ext == "pdf":
            resume_parser._pdf(raw)
        elif ext == "docx":
            resume_parser._docx(raw)
        elif ext == "png":
            if not (
                raw.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
                and b"IDAT" in raw
                and raw.endswith(b"IEND\xaeB\x60\x82")
            ):
                raise ValueError
        elif not (raw.startswith(b"\xff\xd8\xff") and b"\xff\xda" in raw and raw.endswith(b"\xff\xd9")):
            raise ValueError
    except Exception as exc:
        raise DomainError("Invalid or unreadable document.") from exc


def uploaded(file):
    if not file or file.size > 5 * 1024 * 1024:
        raise DomainError("Choose a file up to 5 MiB.")
    return Path(file.name).suffix.lower().lstrip("."), file.read(5 * 1024 * 1024 + 1)


@transaction.atomic
def attach(*, case, slot, code, file, source):
    editable(case, "documents")
    item = next((r for r in checklist(case) if r["key"] == slot), None)
    if not item or code not in item["codes"]:
        raise DomainError("Choose an available checklist item.")
    rows = evidence(case)
    previous = rows.get(slot, [])
    if previous and previous[0].status == "verified":
        raise DomainError("Verified evidence is locked.")
    if source == "candidate" and slot == "resume":
        app = case.application
        row = m.CandidateResume.objects.filter(pk=app.resume_version_id, candidate_id=case.candidate_id).first()
        if not row or app.candidate_id != case.candidate_id:
            raise DomainError("Application resume unavailable. Upload an updated copy.")
        ext, raw = row.extension.lower().lstrip("."), bytes(row.content)
    elif source == "age" and slot == "address" and rows.get("age") and rows["age"][0].code == code:
        age = rows["age"][0]
        if age.status == "rejected":
            raise DomainError("Replace rejected age proof first.")
        ext, raw = age.extension, decrypt(age.content)
    elif not source:
        ext, raw = uploaded(file)
    else:
        raise DomainError("Unavailable source.")
    validate_file(code, ext, raw)
    digest = sha256(raw).hexdigest()
    if code == "SALARY_SLIP" and any(
        v[0].digest == digest for k, v in rows.items() if k.startswith("pay") and k != slot
    ):
        raise DomainError("Choose a different month's salary slip.")
    persist(
        m.JoiningEvidence(
            case=case,
            slot=slot,
            code=code,
            version=previous[0].version + 1 if previous else 1,
            extension=ext,
            content=cipher().encrypt(raw),
            digest=digest,
        )
    )
    if all(r["status"] in ("pending", "verified") for r in checklist(case)):
        resolve(case, "documents")


def review_file(*, actor, case, pk, approved, reason, original):
    item = next((r for r in checklist(case) if r["versions"] and str(r["versions"][0]["id"]) == str(pk)), None)
    if not item or item["status"] != "pending":
        raise DomainError("Review the current pending version.")
    if approved and item["original"] and not original:
        raise DomainError("Confirm the original document.")
    if not approved and not reason:
        raise DomainError("Provide a rejection reason.")
    row = m.JoiningEvidence.objects.get(case=case, pk=pk)
    row.status = "verified" if approved else "rejected"
    row.original_seen = original
    row.reviewer = actor.pk
    row.reason = seal(reason) if not approved else ""
    persist(row, actor)
