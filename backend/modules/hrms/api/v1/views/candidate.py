from io import BytesIO

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from kernel.audit.services import record_audit
from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.candidate import (
    CandidateDetail,
    CandidateEnvelope,
    CandidateInput,
    CandidateSummary,
    DuplicateInput,
    ResumeInput,
)
from modules.hrms.models import Candidate
from modules.hrms.selectors import candidate_selectors as selectors
from modules.hrms.services import candidate_service, resume_parser

from .base import RecruitmentAccess


class CandidateViewSet(TenantScopedMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    permission_classes = [*TenantScopedMixin.permission_classes, RecruitmentAccess]
    queryset = Candidate.objects.none()
    serializer_class = CandidateDetail
    http_method_names = ("get", "post", "patch", "options", "head")

    def finalize_response(self, request, response, *args, **kwargs):
        result = super().finalize_response(request, response, *args, **kwargs)
        result["Cache-Control"] = "private, no-store"
        return result

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Candidate.objects.none()
        return selectors.candidates(self.request.query_params if self.action == "list" else {})

    def get_serializer_class(self):
        return CandidateSummary if self.action == "list" else CandidateDetail

    def _save(self, request, instance=None):
        if request.FILES and (set(request.FILES) != {"resume"} or len(request.FILES.getlist("resume")) != 1):
            raise serializers.ValidationError("Choose one resume.")
        payload = request.data
        if request.content_type.startswith("multipart/"):
            payload = serializers.JSONField(binary=True).run_validation(request.data.get("payload"))
        data = CandidateInput(data=payload)
        data.is_valid(raise_exception=True)
        obj = candidate_service.save(
            actor=request.user, data=data.validated_data, candidate=instance, upload=request.FILES.get("resume")
        )
        return Response(CandidateDetail(obj).data, status=200 if instance else 201)

    @extend_schema(request={"application/json": CandidateInput, "multipart/form-data": CandidateEnvelope})
    def create(self, request):
        return self._save(request)

    @extend_schema(request={"application/json": CandidateInput, "multipart/form-data": CandidateEnvelope})
    def partial_update(self, request, pk=None):
        return self._save(request, self.get_object())

    @extend_schema(responses=dict)
    @action(detail=False, methods=["get"], pagination_class=None)
    def choices(self, request):
        return Response(selectors.choices())

    @extend_schema(request=ResumeInput, responses=dict)
    @action(detail=False, methods=["post"], url_path="parse-resume")
    def parse_resume(self, request):
        if set(request.FILES) != {"resume"} or len(request.FILES.getlist("resume")) != 1:
            raise serializers.ValidationError("Choose one resume.")
        _, _, text = resume_parser.extract(request.FILES["resume"])
        return Response(resume_parser.suggestions(text, selectors.choices()))

    @extend_schema(request=DuplicateInput, responses=CandidateSummary(many=True))
    @action(detail=False, methods=["post"], pagination_class=None)
    def duplicates(self, request):
        form = DuplicateInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        data["phone"] = candidate_service.normalize_phone(data.get("phone", ""))
        return Response(CandidateSummary(selectors.duplicates(**data)[:20], many=True).data)

    @extend_schema(responses={(200, "application/octet-stream"): bytes})
    @action(detail=True, methods=["get"], url_path=r"resumes/(?P<version>[0-9]{1,9})")
    def resume(self, request, pk=None, version=None):
        item = get_object_or_404(self.get_object().resumes, version=version)
        record_audit(actor=request.user, action="download_resume", entity_type=item._meta.label, entity_id=item.pk)
        return FileResponse(
            BytesIO(bytes(item.content)),
            as_attachment=True,
            filename=f"resume-v{item.version}.{item.extension}",
            content_type="application/octet-stream",
            headers={"X-Content-Type-Options": "nosniff"},
        )
