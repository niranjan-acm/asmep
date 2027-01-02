from django.utils import timezone

from kernel.common.exceptions import DomainError
from modules.hrms import models as m
from modules.hrms.selectors.onboarding_review import latest_letter
from modules.hrms.services import appointment_document, offer_document
from modules.hrms.services.employee_records import cipher
from modules.hrms.services.onboarding_documents import persist, uploaded, validate_file


def change(case, review, actor, op, file):
    item = latest_letter(case)
    if op == "generate" and actor and review.stage in ("joined", "draft"):
        revision = item.revision + 1 if item else 1
        reference = f"APT/{case.employee.employee_code}/{case.pk.hex}/{revision}"
        word = appointment_document.word(case, review, reference)
        pdf = offer_document.pdf(word)
        if item:
            item.status = "superseded"
            persist(item, actor)
        item = m.AppointmentLetter(
            case=case, reference=reference, revision=revision, word=cipher().encrypt(word), pdf=cipher().encrypt(pdf)
        )
    elif item and actor and op == "issue" and item.status == "draft" and item.previewed_by == actor.pk:
        item.status = "issued"
        item.issued_at = timezone.now()
    elif item and op == "sign" and item.status == "issued":
        ext, raw = uploaded(file)
        validate_file("SIGNED", ext, raw)
        item.signed = cipher().encrypt(raw)
        item.status = "signed"
    else:
        raise DomainError("Check the current appointment and preview its PDF before issue.")
    review.stage = item.status
    persist(item, actor)
