from drf_spectacular.extensions import OpenApiAuthenticationExtension
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.authentication import BaseAuthentication
from rest_framework.decorators import action
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.attendance import (
    AttendanceSerializer,
    BiometricDeviceSerializer,
    DecisionSerializer,
    PunchBatchSerializer,
    RegularizationSerializer,
)
from modules.hrms.api.v1.serializers.attendance_management import ReportQuery
from modules.hrms.models import Attendance, AttendanceRegularization, BiometricDevice
from modules.hrms.selectors import attendance_reports
from modules.hrms.selectors import attendance_selectors as sel
from modules.hrms.services import attendance_service as svc
from modules.hrms.services import master_data

from .base import HRActionsMixin, own_employee


class AttendanceViewSet(TenantScopedMixin, viewsets.ReadOnlyModelViewSet):
    """HR: all. Manager: self + team. Employee: self."""

    queryset = Attendance.objects.none()
    serializer_class = AttendanceSerializer

    def get_queryset(self):
        return sel.visible_attendance(self.request.user, self.request.query_params)

    @extend_schema(parameters=[ReportQuery], responses=dict)
    @action(detail=False, methods=["get"])
    def calendar(self, request):
        query = ReportQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        employee = own_employee(request.user)
        month = query.validated_data["month"]
        return Response(
            {
                "rows": attendance_reports.register(employee.company, month, employee),
                "punches": attendance_reports.history(employee, month),
                "timezone": employee.company.timezone,
            }
        )


class WebPunchView(TenantScopedMixin, APIView):
    """Alternate check-in and check-out within the company day."""

    @extend_schema(request=None, responses=AttendanceSerializer)
    def post(self, request):
        row = svc.web_punch(employee=own_employee(request.user))
        return Response(AttendanceSerializer(row).data, status=status.HTTP_201_CREATED)


class RegularizationViewSet(
    TenantScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = AttendanceRegularization.objects.none()
    serializer_class = RegularizationSerializer

    def get_queryset(self):
        return sel.visible_regularizations(self.request.user, self.request.query_params)

    def perform_create(self, serializer):
        d = dict(serializer.validated_data)
        employee = d.pop("employee", None) or own_employee(self.request.user)
        serializer.instance = svc.request_regularization(
            actor=self.request.user,
            employee=employee,
            day=d["date"],
            check_in=d["requested_check_in"],
            check_out=d["requested_check_out"],
            reason=d["reason"],
        )

    def _decide(self, request, approve: bool):
        s = DecisionSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        reg = svc.decide_regularization(
            actor=request.user,
            regularization=self.get_object(),
            approve=approve,
            note=s.validated_data["note"],
        )
        return Response(RegularizationSerializer(reg).data)

    @action(detail=True, methods=["post"], serializer_class=DecisionSerializer)
    def approve(self, request, pk=None):
        return self._decide(request, True)

    @action(detail=True, methods=["post"], serializer_class=DecisionSerializer)
    def reject(self, request, pk=None):
        return self._decide(request, False)


class BiometricDeviceViewSet(
    TenantScopedMixin,
    HRActionsMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """HR only. Creating a device returns its API key ONCE."""

    queryset = BiometricDevice.objects.none()
    serializer_class = BiometricDeviceSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]
    hr_actions = ("list", "retrieve", "create", "partial_update")

    def get_queryset(self):
        return sel.devices()

    def perform_update(self, serializer):
        serializer.instance = master_data.update(
            serializer.instance, actor=self.request.user, **serializer.validated_data
        )

    def create(self, request, *args, **kwargs):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        device, key = svc.register_device(actor=request.user, **s.validated_data)
        return Response({**self.get_serializer(device).data, "api_key": key}, status=201)


# ---- device-authenticated ingestion (no user, no JWT) ----
class DevicePrincipal:
    is_authenticated = True
    is_anonymous = False

    def __init__(self, device):
        self.device = device
        self.tenant_id = device.tenant_id


class DeviceKeyAuthentication(BaseAuthentication):
    def authenticate(self, request):
        key = request.headers.get("X-Device-Key")
        if not key:
            return None
        device = svc.authenticate_device(key, request.headers.get("X-Device-Tenant", ""))
        if device is None:
            raise AuthenticationFailed("Invalid or inactive device key.")
        return DevicePrincipal(device), device

    def authenticate_header(self, request):
        return "X-Device-Key"


class DeviceKeyScheme(OpenApiAuthenticationExtension):
    target_class = "modules.hrms.api.v1.views.attendance.DeviceKeyAuthentication"
    name = "DeviceKey"

    def get_security_definition(self, auto_schema):
        return {"type": "apiKey", "in": "header", "name": "X-Device-Key"}


class IsDevice(BasePermission):
    def has_permission(self, request, view):
        return isinstance(request.auth, BiometricDevice)


class BiometricPunchView(TenantScopedMixin, APIView):
    """Biometric devices (or their bridge software) POST batches of punches here."""

    authentication_classes = [DeviceKeyAuthentication]
    permission_classes = [IsDevice]

    @extend_schema(request=PunchBatchSerializer, responses={200: dict})
    def post(self, request):
        s = PunchBatchSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        result = svc.ingest_device_punches(device=request.auth, rows=s.validated_data["punches"])
        return Response(result)
