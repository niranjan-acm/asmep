from django.db import transaction
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from kernel.audit.services import record_audit
from kernel.common.api import TenantScopedMixin
from modules.hrms.access import can_act_for
from modules.hrms.api.v1.serializers.workspace import SECTIONS, ProfileCommand, describe, parse
from modules.hrms.models import Employee
from modules.hrms.services import onboarding as flow


class EmployeeWorkspaceView(TenantScopedMixin, APIView):
    """Profile sections. GET returns editable fields and permitted actions. POST uses operation, row_id and values."""

    serializer_class = ProfileCommand

    def target(self, request, pk, section):
        employee = Employee.objects.filter(pk=pk, is_deleted=False).first()
        if section not in SECTIONS or not employee or not can_act_for(request.user, employee):
            raise NotFound()
        if not flow.allowed(request.user, employee, section, "view"):
            raise PermissionDenied()
        return employee

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, pk, section):
        employee = self.target(request, pk, section)
        result = describe(request.user, employee, section)
        if section in {"bank", "statutory", "nominees", "documents", "declarations"}:
            record_audit(actor=request.user, entity_type="hrms.Employee", entity_id=pk, action="read_" + section)
        return Response(result, headers={"Cache-Control": "no-store"})

    @extend_schema(request=ProfileCommand, responses=OpenApiTypes.OBJECT)
    @transaction.atomic
    def post(self, request, pk, section):
        employee = self.target(request, pk, section)
        command = ProfileCommand(data=request.data)
        command.is_valid(raise_exception=True)
        data = command.validated_data
        verb = data["operation"]
        if verb in flow.FLOW:
            if section != "overview":
                raise ValidationError("Use the overview section for transitions.")
            state = flow.transition(actor=request.user, employee_id=pk, command=verb, note=data.get("note", ""))
            return Response({"profile_status": state})
        verb = "approve" if verb == "verify" else verb
        if verb not in flow.available(request.user, employee, section):
            raise PermissionDenied()
        raw = data.get("values", {})
        if request.FILES:
            if section != "documents":
                raise ValidationError("Unexpected file.")
            raw = {k: v for k, v in request.data.items() if k not in {"operation", "row_id"}}
        values = {} if verb in ("delete", "approve") else parse(section, employee, raw, verb == "edit")
        row = flow.change(
            actor=request.user,
            employee_id=pk,
            section=section,
            model=SECTIONS[section][0],
            verb=verb,
            row_id=data.get("row_id"),
            values=values,
        )
        return Response({"id": row.pk})
