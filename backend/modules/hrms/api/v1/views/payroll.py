from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.payroll import (
    GenerateSerializer,
    PayslipSerializer,
    PeriodSerializer,
    SalaryStructureSerializer,
)
from modules.hrms.api.v1.serializers.payroll_management import PayrollResult
from modules.hrms.models import Payslip, SalaryStructure
from modules.hrms.selectors import payroll_selectors as sel
from modules.hrms.services import payroll_service as svc

from .base import HRActionsMixin, SensitiveReadMixin


class SalaryStructureViewSet(
    HRActionsMixin,
    TenantScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """HR creates; an employee can read only their own."""

    queryset = SalaryStructure.objects.none()
    serializer_class = SalaryStructureSerializer
    hr_actions = ("create",)

    def get_queryset(self):
        return sel.visible_structures(self.request.user, self.request.query_params)

    def perform_create(self, serializer):
        d = dict(serializer.validated_data)
        components = [dict(c) for c in d.pop("components", [])]
        serializer.instance = svc.set_salary_structure(
            actor=self.request.user,
            employee=d["employee"],
            effective_from=d["effective_from"],
            basic=d["basic"],
            components=components,
        )


class PayslipViewSet(
    SensitiveReadMixin,
    HRActionsMixin,
    TenantScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """HR sees drafts + published. Everyone else sees only their OWN, PUBLISHED payslips."""

    queryset = Payslip.objects.none()
    audit_action = "read_payslip"
    serializer_class = PayslipSerializer
    hr_actions = ("generate", "publish")
    action_rights = {"generate": "payroll.generate", "publish": "payroll.publish"}

    def get_queryset(self):
        return sel.visible_payslips(self.request.user, self.request.query_params)

    @extend_schema(request=None, responses=PayrollResult)
    @action(detail=True, methods=["post"])
    def document(self, request, pk=None):
        from modules.hrms.services.payroll_document import payslip_file

        return Response(payslip_file(request.user, self.get_object()))

    @action(detail=False, methods=["post"], serializer_class=GenerateSerializer)
    def generate(self, request):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        ids = [e.id for e in s.validated_data.get("employees", [])]
        return Response(
            svc.generate_payslips(
                actor=request.user,
                year=s.validated_data["year"],
                month=s.validated_data["month"],
                employee_ids=ids or None,
            )
        )

    @action(detail=False, methods=["post"], serializer_class=PeriodSerializer)
    def publish(self, request):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        count = svc.publish_payslips(actor=request.user, **s.validated_data)
        return Response({"published": count})
