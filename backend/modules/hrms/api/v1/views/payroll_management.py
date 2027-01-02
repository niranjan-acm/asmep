from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.payroll_management import PayrollCommand, PayrollQuery, PayrollResult
from modules.hrms.selectors.payroll_management import workspace
from modules.hrms.services.payroll_approval import execute
from modules.hrms.services.payroll_export import download


class PayrollManagementView(TenantScopedMixin, APIView):
    serializer_class = PayrollCommand

    @extend_schema(parameters=[PayrollQuery], responses=PayrollResult)
    def get(self, request):
        query = PayrollQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        return Response(workspace(request.user, query.validated_data))

    @extend_schema(request=PayrollCommand, responses=PayrollResult)
    def post(self, request):
        command = PayrollCommand(data=request.data)
        command.is_valid(raise_exception=True)
        data = command.validated_data
        if data["op"] == "read":
            return Response(workspace(request.user, data))
        if data["op"] in ("xlsx", "pdf", "bank_file"):
            return Response(download(request.user, data))
        execute(actor=request.user, data=data)
        return Response({"saved": True})
