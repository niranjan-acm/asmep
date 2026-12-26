from django.http import HttpResponse
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers import offer as forms
from modules.hrms.api.v1.serializers.ctc import ApplicationInput
from modules.hrms.models import OfferLetter
from modules.hrms.selectors import offer as selectors
from modules.hrms.services import offer_service as service

from .ctc import validated
from .interview import PrivateResponses


class OfferViewSet(TenantScopedMixin, PrivateResponses, viewsets.GenericViewSet):
    queryset = OfferLetter.objects.none()
    serializer_class = forms.Letter
    pagination_class = None
    lookup_value_regex = "[0-9a-fA-F-]{36}"

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return selectors.letters(self.request.user)

    @extend_schema(parameters=[forms.Filters], responses=OpenApiTypes.OBJECT)
    def list(self, request):
        count, items = selectors.page(request.user, **validated(forms.Filters, request.query_params))
        return Response(
            {
                "count": count,
                "email_enabled": service.email_enabled(),
                "results": forms.Letter(items, many=True, context=selectors.details(items)).data,
            }
        )

    @extend_schema(parameters=[ApplicationInput], responses=OpenApiTypes.OBJECT)
    @action(detail=False, methods=["get"])
    def setup(self, request):
        return Response(selectors.setup(request.user, **validated(ApplicationInput, request.query_params)))

    @extend_schema(request=forms.Draft, responses={201: forms.Letter})
    def create(self, request):
        item = service.draft(actor=request.user, **validated(forms.Draft, request.data))
        return Response(forms.Letter(item, context=selectors.details([item])).data, status=201)

    @extend_schema(request=forms.Decision, responses=forms.Letter)
    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        item = service.decide(actor=request.user, pk=self.get_object().pk, **validated(forms.Decision, request.data))
        return Response(forms.Letter(item, context=selectors.details([item])).data)

    @extend_schema(responses=OpenApiTypes.BINARY)
    @action(detail=True, methods=["get"], url_path="file/(?P<kind>pdf|docx|signed)")
    def file(self, request, pk=None, kind=None):
        item = self.get_object()
        mime = (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            if kind == "docx"
            else "application/pdf"
        )
        result = HttpResponse(service.document(item, kind), content_type=mime)
        ext = "docx" if kind == "docx" else "pdf"
        result["Content-Disposition"] = f'attachment; filename="offer-{item.id}-{kind}.{ext}"'
        result["X-Content-Type-Options"] = "nosniff"
        result["Cache-Control"] = "private, no-store"
        return result
