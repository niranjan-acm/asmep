from datetime import UTC, datetime

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from kernel.accounts.models import UserRoleSession
from kernel.audit.services import record_audit
from kernel.rbac.policy import assignments, enabled, valid_scope
from kernel.tenancy.context import tenant_context


def validate_session(user, token, *, lock=False):
    if not user.tenant_id or not user.tenant.is_active or not user.is_active:
        raise AuthenticationFailed("Inactive account or tenant.")
    if not enabled() and not token.get("sid"):
        return None
    sessions = UserRoleSession.objects.filter(user=user, is_active=True, expires_at__gt=timezone.now(), revoked_at=None)
    if lock:
        sessions = sessions.select_for_update()
    session = sessions.filter(pk=token.get("sid"), session_version=token.get("sv")).first()
    if session is None:
        raise AuthenticationFailed("Session changed. Sign in again.")
    grant = assignments(user).filter(pk=session.role_assignment_id).first()
    if not grant or not valid_scope(grant):
        raise AuthenticationFailed("Role assignment unavailable.")
    user.active_assignment = grant
    user.role_session = session
    return session


class RoleAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        with tenant_context(user.tenant_id):
            validate_session(user, validated_token)
        return user


def tokens(user, session, refresh=None):
    refresh = refresh or RefreshToken.for_user(user)
    refresh["sid"] = str(session.pk)
    refresh["sv"] = session.session_version
    refresh["exp"] = int(session.expires_at.timestamp())
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "active_assignment_id": str(session.role_assignment_id),
    }


def log(user, session, action, previous=None):
    record_audit(
        actor=user,
        target_user_id=user.pk,
        entity_type="accounts.UserRoleSession",
        entity_id=session.pk,
        action=action,
        changes={"assignment": str(session.role_assignment_id), "previous": str(previous) if previous else None},
    )


class LoginSerializer(TokenObtainPairSerializer):
    @transaction.atomic
    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user
        if not user.tenant_id or not user.tenant.is_active:
            raise AuthenticationFailed("Tenant unavailable.")
        with tenant_context(user.tenant_id):
            if not enabled():
                return data
            grant = next(
                (
                    g
                    for g in assignments(user)
                    if (g.is_default or (g.role.is_system and g.role.code == "EMPLOYEE" and g.scope_type == "self"))
                    and valid_scope(g)
                ),
                None,
            )
            if not grant:
                raise AuthenticationFailed("Ask your administrator to assign a default role.")
            refresh = RefreshToken(data["refresh"])
            session = UserRoleSession.objects.create(
                user=user, role_assignment=grant, expires_at=datetime.fromtimestamp(refresh["exp"], UTC)
            )
            log(user, session, "role_login")
            return tokens(user, session, refresh)


class RefreshSerializer(TokenRefreshSerializer):
    @transaction.atomic
    def validate(self, attrs):
        token = RefreshToken(attrs["refresh"])
        user = RoleAuthentication().get_user(token)
        with tenant_context(user.tenant_id):
            validate_session(user, token, lock=True)
            return super().validate(attrs)


@transaction.atomic
def switch(*, user, token, assignment_id):
    session = validate_session(user, token, lock=True)
    if session is None:
        raise PermissionDenied("Role sessions are not enabled.")
    previous = session.role_assignment_id
    session.session_version += 1
    if assignment_id is None:
        session.is_active = False
        session.revoked_at = timezone.now()
        session.save()
        log(user, session, "role_logout")
        return {}
    grant = assignments(user).filter(pk=assignment_id).first()
    if not grant or not valid_scope(grant):
        raise PermissionDenied("Invalid assignment.")
    session.role_assignment = grant
    session.last_switched_at = timezone.now()
    session.save()
    log(user, session, "role_switch", previous)
    return tokens(user, session)
