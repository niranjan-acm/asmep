import os

from django.conf import settings
from django.core.mail import EmailMessage
from django.db import transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import (
    Applicant,
    Company,
    JobPosting,
    OfferLetter,
    OfferLetterConfiguration,
    OfferLetterDocument,
    OfferLetterHistory,
    OfferLetterSequence,
    OfferVerification,
)
from modules.hrms.selectors import offer as selectors
from modules.hrms.services import ctc_service, offer_document, recruitment_service


def audit(actor, item, action):
    record_audit(actor=actor, entity_type=item._meta.label, entity_id=item.pk, action=action)


def create(model, actor, **values):
    item = model.objects.create(created_by=actor, updated_by=actor, **values)
    audit(actor, item, "create")
    return item


def event(actor, item, operation, reason=""):
    create(OfferLetterHistory, actor, offer=item, event=operation, reason=reason)
    recruitment_service.history(actor, item.application, "offer_" + operation)


def update(actor, item, operation):
    item.updated_by = actor
    item.save()
    audit(actor, item, operation)


def locked(actor, pk):
    job_id = Applicant.objects.filter(pk=pk).values_list("job_id", flat=True).first()
    job = JobPosting.objects.select_for_update().filter(pk=job_id).first()
    app = Applicant.objects.select_for_update().filter(pk=pk, job=job).first()
    if not job or not app or app.tenant_id != actor.tenant_id or app.employee_id:
        raise DomainError("Application unavailable.")
    app.job = job
    return app


def number(actor, company, day, prefix, old):
    if old:
        return old.reference.split("/R", 1)[0] + f"/R{old.revision:02d}"
    year = day.year - int(day.month < 4)
    sequence = OfferLetterSequence.objects.select_for_update().filter(company=company, year=year).first()
    if not sequence:
        sequence = create(OfferLetterSequence, actor, company=company, year=year)
    sequence.counter += 1
    update(actor, sequence, "increment")
    return f"{prefix}/HRD/Offer/{year}-{(year + 1) % 100:02d}/{sequence.counter:04d}"


def save_configuration(actor, company, fields, save):
    keys = ("prefix", "letterhead", "signatory", "validity", "bonus")
    config = OfferLetterConfiguration.objects.filter(company=company, is_deleted=False).first()
    if not save:
        if not config or any(getattr(config, k) != fields[k] for k in keys):
            raise DomainError("Save company settings with approval rights before using them.")
        return
    selectors.require(actor, "approve")
    if not config:
        create(OfferLetterConfiguration, actor, company=company, **{k: fields[k] for k in keys})
    else:
        for key in keys:
            setattr(config, key, fields[key])
        update(actor, config, "configure")


@transaction.atomic
def draft(*, actor, application, proposal, previous, offer_date, deadline, joining, configure=False, **fields):
    selectors.require(actor, "add")
    app = locked(actor, application)
    recruitment_service._require_opening(app.job)
    setup = selectors.setup(actor, app.pk)
    salary = selectors.proposal(app)
    old = selectors.latest(app)
    if (old.pk if old else None) != previous or salary.pk != proposal or (old and old.status != "superseded"):
        raise DomainError("Offer or CTC changed. Refresh first.")
    if not offer_date <= timezone.localdate() <= deadline <= joining or deadline <= offer_date:
        raise DomainError("Use an offer date through today and an acceptance deadline before or on joining.")
    company = Company.objects.select_for_update().get(pk=app.job.company_id)
    if old and old.company_id != company.pk:
        raise DomainError("Vacancy company changed.")
    save_configuration(actor, company, fields, configure)
    fields.update(
        candidate=app.full_name,
        email=app.email,
        company=setup["company"],
        annual=setup["annual"],
        bonus=str(fields["bonus"]),
        ctc_revision=salary.revision,
    )
    item = create(
        OfferLetter,
        actor,
        application=app,
        proposal=salary,
        company=company,
        reference=number(actor, company, offer_date, fields["prefix"], old),
        revision=old.revision + 1 if old else 1,
        offer_date=offer_date,
        deadline=deadline,
        joining=joining,
        snapshot=fields,
    )
    content = offer_document.word(item)
    create(OfferLetterDocument, actor, offer=item, kind="docx", content=content)
    create(OfferLetterDocument, actor, offer=item, kind="pdf", content=offer_document.pdf(content))
    event(actor, item, "draft")
    return item


def document(item, kind):
    row = OfferLetterDocument.objects.filter(offer=item, kind=kind, is_deleted=False).first()
    if not row:
        raise DomainError("Document unavailable.")
    return bytes(row.content)


def email_enabled():
    return getattr(settings, "HRMS_OFFER_EMAIL_ENABLED", os.getenv("HRMS_OFFER_EMAIL_ENABLED") == "1") is True


def send_copy(item):
    if not email_enabled():
        raise DomainError("Offer email is disabled. Download the PDF or contact your administrator.")
    mail = EmailMessage(
        "Letter of Offer " + item.reference, "Please review the attached offer letter.", to=[item.snapshot["email"]]
    )
    mail.attach("offer.pdf", document(item, "pdf"), "application/pdf")
    try:
        sent = mail.send()
    except OSError as exc:
        raise DomainError("Email delivery failed.") from exc
    if sent != 1:
        raise DomainError("Email delivery failed.")


TRANSITIONS = {
    "issue": ({"draft"}, "issued"),
    "accept": ({"issued"}, "accepted"),
    "email": ({"issued"}, "issued"),
    "decline": ({"issued"}, "declined"),
    "expire": ({"issued"}, "expired"),
    "withdraw": ({"draft", "issued", "accepted"}, "withdrawn"),
    "verify": ({"accepted"}, "accepted"),
    "revise": ({"draft", "issued", "accepted", "expired", "declined", "withdrawn"}, "superseded"),
    "salary": ({"draft", "issued", "accepted", "expired", "declined", "withdrawn"}, "superseded"),
}


@transaction.atomic
def decide(*, actor, pk, version, operation, reason="", signed=None, background=False, references=False):
    selectors.require(actor, "edit" if operation in ("accept", "decline", "email", "expire") else "approve")
    row = selectors.letters(actor).filter(pk=pk).first()
    if not row or operation not in TRANSITIONS:
        raise DomainError("Unknown offer or operation.")
    app = locked(actor, row.application_id)
    item = selectors.latest(app)
    allowed, status = TRANSITIONS[operation]
    if not item or item.pk != row.pk or item.version != version or item.status not in allowed:
        raise DomainError("Offer changed or action unavailable. Refresh first.")
    if app.job.company_id != item.company_id or app.status not in (
        {"selected", "offered"} if item.status == "withdrawn" else {"selected" if item.status == "draft" else "offered"}
    ):
        raise DomainError("Application or company changed.")
    if operation in ("withdraw", "decline", "revise", "salary") and not reason.strip():
        raise DomainError("A reason is required.")
    today = timezone.localdate()
    if operation in ("issue", "email", "accept", "decline") and today > item.deadline:
        raise DomainError("The acceptance deadline has passed.")
    if operation == "issue":
        recruitment_service._require_opening(app.job)
        if (
            selectors.proposal(app).pk != item.proposal_id
            or app.email != item.snapshot["email"]
            or app.full_name != item.snapshot["candidate"]
            or not app.job.company.is_active
            or app.job.company.name != item.snapshot["company"]
        ):
            raise DomainError("The proposal or email changed. Revise the offer.")
        document(item, "pdf")
        app.status = "offered"
    elif operation == "expire" and today <= item.deadline:
        raise DomainError("The deadline has not passed.")
    elif operation == "accept":
        if not signed or signed.size > 5 * 1024 * 1024 or not signed.name.lower().endswith(".pdf"):
            raise DomainError("Upload a signed PDF up to 5 MiB.")
        data = signed.read()
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
            raise DomainError("Invalid PDF.")
        create(OfferLetterDocument, actor, offer=item, kind="signed", content=data)
    elif operation == "verify":
        if not background or not references or OfferVerification.objects.filter(offer=item).exists():
            raise DomainError("Confirm both pending checks.")
        create(OfferVerification, actor, offer=item, background=True, references=True)
    elif operation in ("revise", "salary"):
        selectors.require(actor, "add")
        if operation == "salary":
            ctc_service.reopen_for_offer(actor=actor, app=app, proposal=item.proposal_id)
        app.status = "selected"
    elif operation == "email":
        if app.email != item.snapshot["email"]:
            raise DomainError("Recipient changed. Revise the offer.")
    if operation in ("issue", "revise", "salary", "withdraw"):
        app.save(update_fields=["status", "updated_at"])
        audit(actor, app, "move")
    item.status = status
    item.version += 1
    update(actor, item, operation)
    event(actor, item, operation, reason.strip())
    if operation == "email":
        send_copy(item)
    return item
