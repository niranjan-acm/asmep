from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.engagement import EngagementCommand, EngagementResult
from modules.hrms.services.engagement_service import execute


class EngagementView(TenantScopedMixin, APIView):
    resource = ""

    @extend_schema(request=EngagementCommand, responses=EngagementResult)
    def post(self, request):
        command = EngagementCommand(data=request.data)
        command.is_valid(raise_exception=True)
        result = execute(actor=request.user, resource=self.resource, **command.validated_data)
        return Response(result, headers={"Cache-Control": "private, no-store"})
