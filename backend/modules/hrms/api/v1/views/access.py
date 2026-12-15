from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.access import CatalogSerializer, PasswordSerializer, RoleSerializer
from modules.hrms.selectors.access_selectors import catalog
from modules.hrms.services import access_service as svc

from .base import AdminOnly


class RoleView(TenantScopedMixin, APIView):
    permission_classes = [*TenantScopedMixin.permission_classes, AdminOnly]
    serializer_class = RoleSerializer

    @extend_schema(responses=CatalogSerializer)
    def get(self, request):
        return Response(CatalogSerializer(catalog()).data)

    def post(self, request):
        data = RoleSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response(RoleSerializer(svc.save_role(actor=request.user, **data.validated_data)).data)


class PasswordView(TenantScopedMixin, APIView):
    serializer_class = PasswordSerializer

    @extend_schema(responses={204: None})
    def post(self, request):
        data = PasswordSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        svc.change_password(actor=request.user, **data.validated_data)
        return Response(status=204)
