from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.compliance import ComplianceCommand, ComplianceResult
from modules.hrms.services.compliance_register import execute


class ComplianceView(TenantScopedMixin, APIView):
    resource = ""

    @extend_schema(request=ComplianceCommand, responses=ComplianceResult)
    def post(self, request):
        command = ComplianceCommand(data=request.data)
        command.is_valid(raise_exception=True)
        result = execute(actor=request.user, resource=self.resource, **command.validated_data)
        return Response(result, headers={"Cache-Control": "private, no-store"})
