from django.conf import settings
from django.db.models import F
from django.shortcuts import get_object_or_404
from django.utils import timezone

from modules.hrms.models import OnboardingCase, OnboardingInvitation
from modules.hrms.selectors.pre_onboarding import cases


def eligible():
    return OnboardingCase.objects.filter(
        status="initiated",
        tenant__is_active=True,
        employee__user_id=None,
        employee__tenant_id=F("tenant_id"),
        employee__company__tenant_id=F("tenant_id"),
        application__tenant_id=F("tenant_id"),
        application__job__tenant_id=F("tenant_id"),
        application__job__company_id=F("employee__company_id"),
        application__employee_id=F("employee_id"),
        offer__tenant_id=F("tenant_id"),
        offer__application_id=F("application_id"),
        offer__company_id=F("employee__company_id"),
        employee__status="pre_onboarding",
        employee__profile_status__in=["draft", "submitted", "returned", "approved"],
        employee__is_deleted=False,
        employee__company__is_active=True,
        application__status="onboarding",
        offer__status="accepted",
        offer__is_deleted=False,
    )


def preview_enabled():
    return settings.DEBUG and settings.ONBOARDING_PREVIEW


def state(invitation):
    if not invitation:
        return "not_sent"
    if invitation.revoked_at:
        return "revoked"
    if invitation.accepted_at:
        return "accepted"
    if invitation.status in ("sent", "preview") and invitation.expires_at <= timezone.now():
        return "expired"
    return invitation.status


def details(*, actor, pk):
    case = get_object_or_404(cases(actor), pk=pk)
    item = OnboardingInvitation.objects.filter(case=case).order_by("-created_at", "-pk").first()
    return dict(
        status=state(item),
        email=case.employee.personal_email,
        expires_at=item.expires_at if item else None,
        accepted_at=item.accepted_at if item else None,
        preview=preview_enabled(),
        enabled=preview_enabled() or settings.ONBOARDING_EMAIL_ENABLED,
        history=list(
            case.events.filter(event__startswith="invite_").order_by("-created_at").values("event", "created_at")
        ),
    )
