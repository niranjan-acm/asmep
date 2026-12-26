from drf_spectacular.utils import extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers import interview as forms
from modules.hrms.api.v1.serializers.recruitment import MoveSerializer
from modules.hrms.models import Applicant, InterviewSchedule
from modules.hrms.selectors import interview_selectors as selectors
from modules.hrms.selectors import recruitment_selectors
from modules.hrms.services import interview_service as service
from modules.hrms.services import recruitment_service

from .base import RecruitmentAccess


def validated(form, request):
    serializer = form(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


class PrivateResponses:
    def finalize_response(self, request, response, *args, **kwargs):
        result = super().finalize_response(request, response, *args, **kwargs)
        result["Cache-Control"] = "private, no-store"
        return result


class JobApplicationViewSet(TenantScopedMixin, PrivateResponses, mixins.ListModelMixin, viewsets.GenericViewSet):
    permission_classes = [*TenantScopedMixin.permission_classes, RecruitmentAccess]
    queryset = Applicant.objects.none()
    serializer_class = forms.ApplicationSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return recruitment_selectors.applicants(self.request.query_params if self.action == "list" else {})

    @extend_schema(request=MoveSerializer)
    @action(detail=True, methods=["post"])
    def move(self, request, pk=None):
        app = recruitment_service.move_applicant(
            actor=request.user, applicant=self.get_object(), **validated(MoveSerializer, request)
        )
        return Response(self.get_serializer(app).data)

    @extend_schema(responses=forms.HistorySerializer(many=True))
    @action(detail=True, methods=["get"], pagination_class=None)
    def timeline(self, request, pk=None):
        rows = self.get_object().history.order_by("created_at", "pk")
        return Response(forms.HistorySerializer(rows, many=True).data)


class SelectedCandidateViewSet(TenantScopedMixin, PrivateResponses, mixins.ListModelMixin, viewsets.GenericViewSet):
    permission_classes = [*TenantScopedMixin.permission_classes, RecruitmentAccess]
    queryset = Applicant.objects.none()
    serializer_class = forms.ApplicationSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return recruitment_selectors.applicants(self.request.query_params).filter(status=Applicant.Status.SELECTED)


class InterviewViewSet(TenantScopedMixin, PrivateResponses, mixins.ListModelMixin, viewsets.GenericViewSet):
    permission_classes = [*TenantScopedMixin.permission_classes, RecruitmentAccess]
    queryset = InterviewSchedule.objects.none()
    serializer_class = forms.ScheduleSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return selectors.schedules(self.request.query_params if self.action == "list" else {})

    @extend_schema(responses=dict)
    @action(detail=False, methods=["get"], pagination_class=None)
    def choices(self, request):
        return Response(selectors.choices())

    @extend_schema(request=forms.NewSlotInput)
    def create(self, request):
        data = validated(forms.NewSlotInput, request)
        slot = service.schedule_interview(actor=request.user, application=data.pop("application"), data=data)
        return Response(self.get_serializer(self.get_queryset().get(pk=slot.pk)).data, status=201)

    @extend_schema(request=forms.SlotInput)
    @action(detail=True, methods=["post"])
    def reschedule(self, request, pk=None):
        old = self.get_object()
        slot = service.schedule_interview(
            actor=request.user,
            application=old.round.application,
            data=validated(forms.SlotInput, request),
            previous=old,
        )
        return Response(self.get_serializer(self.get_queryset().get(pk=slot.pk)).data)

    @extend_schema(request=forms.CancelInput, responses={204: None})
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        service.cancel(actor=request.user, schedule=self.get_object(), **validated(forms.CancelInput, request))
        return Response(status=204)

    @extend_schema(request=forms.DeliveryInput, responses={204: None})
    @action(detail=True, methods=["post"])
    def delivery(self, request, pk=None):
        service.delivery(actor=request.user, schedule=self.get_object(), **validated(forms.DeliveryInput, request))
        return Response(status=204)


class MyInterviewViewSet(TenantScopedMixin, PrivateResponses, mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = InterviewSchedule.objects.none()
    serializer_class = forms.PanelSchedule

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        params = self.request.query_params if self.action == "list" else {}
        return selectors.schedules(params, panel_user=self.request.user)

    @extend_schema(request=forms.FeedbackSerializer, responses=forms.FeedbackSerializer)
    @action(detail=True, methods=["post"])
    def feedback(self, request, pk=None):
        item = service.submit_feedback(
            actor=request.user, schedule=self.get_object(), data=validated(forms.FeedbackSerializer, request)
        )
        return Response(forms.FeedbackSerializer(item).data)
