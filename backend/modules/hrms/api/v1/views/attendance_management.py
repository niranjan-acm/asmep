from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from kernel.common.api import TenantScopedMixin
from kernel.rbac.permissions import IsHROrAdmin
from modules.hrms.api.v1.serializers.attendance_management import AttendanceCommand, ReportQuery
from modules.hrms.selectors import attendance_reports
from modules.hrms.services.attendance_export import workbook
from modules.hrms.services.attendance_service import manage


class AttendanceManagementView(TenantScopedMixin, APIView):
    permission_classes = [*TenantScopedMixin.permission_classes, IsHROrAdmin]

    @extend_schema(parameters=[ReportQuery], responses=dict)
    def get(self, request):
        query = ReportQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        args = query.validated_data
        data = attendance_reports.dashboard(args.get("company"), args["month"])
        if args["export"] and "rows" in data:
            return HttpResponse(
                workbook(data["rows"]),
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": 'attachment; filename="attendance.xlsx"', "Cache-Control": "no-store"},
            )
        return Response(data)

    @extend_schema(request=AttendanceCommand, responses=dict)
    def post(self, request):
        command = AttendanceCommand(data=request.data)
        command.is_valid(raise_exception=True)
        return Response(manage(actor=request.user, **command.validated_data))
