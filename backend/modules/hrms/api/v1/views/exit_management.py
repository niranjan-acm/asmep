from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.exit_management import ExitManagementCommand, ExitManagementResult
from modules.hrms.services.exit_service import execute


class ExitManagementView(TenantScopedMixin, APIView):
    resource = ""

    @extend_schema(request=ExitManagementCommand, responses=ExitManagementResult)
    def post(self, request):
        command = ExitManagementCommand(data=request.data)
        command.is_valid(raise_exception=True)
        result = execute(actor=request.user, resource=self.resource, **command.validated_data)
        return Response(result, headers={"Cache-Control": "private, no-store"})
