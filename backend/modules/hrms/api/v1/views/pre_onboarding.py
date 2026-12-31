from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers import pre_onboarding as schema
from modules.hrms.models import OnboardingCase
from modules.hrms.selectors import pre_onboarding as queries
from modules.hrms.services import pre_onboarding as service

from .interview import PrivateResponses
from .onboarding_invitation import InvitationActions


def validated(schema_class, data):
    serializer = schema_class(data=data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


class PreOnboardingViewSet(TenantScopedMixin, PrivateResponses, InvitationActions, viewsets.GenericViewSet):
    lookup_value_regex = "[0-9a-fA-F-]{36}"
    serializer_class = schema.CaseSummary
    queryset = OnboardingCase.objects.none()
    pagination_class = None

    @extend_schema(parameters=[schema.CasesQuery], responses=schema.CasePage)
    def list(self, request):
        return Response(queries.listing(request.user, **validated(schema.CasesQuery, request.query_params)))

    def retrieve(self, request, pk=None):
        return Response(queries.summary(get_object_or_404(queries.cases(request.user), pk=pk)))

    @extend_schema(responses=OpenApiTypes.OBJECT)
    @action(detail=True, methods=["get"])
    def salary(self, request, pk=None):
        case = get_object_or_404(queries.cases(request.user), pk=pk)
        return Response({key: case.proposal.snapshot[key] for key in ("annual", "monthly")})

    @extend_schema(parameters=[schema.Preview], responses=OpenApiTypes.OBJECT)
    @action(detail=False, methods=["get"])
    def preview(self, request):
        return Response(queries.preview(request.user, **validated(schema.Preview, request.query_params)))

    @extend_schema(request=schema.Start, responses={201: schema.CaseSummary})
    @action(detail=False, methods=["post"])
    def start(self, request):
        case = service.start(actor=request.user, **validated(schema.Start, request.data))
        return Response(queries.summary(case), status=201)

    @extend_schema(responses=schema.History(many=True))
    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        case = get_object_or_404(queries.cases(request.user), pk=pk)
        return Response(schema.History(case.events.order_by("created_at"), many=True).data)

    def _end(self, request, pk, status):
        case = service.end(actor=request.user, pk=pk, status=status, **validated(schema.Decision, request.data))
        return Response(queries.summary(case))

    @extend_schema(request=schema.Decision, responses=schema.CaseSummary)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._end(request, pk, "cancelled")

    @extend_schema(request=schema.Decision, responses=schema.CaseSummary)
    @action(detail=True, methods=["post"], url_path="no-show")
    def no_show(self, request, pk=None):
        return self._end(request, pk, "no_show")
