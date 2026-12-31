"""Short-lived portal sessions with no workforce user or role assignment."""

import secrets
from datetime import timedelta
from uuid import UUID

from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed

from kernel.common.exceptions import DomainError
from kernel.tenancy.context import tenant_context
from kernel.tenancy.models import Tenant
from modules.hrms.models import OfferLetterDocument, OnboardingCredential, OnboardingInvitation, OnboardingSession
from modules.hrms.selectors.onboarding_invitation import eligible, preview_enabled
from modules.hrms.services.onboarding_invitation import audit, digest, event, expire_sessions

INVALID = "Invalid or expired onboarding access."


def _tenant(value):
    try:
        return UUID(value.partition(".")[0])
    except ValueError as error:
        raise AuthenticationFailed(INVALID) from error


def _password(value):
    try:
        validate_password(value)
    except ValidationError as error:
        raise DomainError(" ".join(error.messages)) from error
    return make_password(value)


def _available():
    invitations = OnboardingInvitation.objects.filter(
        revoked_at=None, case__in=eligible(), recipient=F("case__employee__personal_email")
    )
    # Preserve the delivery mode after acceptance so test credentials cannot go live.
    return invitations if preview_enabled() else invitations.exclude(status="preview")


def _new_session(credential):
    token = f"{credential.tenant_id}.{secrets.token_urlsafe(32)}"
    row = OnboardingSession.objects.create(
        credential=credential, digest=digest(token), expires_at=timezone.now() + timedelta(minutes=30)
    )
    audit(row, None, "portal_login")
    return {"session": token, "expires_at": row.expires_at}


@transaction.atomic
def accept(*, token, password):
    with tenant_context(_tenant(token)):
        item = (
            _available()
            .select_for_update()
            .filter(
                digest=digest(token), accepted_at=None, status__in=["sent", "preview"], expires_at__gt=timezone.now()
            )
            .first()
        )
        if not item:
            raise AuthenticationFailed(INVALID)
        password_hash = _password(password)
        now = timezone.now()
        if (
            not _available()
            .filter(pk=item.pk, accepted_at=None, expires_at__gt=now)
            .update(accepted_at=now, updated_at=now)
        ):
            raise AuthenticationFailed(INVALID)
        credential = OnboardingCredential.objects.create(invitation=item, password_hash=password_hash)
        audit(credential, None, "create")
        event(item, None, "invite_accepted")
        return _new_session(credential)


@transaction.atomic
def login(*, login, password):
    slug, _, code = login.partition(".")
    tenant = Tenant.objects.filter(slug=slug, is_active=True).first()
    with tenant_context(tenant.pk if tenant else None):
        invitation = (
            _available()
            .select_for_update()
            .filter(accepted_at__isnull=False, case__employee__employee_code=code)
            .first()
            if tenant
            else None
        )
        credential = OnboardingCredential.objects.filter(invitation=invitation).first() if invitation else None
        if not credential:
            make_password(password)
            raise AuthenticationFailed(INVALID)
        if not check_password(password, credential.password_hash):
            raise AuthenticationFailed(INVALID)
        return _new_session(credential)


def authenticate(token):
    with tenant_context(_tenant(token)):
        session = (
            OnboardingSession.objects.select_related(
                "credential__invitation__case__employee__company",
                "credential__invitation__case__tenant",
                "credential__invitation__case__application__job",
            )
            .filter(
                digest=digest(token),
                revoked_at=None,
                expires_at__gt=timezone.now(),
                credential__tenant_id=F("tenant_id"),
                credential__invitation__in=_available().filter(accepted_at__isnull=False),
            )
            .first()
        )
        if not session:
            raise AuthenticationFailed(INVALID)
        return session


def profile(session):
    case = session.credential.invitation.case
    return dict(
        name=case.employee.full_name,
        code=case.employee.employee_code,
        company=case.employee.company.name,
        position=case.application.job.title,
        joining=case.expected_joining,
        login=f"{case.tenant.slug}.{case.employee.employee_code}",
        expires_at=session.expires_at,
    )


@transaction.atomic
def change(*, session, current, password):
    item = _available().select_for_update().filter(pk=session.credential.invitation_id).first()
    if (
        not item
        or not OnboardingSession.objects.filter(pk=session.pk, revoked_at=None, expires_at__gt=timezone.now()).exists()
    ):
        raise AuthenticationFailed(INVALID)
    credential = OnboardingCredential.objects.select_for_update().get(pk=session.credential_id)
    if not check_password(current, credential.password_hash) or current == password:
        raise DomainError("Check your current password and choose a different new password.")
    credential.password_hash = _password(password)
    credential.save(update_fields=["password_hash", "updated_at"])
    expire_sessions(item, None)
    audit(credential, None, "portal_password")


@transaction.atomic
def logout(*, session):
    session.revoked_at = timezone.now()
    session.save(update_fields=["revoked_at", "updated_at"])
    audit(session, None, "portal_logout")


def offer_pdf(session):
    document = OfferLetterDocument.objects.filter(
        offer_id=session.credential.invitation.case.offer_id, kind="pdf", is_deleted=False
    ).first()
    if not document:
        raise DomainError("Offer PDF unavailable. Contact HR.")
    audit(document, None, "portal_offer")
    return bytes(document.content)
