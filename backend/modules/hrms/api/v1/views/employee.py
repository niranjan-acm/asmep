from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from kernel.common.api import TenantScopedMixin
from kernel.rbac.permissions import IsHROrAdmin
from modules.hrms.access import get_employee, profile_permissions
from modules.hrms.api.v1 import access_docs
from modules.hrms.api.v1.serializers.access import GrantSerializer
from modules.hrms.api.v1.serializers.employee import (
    BankDetailSerializer,
    CreateLoginSerializer,
    EmployeeDocumentSerializer,
    EmployeeSerializer,
    OffboardSerializer,
    ProfilePhotoSerializer,
    SelfProfileSerializer,
    SetRoleSerializer,
)
from modules.hrms.models import BankDetail, Employee, EmployeeDocument
from modules.hrms.selectors import employee_selectors as sel
from modules.hrms.selectors.access_selectors import assignment
from modules.hrms.services import employee_service as svc
from modules.hrms.services.access_service import set_access

from .base import AdminOnly, HRActionsMixin, own_employee


class EmployeeViewSet(HRActionsMixin, TenantScopedMixin, viewsets.ModelViewSet):
    """HR: full CRUD. Manager: read team. Employee: read self."""

    queryset = Employee.objects.none()
    serializer_class = EmployeeSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]
    action_rights = {"create": "employee.create"}
    hr_actions = ("create", "partial_update", "offboard", "create_login", "set_role")

    def get_queryset(self):
        return sel.visible_employees(self.request.user, self.request.query_params)

    def perform_create(self, serializer):
        serializer.instance = svc.create_employee(actor=self.request.user, **serializer.validated_data)

    def perform_update(self, serializer):
        serializer.instance = svc.update_employee(
            actor=self.request.user, employee=serializer.instance, **serializer.validated_data
        )

    @access_docs.read_access
    @access_docs.write_access
    @action(
        detail=True,
        methods=["get", "post"],
        serializer_class=GrantSerializer,
        permission_classes=[*TenantScopedMixin.permission_classes, AdminOnly],
    )
    def access(self, request, pk=None):
        employee = self.get_object()
        if request.method == "POST":
            data = self.get_serializer(data=request.data)
            data.is_valid(raise_exception=True)
            set_access(actor=request.user, employee=employee, **data.validated_data)
        return Response(GrantSerializer(assignment(employee)).data)

    @action(detail=True, methods=["post"], serializer_class=OffboardSerializer)
    def offboard(self, request, pk=None):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        emp = svc.offboard_employee(actor=request.user, employee=self.get_object(), **s.validated_data)
        return Response(EmployeeSerializer(emp, context=self.get_serializer_context()).data)

    @access_docs.create_login
    @action(
        detail=True,
        methods=["post"],
        url_path="create-login",
        serializer_class=CreateLoginSerializer,
    )
    def create_login(self, request, pk=None):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        emp = svc.create_login(actor=request.user, employee=self.get_object(), **s.validated_data)
        return Response(EmployeeSerializer(emp, context=self.get_serializer_context()).data, status=201)

    @access_docs.set_role
    @action(detail=True, methods=["post"], url_path="set-role", serializer_class=SetRoleSerializer)
    def set_role(self, request, pk=None):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        emp = svc.set_role(actor=request.user, employee=self.get_object(), role=s.validated_data["role"])
        return Response(EmployeeSerializer(emp, context=self.get_serializer_context()).data)


class MeView(TenantScopedMixin, APIView):
    """Who am I + what can I do. Employees may also edit a few personal fields."""

    serializer_class = SelfProfileSerializer

    @access_docs.profile
    def get(self, request):
        emp = get_employee(request.user)
        return Response(
            {
                "user": {
                    "id": str(request.user.id),
                    "username": request.user.username,
                    "role": request.user.role,
                },
                "employee": EmployeeSerializer(emp, context={"request": request}).data if emp else None,
                "permissions": profile_permissions(request.user),
            }
        )

    @extend_schema(responses=EmployeeSerializer)
    def patch(self, request):
        s = SelfProfileSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        emp = svc.update_own_profile(actor=request.user, employee=own_employee(request.user), **s.validated_data)
        return Response(EmployeeSerializer(emp, context={"request": request}).data)


class EmployeeDocumentViewSet(
    HRActionsMixin,
    TenantScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Own documents (employee) or everyone's (HR). Managers cannot see others' documents."""

    queryset = EmployeeDocument.objects.none()
    serializer_class = EmployeeDocumentSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    hr_actions = ("destroy", "verify")

    def get_queryset(self):
        return sel.visible_documents(self.request.user, self.request.query_params)

    def perform_create(self, serializer):
        data = dict(serializer.validated_data)
        employee = data.pop("employee", None) or own_employee(self.request.user)
        serializer.instance = svc.add_document(actor=self.request.user, employee=employee, **data)

    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        doc = svc.verify_document(actor=request.user, document=self.get_object())
        return Response(self.get_serializer(doc).data)


class BankDetailViewSet(
    TenantScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """POST is an upsert for the given employee (HR) or the caller (employee)."""

    queryset = BankDetail.objects.none()
    serializer_class = BankDetailSerializer

    def get_queryset(self):
        return sel.visible_bank_details(self.request.user)

    def perform_create(self, serializer):
        data = dict(serializer.validated_data)
        employee = data.pop("employee", None) or own_employee(self.request.user)
        serializer.instance = svc.upsert_bank_detail(actor=self.request.user, employee=employee, **data)


class MeProfilePhotoView(TenantScopedMixin, APIView):
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(request=ProfilePhotoSerializer, responses=EmployeeSerializer)
    def post(self, request):
        s = ProfilePhotoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        emp = svc.update_profile_photo(
            actor=request.user,
            employee=own_employee(request.user),
            photo=s.validated_data["photo"],
        )
        return Response(EmployeeSerializer(emp, context={"request": request}).data)

    @extend_schema(responses=EmployeeSerializer)
    def delete(self, request):
        emp = svc.remove_profile_photo(
            actor=request.user,
            employee=own_employee(request.user),
        )
        return Response(EmployeeSerializer(emp, context={"request": request}).data)


__all__ = ["IsHROrAdmin"]
