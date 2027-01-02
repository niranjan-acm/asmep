from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.leave_management import LeaveCommand, LeaveReportQuery
from modules.hrms.selectors.leave_management import workspace
from modules.hrms.selectors.leave_reports import report
from modules.hrms.services.leave_export import render
from modules.hrms.services.leave_service import execute


class LeaveManagementView(TenantScopedMixin, APIView):
    @extend_schema(parameters=[LeaveReportQuery], responses=OpenApiTypes.OBJECT)
    def get(self, request):
        query = LeaveReportQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        params = query.validated_data
        data = workspace(request.user, params)
        if params.get("report"):
            data = report(data, params["report"])
            if params.get("export"):
                ext = params["export"]
                content = render(data, ext)
                mime = (
                    "application/pdf"
                    if ext == "pdf"
                    else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
                return HttpResponse(
                    content,
                    content_type=mime,
                    headers={
                        "Content-Disposition": f'attachment; filename="leave.{ext}"',
                        "Cache-Control": "no-store",
                    },
                )
        return Response(data, headers={"Cache-Control": "no-store"})

    @extend_schema(request=LeaveCommand, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        command = LeaveCommand(data=request.data)
        command.is_valid(raise_exception=True)
        result = execute(actor=request.user, **command.validated_data)
        if isinstance(result, bytes):
            return HttpResponse(
                result,
                content_type="application/pdf",
                headers={
                    "Content-Disposition": 'attachment; filename="evidence.pdf"',
                    "Cache-Control": "no-store",
                },
            )
        return Response(result, headers={"Cache-Control": "no-store"})
