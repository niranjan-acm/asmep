from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers.onboarding_review import JoiningCommand
from modules.hrms.selectors.onboarding_review import queue
from modules.hrms.services import onboarding_review as service

from .interview import PrivateResponses


def command(request, **scope):
    serializer = JoiningCommand(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = service.execute(serializer.validated_data, **scope)
    if isinstance(result, tuple):
        ext, raw = result
        response = HttpResponse(raw, content_type="application/pdf" if ext == "pdf" else "application/octet-stream")
        response["Content-Disposition"] = f'attachment; filename="joining.{ext}"'
        response["X-Content-Type-Options"] = "nosniff"
        return response
    return Response(result)


class JoiningViewSet(TenantScopedMixin, PrivateResponses, viewsets.ViewSet):
    parser_classes = [JSONParser, MultiPartParser]

    @extend_schema(operation_id="v1_hrms_joining_list", responses=OpenApiTypes.OBJECT)
    def list(self, request, menu):
        return Response(queue(request.user, menu))

    @extend_schema(operation_id="v1_hrms_joining_retrieve", responses=OpenApiTypes.OBJECT)
    def retrieve(self, request, menu, pk):
        return Response(service.detail(service.hr_case(request.user, menu, pk), menu, request.user))

    @extend_schema(request=JoiningCommand, responses=OpenApiTypes.OBJECT)
    def update(self, request, menu, pk):
        return command(request, actor=request.user, menu=menu, pk=pk)
