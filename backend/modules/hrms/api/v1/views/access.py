from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1 import access_docs
from modules.hrms.api.v1.serializers.access import (
    CatalogSerializer,
    DashboardSerializer,
    PasswordSerializer,
    RedeemSerializer,
    RoleSerializer,
)
from modules.hrms.selectors.access_selectors import catalog, dashboard
from modules.hrms.services import access_service as svc

from .base import AdminOnly


class RoleView(TenantScopedMixin, APIView):
    permission_classes = [*TenantScopedMixin.permission_classes, AdminOnly]
    serializer_class = RoleSerializer

    @access_docs.catalog
    def get(self, request):
        return Response(CatalogSerializer(catalog()).data)

    @access_docs.save_role
    def post(self, request):
        data = RoleSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(RoleSerializer(svc.save_role(actor=request.user, **data.validated_data)).data)


class PasswordView(TenantScopedMixin, APIView):
    serializer_class = PasswordSerializer

    @access_docs.password
    def post(self, request):
        data = PasswordSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        svc.change_password(actor=request.user, **data.validated_data)
        return Response(status=204)


class DashboardView(TenantScopedMixin, APIView):
    permission_classes = [*TenantScopedMixin.permission_classes, AdminOnly]
    serializer_class = DashboardSerializer

    def get(self, request):
        return Response(DashboardSerializer(dashboard()).data, headers={"Cache-Control": "no-store"})


class ResetThrottle(AnonRateThrottle):
    scope = "hrms_reset"
    rate = "10/minute"


class RedeemView(APIView):
    """Exchange an admin-issued one-time code before sign-in. Tenant resolved by verified credential."""

    authentication_classes = []
    throttle_classes = [ResetThrottle]
    permission_classes = [AllowAny]
    serializer_class = RedeemSerializer

    @extend_schema(responses={204: None})
    def post(self, request):
        data = RedeemSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        svc.redeem_reset(**data.validated_data)
        return Response(status=204)
