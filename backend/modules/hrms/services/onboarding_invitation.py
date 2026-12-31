"""Issue single-use links. Only digests are stored in the database."""

import hashlib
import secrets
from datetime import timedelta
from smtplib import SMTPException
from urllib.parse import urlsplit

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from modules.hrms.models import OnboardingHistory, OnboardingInvitation, OnboardingSession
from modules.hrms.selectors import onboarding_invitation as queries
from modules.hrms.selectors.pre_onboarding import require


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def audit(obj, actor, action):
    record_audit(actor=actor, action=action, entity_type=obj._meta.label, entity_id=obj.pk)


def event(item, actor, action):
    audit(item, actor, action)
    history = OnboardingHistory.objects.create(
        case=item.case, actor_id=actor.pk if actor else item.case.employee_id, event=action
    )
    audit(history, actor, "create")


def expire_sessions(item, actor):
    for session in OnboardingSession.objects.filter(credential__invitation=item, revoked_at=None).select_for_update():
        session.revoked_at = timezone.now()
        session.save(update_fields=["revoked_at", "updated_at"])
        audit(session, actor, "portal_revoke")


@transaction.atomic
def revoke_current(*, actor, case):
    item = OnboardingInvitation.objects.select_for_update().filter(case=case, revoked_at=None).first()
    if not item:
        return False
    item.revoked_at = timezone.now()
    item.save(update_fields=["revoked_at", "updated_at"])
    expire_sessions(item, actor)
    event(item, actor, "invite_revoked")
    return True


def origin():
    base = settings.ONBOARDING_ORIGIN.rstrip("/")
    url = urlsplit(base)
    local = settings.DEBUG and url.hostname in ("localhost", "127.0.0.1", "::1") and url.scheme == "http"
    if (
        not url.hostname
        or url.username is not None
        or url.path
        or url.query
        or url.fragment
        or (url.scheme != "https" and not local)
    ):
        raise DomainError("Configure a trusted onboarding web origin.")
    return base + "/onboarding"


def deliver(item, link, portal):
    login = f"{item.case.tenant.slug}.{item.case.employee.employee_code}"
    html = render_to_string(
        "hrms/onboarding_invitation.html",
        dict(
            link=link,
            portal=portal,
            company=item.case.employee.company.name,
            name=item.case.employee.first_name,
            login=login,
            expires=item.expires_at,
        ),
    )
    connection = get_connection(
        "django.core.mail.backends.smtp.EmailBackend",
        host=settings.ONBOARDING_SMTP_HOST,
        port=settings.ONBOARDING_SMTP_PORT,
        username=settings.ONBOARDING_SMTP_USER,
        password=settings.ONBOARDING_SMTP_PASSWORD,
        use_tls=True,
        use_ssl=False,
        timeout=10,
    )
    mail = EmailMultiAlternatives(
        "Your onboarding invitation",
        f"Set your password within seven days at {link}\nLogin ID {login}\nReturn at {portal}",
        settings.ONBOARDING_FROM_EMAIL,
        [item.recipient],
        connection=connection,
    )
    mail.attach_alternative(html, "text/html")
    return mail.send() == 1


@transaction.atomic
def _issue(actor, pk, operation):
    case = queries.eligible().select_for_update().filter(pk=pk).first()
    if not case:
        raise DomainError("Only a pending onboarding case can receive an invitation.")
    if operation == "revoke":
        if not revoke_current(actor=actor, case=case):
            raise DomainError("No active invitation or access to revoke.")
        return None, None
    if operation not in ("send", "resend"):
        raise DomainError("Unknown invitation action.")
    email = case.employee.personal_email
    if not email or email.casefold() != case.application.email.casefold():
        raise DomainError("Review the personal email against the accepted application.")
    if not queries.preview_enabled() and not (
        settings.ONBOARDING_EMAIL_ENABLED and settings.ONBOARDING_SMTP_HOST and settings.ONBOARDING_FROM_EMAIL
    ):
        raise DomainError("Configure invitation delivery before sending.")
    previous = OnboardingInvitation.objects.filter(case=case).exists()
    if previous != (operation == "resend"):
        raise DomainError("Invitation changed. Refresh the case.")
    if previous:
        revoke_current(actor=actor, case=case)
    token = f"{case.tenant_id}.{secrets.token_urlsafe(32)}"
    item = OnboardingInvitation.objects.create(
        case=case, digest=digest(token), recipient=email, issued_by=actor, expires_at=timezone.now() + timedelta(days=7)
    )
    event(item, actor, "invite_created")
    return item, token


def manage(*, actor, pk, operation):
    require(actor, "approve")
    portal = origin() if operation != "revoke" else ""
    item, token = _issue(actor, pk, operation)
    if not item:
        return {"status": "revoked"}
    link = portal + "#invite=" + token
    if queries.preview_enabled():
        status = "preview"
    else:
        try:
            status = "sent" if deliver(item, link, portal) else "failed"
        except (OSError, SMTPException, ValueError):
            status = "failed"
    with transaction.atomic():
        current = OnboardingInvitation.objects.select_for_update().filter(pk=item.pk, revoked_at=None).first()
        if not current:
            return {"status": "revoked"}
        current.status = status
        current.save(update_fields=["status", "updated_at"])
        event(current, actor, "invite_" + status)
    return {"status": status, **({"preview_url": link} if status == "preview" else {})}
