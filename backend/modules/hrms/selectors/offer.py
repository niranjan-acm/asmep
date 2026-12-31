from datetime import timedelta

from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.utils import timezone

from kernel.common.exceptions import DomainError
from modules.hrms.access import offer_rights
from modules.hrms.models import (
    Applicant,
    CTCProposal,
    OfferLetter,
    OfferLetterConfiguration,
    OfferLetterDocument,
    OfferLetterHistory,
    OfferVerification,
)


def require(actor, action="view"):
    if "offer." + action not in offer_rights(actor):
        raise PermissionDenied


def letters(actor):
    require(actor)
    return OfferLetter.objects.filter(
        is_deleted=False,
        company__tenant_id=actor.tenant_id,
        application__tenant_id=actor.tenant_id,
        proposal__tenant_id=actor.tenant_id,
    ).order_by("-created_at", "-pk")


def page(actor, *, page, application=None, status=None, search=None):
    rows = letters(actor)
    if application:
        rows = rows.filter(application_id=application)
    if status:
        rows = rows.filter(status=status)
    if search:
        rows = rows.filter(Q(reference__icontains=search) | Q(snapshot__candidate__icontains=search))
    return rows.count(), list(rows[(page - 1) * 15 : page * 15])


def details(items):
    events = {}
    for row in OfferLetterHistory.objects.filter(offer__in=items, is_deleted=False).order_by("created_at"):
        events.setdefault(row.offer_id, []).append(dict(event=row.event, at=row.created_at, reason=row.reason))
    verified = set(
        OfferVerification.objects.filter(
            offer__in=items, is_deleted=False, background=True, references=True
        ).values_list("offer_id", flat=True)
    )
    return {"events": events, "verified": verified}


def latest(app):
    return OfferLetter.objects.filter(application=app, is_deleted=False).order_by("-revision").first()


def signed_offer(app, offer_id=None):
    offer = latest(app)
    if (
        not offer
        or offer.status != "accepted"
        or (offer_id and offer.pk != offer_id)
        or app.status != "offered"
        or app.employee_id
        or offer.company_id != app.job.company_id
        or not OfferLetterDocument.objects.filter(offer=offer, kind="signed", is_deleted=False).exists()
    ):
        raise DomainError("Select the latest signed and accepted offer.")
    salary = proposal(app)
    if salary.pk != offer.proposal_id or salary.configuration.tenant_id != app.tenant_id:
        raise DomainError("The finalized salary changed. Review the offer.")
    for key, value in (("email", app.email), ("candidate", app.full_name), ("company", app.job.company.name)):
        if offer.snapshot.get(key, value) != value:
            raise DomainError("The accepted details changed. Review the offer.")
    return offer


def require_verified(app, joining):
    offer = latest(app)
    if (
        not offer
        or offer.status != "accepted"
        or offer.company_id != app.job.company_id
        or not (
            OfferLetterDocument.objects.filter(offer=offer, kind="signed", is_deleted=False).exists()
            and OfferVerification.objects.filter(
                offer=offer, background=True, references=True, is_deleted=False
            ).exists()
        )
    ):
        raise DomainError("A signed, accepted and verified offer is required.")
    if not joining or joining > offer.joining:
        raise DomainError("Joining exceeds the agreed date. Revise the offer first.")


def eligible(actor):
    require(actor, "add")
    return Applicant.objects.filter(
        status="selected",
        job__company__is_active=True,
        job__tenant_id=actor.tenant_id,
        job__company__tenant_id=actor.tenant_id,
    )


def proposal(app):
    row = (
        CTCProposal.objects.filter(application=app, is_deleted=False, configuration__company_id=app.job.company_id)
        .order_by("-revision")
        .first()
    )
    if not row or not row.finalized_at or row.superseded_at:
        raise DomainError("Finalize the latest CTC first.")
    return row


def setup(actor, application):
    app = eligible(actor).filter(pk=application).first()
    if not app or (app.candidate_id and app.candidate.tenant_id != actor.tenant_id):
        raise DomainError("Select an eligible candidate.")
    job = app.job
    salary = proposal(app)
    config = OfferLetterConfiguration.objects.filter(company=job.company, is_deleted=False).first()
    today = timezone.localdate()
    old = latest(app)

    def label(obj):
        return getattr(obj, "name", "") if obj and obj.tenant_id == actor.tenant_id else ""

    return dict(
        application=str(app.pk),
        proposal=str(salary.pk),
        company=job.company.name,
        candidate=app.full_name,
        annual=salary.snapshot["annual"]["total_ctc"],
        address=(", ".join(filter(None, [app.candidate.address, app.candidate.city])) if app.candidate_id else ""),
        designation=label(job.designation) or job.title,
        department=label(job.department),
        location=label(job.location),
        manager="",
        prefix=config.prefix if config else "",
        letterhead=config.letterhead if config else job.company.name,
        signatory=config.signatory if config else "",
        bonus=str(config.bonus) if config else "0",
        validity=config.validity if config else 7,
        offer_date=today,
        deadline=today + timedelta(days=config.validity if config else 7),
        joining="",
        previous=str(old.pk) if old else None,
    )
