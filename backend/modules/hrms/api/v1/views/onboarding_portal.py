from django.contrib.auth.models import AnonymousUser
from django.http import HttpResponse
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework.authentication import BaseAuthentication
from rest_framework.decorators import action
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.viewsets import ViewSet

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.onboarding_invitation import ChangePassword, Login, Setup
from modules.hrms.api.v1.serializers.onboarding_profile import SectionCommand
from modules.hrms.api.v1.views.onboarding_review import JoiningCommand, command
from modules.hrms.selectors import onboarding_profile as profile_queries
from modules.hrms.services import onboarding_auth as service
from modules.hrms.services import onboarding_profile as forms
from modules.hrms.services.onboarding_review import detail

from .interview import PrivateResponses


class PortalAuthentication(BaseAuthentication):
    def authenticate(self, request):
        user = AnonymousUser()
        user.tenant_id = None
        header = request.headers.get("Authorization", "")
        if not header:
            return user, None
        scheme, _, token = header.partition(" ")
        if scheme != "Onboarding" or not token or len(token) > 160:
            raise AuthenticationFailed(service.INVALID)
        session = service.authenticate(token)
        user.tenant_id = session.tenant_id
        return user, session

    def authenticate_header(self, request):
        return "Onboarding"


class PortalScheme(OpenApiAuthenticationExtension):
    target_class = PortalAuthentication
    name = "onboardingSession"

    def get_security_definition(self, auto_schema):
        return {
            "type": "apiKey",
            "in": "header",
            "name": "Authorization",
            "description": "Use Onboarding followed by a space and your temporary session token.",
        }


class PortalOnly(BasePermission):
    def has_permission(self, request, view):
        if view.action in ("accept", "login"):
            return request.auth is None
        return isinstance(request.successful_authenticator, PortalAuthentication) and request.auth is not None


class LoginLimit(AnonRateThrottle):
    scope = "onboarding_auth"
    rate = "10/min"


def fields(form, request):
    serializer = form(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


@extend_schema(tags=["Restricted onboarding"])
class PortalViewSet(TenantScopedMixin, PrivateResponses, ViewSet):
    authentication_classes = [PortalAuthentication]
    permission_classes = [PortalOnly]
    parser_classes = [JSONParser]

    @extend_schema(request=Setup, responses=OpenApiTypes.OBJECT, auth=[])
    @action(detail=False, methods=["post"], throttle_classes=[LoginLimit])
    def accept(self, request):
        return Response(service.accept(**fields(Setup, request)))

    @extend_schema(request=Login, responses=OpenApiTypes.OBJECT, auth=[])
    @action(detail=False, methods=["post"], throttle_classes=[LoginLimit])
    def login(self, request):
        return Response(service.login(**fields(Login, request)))

    @extend_schema(responses=OpenApiTypes.OBJECT)
    @action(detail=False, methods=["get"])
    def profile(self, request):
        return Response(service.profile(request.auth))

    @extend_schema(request=ChangePassword, responses={204: None})
    @action(detail=False, methods=["post"], throttle_classes=[LoginLimit])
    def password(self, request):
        service.change(session=request.auth, **fields(ChangePassword, request))
        return Response(status=204)

    @extend_schema(request=None, responses={204: None})
    @action(detail=False, methods=["post"])
    def logout(self, request):
        service.logout(session=request.auth)
        return Response(status=204)

    @extend_schema(responses={(200, "application/pdf"): bytes})
    @action(detail=False, methods=["get"])
    def offer(self, request):
        response = HttpResponse(service.offer_pdf(request.auth), content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="offer.pdf"'
        return response

    @extend_schema(responses=OpenApiTypes.OBJECT)
    @action(detail=False, methods=["get"])
    def progress(self, request):
        return Response(profile_queries.read(session=request.auth))

    @extend_schema(responses=OpenApiTypes.OBJECT)
    @action(detail=False, methods=["get"], url_path=r"sections/(?P<section>[a-z]+)")
    def section(self, request, section=None):
        return Response(profile_queries.read(session=request.auth, section=section))

    @extend_schema(request=SectionCommand, responses=OpenApiTypes.OBJECT)
    @action(detail=False, methods=["post"], url_path="save-section")
    def save_section(self, request):
        return Response(forms.save(session=request.auth, **fields(SectionCommand, request)))

    @extend_schema(request=JoiningCommand, responses=OpenApiTypes.OBJECT)
    @action(detail=False, methods=["get", "post"], parser_classes=[JSONParser, MultiPartParser])
    def joining(self, request):
        if request.method == "GET":
            return Response(detail(profile_queries.current_case(request.auth)))
        return command(request, session=request.auth)
