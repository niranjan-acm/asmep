from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from kernel.common.api import TenantScopedMixin
from kernel.common.master_history import MasterEvent, master_events
from modules.hrms.access import allowed
from modules.hrms.api.v1.serializers.employee import EmployeeSerializer
from modules.hrms.api.v1.serializers.recruitment import (
    ApplicantSerializer,
    HireSerializer,
    InternalJobSerializer,
    JobPostingSerializer,
    MoveSerializer,
    VacancyChoicesSerializer,
)
from modules.hrms.models import Applicant, JobPosting
from modules.hrms.selectors import recruitment_selectors as sel
from modules.hrms.services import recruitment_service as svc

from .base import MasterDataViewSet, RecruitmentAccess
from .private_files import private_file


class JobPostingViewSet(MasterDataViewSet):
    """Open jobs are visible to everyone in the tenant (internal job board); HR manages them."""

    public_jobs = True
    permission_classes = [*TenantScopedMixin.permission_classes, RecruitmentAccess]
    queryset = JobPosting.objects.none()
    serializer_class = JobPostingSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]

    def manages_jobs(self):
        return not getattr(self, "swagger_fake_view", False) and allowed(self.request.user, "recruitment.manage")

    def get_serializer_class(self):
        if getattr(self, "swagger_fake_view", False):
            return JobPostingSerializer
        return JobPostingSerializer if self.manages_jobs() else InternalJobSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return JobPosting.objects.none()
        params = self.request.query_params if self.action == "list" else {}
        return sel.jobs(params, manage=self.manages_jobs())

    def perform_create(self, serializer):
        serializer.instance = svc.save_job(actor=self.request.user, data=serializer.validated_data)

    def perform_update(self, serializer):
        serializer.instance = svc.save_job(
            actor=self.request.user, job=serializer.instance, data=serializer.validated_data
        )

    @extend_schema(responses=VacancyChoicesSerializer)
    @action(detail=False, methods=["get"], pagination_class=None, url_path="choices")
    def vacancy_choices(self, request):
        if not self.manages_jobs():
            raise PermissionDenied()
        return Response(sel.vacancy_choices())

    @extend_schema(responses=MasterEvent(many=True))
    @action(detail=True, methods=["get"], pagination_class=None)
    def history(self, request, pk=None):
        if not self.manages_jobs():
            raise PermissionDenied()
        return Response(MasterEvent(master_events(self.get_object()), many=True).data)

    @action(detail=True, methods=["post"], serializer_class=JobPostingSerializer)
    def open(self, request, pk=None):
        return Response(JobPostingSerializer(svc.open_job(actor=request.user, job=self.get_object())).data)

    @action(detail=True, methods=["post"], serializer_class=JobPostingSerializer)
    def close(self, request, pk=None):
        return Response(JobPostingSerializer(svc.close_job(actor=request.user, job=self.get_object())).data)


class ApplicantViewSet(
    TenantScopedMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """HR/Admin only (candidate data is confidential)."""

    permission_classes = [*TenantScopedMixin.permission_classes, RecruitmentAccess]
    queryset = Applicant.objects.none()
    serializer_class = ApplicantSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @extend_schema(responses={(200, "application/octet-stream"): bytes})
    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        item = self.get_object()
        return private_file(request, item, item.resume, "download_resume")

    def get_queryset(self):
        return sel.applicants(self.request.query_params)

    def perform_create(self, serializer):
        d = dict(serializer.validated_data)
        serializer.instance = svc.add_applicant(actor=self.request.user, job=d.pop("job"), **d)

    @action(detail=True, methods=["post"], serializer_class=MoveSerializer)
    def move(self, request, pk=None):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        a = svc.move_applicant(actor=request.user, applicant=self.get_object(), status=s.validated_data["status"])
        return Response(ApplicantSerializer(a).data)

    @action(detail=True, methods=["post"], serializer_class=HireSerializer)
    def hire(self, request, pk=None):
        s = self.get_serializer(data=request.data)
        s.is_valid(raise_exception=True)
        emp = svc.hire_applicant(actor=request.user, applicant=self.get_object(), **s.validated_data)
        return Response(EmployeeSerializer(emp, context={"request": request}).data, status=201)
