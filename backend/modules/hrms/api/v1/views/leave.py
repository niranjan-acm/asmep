from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.attendance import DecisionSerializer
from modules.hrms.api.v1.serializers.leave import (
    AllocateSerializer,
    HolidaySerializer,
    LeaveBalanceSerializer,
    LeaveRequestSerializer,
    LeaveTypeSerializer,
)
from modules.hrms.models import Holiday, LeaveBalance, LeaveRequest, LeaveType
from modules.hrms.selectors import leave_selectors as sel
from modules.hrms.services import leave_service as svc

from .base import HRActionsMixin, MasterDataViewSet, own_employee


class LeaveTypeViewSet(MasterDataViewSet):
    queryset = LeaveType.objects.none()
    serializer_class = LeaveTypeSerializer
    filter_fields = ("is_active",)


class HolidayViewSet(MasterDataViewSet):
    queryset = Holiday.objects.none()
    serializer_class = HolidaySerializer
    filter_fields = ("company",)


class LeaveBalanceViewSet(
    TenantScopedMixin,
    HRActionsMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = LeaveBalance.objects.none()
    serializer_class = LeaveBalanceSerializer
    hr_actions = ("allocate",)

    def get_queryset(self):
        return sel.visible_balances(self.request.user, self.request.query_params)

    @action(detail=False, methods=["post"], serializer_class=AllocateSerializer)
    def allocate(self, request):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        created = svc.allocate_balances(
            actor=request.user, year=s.validated_data["year"], employee=s.validated_data.get("employee")
        )
        return Response({"created": created})


class LeaveRequestViewSet(
    TenantScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """Apply (anyone for themselves), approve/reject (manager of the team, HR), cancel (owner, HR)."""

    queryset = LeaveRequest.objects.none()
    serializer_class = LeaveRequestSerializer

    def get_queryset(self):
        return sel.visible_requests(self.request.user, self.request.query_params)

    def perform_create(self, serializer):
        d = dict(serializer.validated_data)
        employee = d.pop("employee", None) or own_employee(self.request.user)
        serializer.instance = svc.apply_leave(actor=self.request.user, employee=employee, **d)

    def _decide(self, request, approve: bool):
        s = DecisionSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        req = svc.decide_leave(
            actor=request.user,
            leave_request=self.get_object(),
            approve=approve,
            note=s.validated_data["note"],
        )
        return Response(LeaveRequestSerializer(req).data)

    @action(detail=True, methods=["post"], serializer_class=DecisionSerializer)
    def approve(self, request, pk=None):
        return self._decide(request, True)

    @action(detail=True, methods=["post"], serializer_class=DecisionSerializer)
    def reject(self, request, pk=None):
        return self._decide(request, False)

    @action(detail=True, methods=["post"], serializer_class=DecisionSerializer)
    def cancel(self, request, pk=None):
        req = svc.cancel_leave(actor=request.user, leave_request=self.get_object())
        return Response(LeaveRequestSerializer(req).data)
