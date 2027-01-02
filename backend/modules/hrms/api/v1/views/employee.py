from uuid import UUID

from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from kernel.audit.services import record_audit
from kernel.common.api import TenantScopedMixin
from kernel.common.exceptions import DomainError
from kernel.rbac.permissions import IsHROrAdmin
from kernel.rbac.policy import Policy, current_role
from modules.hrms.access import get_employee, is_hr, profile_permissions
from modules.hrms.api.v1 import access_docs
from modules.hrms.api.v1.serializers import employee as imports
from modules.hrms.api.v1.serializers.access import (
    GrantSerializer,
    ResetCodeSerializer,
    RevokeSerializer,
    ScopeSerializer,
)
from modules.hrms.api.v1.serializers.employee import (
    BankDetailSerializer,
    CreateLoginSerializer,
    EmployeeDocumentSerializer,
    EmployeeImportPreviewRequestSerializer,
    EmployeeImportPreviewSerializer,
    EmployeeImportTemplateQuerySerializer,
    EmployeeSerializer,
    OffboardSerializer,
    ProfilePhotoSerializer,
    SelfProfileSerializer,
    SetRoleSerializer,
)
from modules.hrms.models import BankDetail, Employee, EmployeeDocument
from modules.hrms.selectors import employee_selectors as sel
from modules.hrms.selectors.access_selectors import assignment, scoped_roles
from modules.hrms.selectors.employee_import_selectors import _authorized_company
from modules.hrms.services import employee_service as svc
from modules.hrms.services.access_service import assign_scope, issue_reset, revoke_scope, set_access

from .base import AdminOnly, HRActionsMixin, SensitiveReadMixin, own_employee
from .private_files import private_file

XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class EmployeeViewSet(HRActionsMixin, TenantScopedMixin, viewsets.ModelViewSet):
    """HR: full CRUD. Manager: read team. Employee: read self."""

    queryset = Employee.objects.none()
    serializer_class = EmployeeSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]
    action_rights = {
        "create": "employee.create",
        "import_template": "employee.create",
        "import_preview": "employee.create",
        "import_confirm": "employee.create",
        "import_cancel": "employee.create",
        "import_history": "employee.create",
        "import_history_detail": "employee.create",
    }
    hr_actions = (
        "create",
        "partial_update",
        "offboard",
        "create_login",
        "set_role",
        "import_template",
        "import_preview",
        "import_confirm",
        "import_cancel",
        "import_history",
        "import_history_detail",
    )

    @extend_schema(
        description="Validate one XLSX up to 5 MiB. Supply idempotency_key to register a batch.",
        request={"multipart/form-data": EmployeeImportPreviewRequestSerializer},
        responses={
            200: EmployeeImportPreviewSerializer,
            400: OpenApiResponse(description="Invalid request, workbook or template."),
            401: OpenApiResponse(description="Authentication required."),
            403: OpenApiResponse(description="Company or import mode access denied."),
            409: OpenApiResponse(description="Batch changed. Repeat validation."),
            413: OpenApiResponse(description="Workbook exceeds 5 MiB."),
            415: OpenApiResponse(description="Use multipart/form-data."),
        },
    )
    @action(detail=False, methods=["post"], url_path="import-preview", parser_classes=[MultiPartParser])
    def import_preview(self, request) -> Response:
        from modules.hrms.services.employee_import_batch import register_import_preview
        from modules.hrms.services.employee_import_parser import MAX_UPLOAD, ImportFileError
        from modules.hrms.services.employee_import_preview import preview_employee_import

        query = EmployeeImportPreviewRequestSerializer(data=request.data)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        mode = data["import_mode"]
        actor = request.user
        if mode in ("update", "upsert"):
            grant = getattr(actor, "active_assignment", None)
            if grant is None:
                if not is_hr(actor):
                    raise PermissionDenied
            elif not Policy(grant).permits("HRMS", "employee-master", "edit"):
                raise PermissionDenied
        _authorized_company(actor, data["company_id"])
        if len(request.FILES.getlist("file")) != 1 or len(request.FILES) != 1:
            return Response({"file": ["Upload exactly one workbook."]}, status=400)
        upload = data["file"]
        if upload.size > MAX_UPLOAD:
            return Response(
                {"code": "FILE_002", "detail": "The workbook exceeds the 5 MiB upload limit."},
                status=413,
            )
        try:
            key = data.get("idempotency_key")
            preview = register_import_preview if key else preview_employee_import
            result = preview(
                actor=actor,
                company_id=data["company_id"],
                mode=mode,
                filename=upload.name,
                content=upload.read(MAX_UPLOAD + 1),
                **({"idempotency_key": key} if key else {}),
            )
        except ImportFileError as exc:
            return Response(
                {"code": exc.code, "detail": str(exc)},
                status=413 if exc.code == "FILE_002" else 400,
            )
        except (ValueError, DomainError):
            return Response({"detail": "Preview unavailable. Repeat validation."}, status=409)
        response = Response(EmployeeImportPreviewSerializer(result).data)
        response["Cache-Control"] = "private, no-store"
        return response

    @extend_schema(
        request={"multipart/form-data": imports.EmployeeImportConfirmSerializer},
        description="Execute a ready batch once. Check status for completed or failed outcomes.",
        responses={
            200: imports.EmployeeImportExecutionSerializer,
            400: OpenApiResponse(description="Invalid confirmation."),
            403: OpenApiResponse(description="Import access denied."),
            409: OpenApiResponse(description="Batch unavailable or changed."),
            413: OpenApiResponse(description="Workbook exceeds 5 MiB."),
        },
    )
    @action(detail=False, methods=["post"], url_path="import-confirm", parser_classes=[MultiPartParser])
    def import_confirm(self, request) -> Response:
        from modules.hrms.services.employee_import_execution import execute_employee_import
        from modules.hrms.services.employee_import_parser import MAX_UPLOAD

        query = imports.EmployeeImportConfirmSerializer(data=request.data)
        query.is_valid(raise_exception=True)
        data = query.validated_data
        if len(request.FILES) != 1 or any(len(request.data.getlist(key)) != 1 for key in query.fields):
            return Response({"detail": "Submit each field and workbook once."}, status=400)
        upload = data["file"]
        if upload.size > MAX_UPLOAD:
            return Response({"detail": "Workbook exceeds 5 MiB."}, status=413)
        try:
            result = execute_employee_import(
                actor=request.user,
                company_id=data["company_id"],
                batch_id=data["batch_id"],
                mode=data["import_mode"],
                confirmed=data["confirmed"],
                filename=upload.name,
                content=upload.read(MAX_UPLOAD + 1),
            )
        except DomainError:
            return Response({"detail": "Check batch history or repeat validation."}, status=409)
        return Response(
            imports.EmployeeImportExecutionSerializer(result).data,
            headers={"Cache-Control": "private, no-store"},
        )

    @extend_schema(
        request=imports.EmployeeImportCancelSerializer,
        responses={200: imports.EmployeeImportStatusSerializer, 409: OpenApiTypes.OBJECT},
    )
    @action(detail=False, methods=["post"], url_path="import-cancel", parser_classes=[JSONParser])
    def import_cancel(self, request) -> Response:
        from modules.hrms.services.employee_import_batch import cancel_import_batch

        query = imports.EmployeeImportCancelSerializer(data=request.data)
        query.is_valid(raise_exception=True)
        try:
            batch = cancel_import_batch(actor=request.user, **query.validated_data)
        except DomainError:
            return Response({"detail": "Batch cannot be cancelled."}, status=409)
        return Response({"batch_id": str(batch.pk), "status": batch.status})

    @extend_schema(
        operation_id="v1_hrms_employees_import_history_list",
        parameters=[imports.EmployeeImportHistoryQuerySerializer],
        responses=imports.EmployeeImportHistorySerializer,
    )
    @action(detail=False, methods=["get"], url_path="import-history")
    def import_history(self, request) -> Response:
        from modules.hrms.services.employee_import_history import list_import_history

        query = imports.EmployeeImportHistoryQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        try:
            result = list_import_history(actor=request.user, **query.validated_data)
        except DomainError:
            return Response({"detail": "Check history filters."}, status=400)
        return Response(
            imports.EmployeeImportHistorySerializer(result).data,
            headers={"Cache-Control": "private, no-store"},
        )

    @extend_schema(
        operation_id="v1_hrms_employees_import_history_retrieve",
        parameters=[
            imports.EmployeeImportPageSerializer,
            OpenApiParameter("batch_id", OpenApiTypes.UUID, OpenApiParameter.PATH),
        ],
        responses=imports.EmployeeImportDetailSerializer,
    )
    @action(detail=False, methods=["get"], url_path=r"import-history/(?P<batch_id>[^/.]+)")
    def import_history_detail(self, request, batch_id: str) -> Response:
        from modules.hrms.services.employee_import_history import get_import_history

        query = imports.EmployeeImportPageSerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        try:
            identifier = UUID(batch_id)
        except ValueError:
            return Response({"detail": "Invalid batch ID."}, status=400)
        result = get_import_history(actor=request.user, batch_id=identifier, **query.validated_data)
        return Response(
            imports.EmployeeImportDetailSerializer(result).data,
            headers={"Cache-Control": "private, no-store"},
        )

    @extend_schema(
        description="Download a blank employee workbook with active company reference lists.",
        parameters=[EmployeeImportTemplateQuerySerializer],
        responses={
            (200, XLSX_TYPE): OpenApiTypes.BINARY,
            400: OpenApiResponse(description="Missing or invalid company UUID."),
            401: OpenApiResponse(description="Authentication required."),
            403: OpenApiResponse(description="Company or template access denied."),
        },
    )
    @action(detail=False, methods=["get"], url_path="import-template")
    def import_template(self, request) -> HttpResponse:
        from modules.hrms.services.employee_import_template import (
            TEMPLATE_VERSION,
            build_company_employee_import_template,
        )

        query = EmployeeImportTemplateQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        company_id = query.validated_data["company_id"]
        content = build_company_employee_import_template(actor=request.user, company_id=company_id)
        response = HttpResponse(content, content_type=XLSX_TYPE)
        response["Content-Disposition"] = f'attachment; filename="ASMEP_Employee_Import_v{TEMPLATE_VERSION}.xlsx"'
        response["Cache-Control"] = "private, no-store"
        record_audit(
            actor=request.user,
            action="download_import_template",
            entity_type="hrms.Company",
            entity_id=company_id,
            changes={"template_version": TEMPLATE_VERSION},
        )
        return response

    @extend_schema(
        methods=["GET"],
        description="Admin only. Unrevoked assignments including scheduled and expired roles.",
        responses=ScopeSerializer(many=True),
    )
    @extend_schema(
        methods=["POST"],
        description="Admin only. Grant directory or approval rights within a scope. Start defaults to now.",
        request=ScopeSerializer,
        responses={201: ScopeSerializer},
    )
    @action(
        detail=True,
        methods=["get", "post"],
        pagination_class=None,
        permission_classes=[*TenantScopedMixin.permission_classes, AdminOnly],
    )
    def scopes(self, request, pk=None):
        employee = self.get_object()
        if request.method == "GET":
            return Response(ScopeSerializer(scoped_roles(employee), many=True).data)
        data = ScopeSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = dict(data.validated_data)
        grant = assign_scope(
            actor=request.user,
            employee=employee,
            role=values.pop("role_id"),
            company=values.pop("company_id", None),
            department=values.pop("department_id", None),
            **values,
        )
        return Response(ScopeSerializer(grant).data, status=201)

    @extend_schema(
        description="Admin only. Revoke one scoped assignment immediately.",
        request=RevokeSerializer,
        responses={204: None},
    )
    @action(
        detail=True,
        methods=["post"],
        url_path="revoke-scope",
        permission_classes=[*TenantScopedMixin.permission_classes, AdminOnly],
    )
    def revoke_scope(self, request, pk=None):
        data = RevokeSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        revoke_scope(actor=request.user, employee=self.get_object(), **data.validated_data)
        return Response(status=204)

    @extend_schema(
        request=None,
        description="Admin only. Invalidate the password and issue a private one-use code valid for 15 minutes.",
        responses=ResetCodeSerializer,
    )
    @action(
        detail=True,
        methods=["post"],
        url_path="reset-login",
        permission_classes=[*TenantScopedMixin.permission_classes, AdminOnly],
    )
    def reset_login(self, request, pk=None):
        token = issue_reset(actor=request.user, employee=self.get_object())
        return Response({"token": token}, headers={"Cache-Control": "no-store"})

    def get_queryset(self):
        return sel.visible_employees(self.request.user, self.request.query_params)

    def perform_create(self, serializer):
        serializer.instance = svc.create_employee(
            actor=self.request.user, profile_status="draft", **serializer.validated_data
        )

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
                    "role": current_role(request.user),
                },
                "employee": EmployeeSerializer(emp, context={"request": request}).data if emp else None,
                "active_assignment_id": getattr(getattr(request.user, "active_assignment", None), "pk", None),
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

    @extend_schema(responses={(200, "application/octet-stream"): bytes})
    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        item = self.get_object()
        return private_file(request, item, item.file, "download_document")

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
    SensitiveReadMixin,
    TenantScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """POST is an upsert for the given employee (HR) or the caller (employee)."""

    queryset = BankDetail.objects.none()
    audit_action = "read_bank"
    serializer_class = BankDetailSerializer

    def get_queryset(self):
        return sel.visible_bank_details(self.request.user)

    def perform_create(self, serializer):
        data = dict(serializer.validated_data)
        employee = data.pop("employee", None) or own_employee(self.request.user)
        serializer.instance = svc.upsert_bank_detail(actor=self.request.user, employee=employee, **data)


class MeProfilePhotoView(TenantScopedMixin, APIView):
    @extend_schema(responses={(200, "application/octet-stream"): bytes})
    def get(self, request):
        emp = own_employee(request.user)
        return private_file(request, emp, emp.profile_photo, "download_photo")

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
