from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from kernel.common.api import TenantScopedMixin
from modules.hrms.api.v1.serializers import ctc as forms
from modules.hrms.models import CTCConfiguration, CTCProposal
from modules.hrms.selectors import ctc_selectors as selectors
from modules.hrms.services import ctc_service as service

from .interview import PrivateResponses


def validated(form, data):
    serializer = form(data=data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


class CTCConfigurationViewSet(TenantScopedMixin, PrivateResponses, viewsets.GenericViewSet):
    queryset = CTCConfiguration.objects.none()
    serializer_class = forms.ConfigurationSerializer
    pagination_class = None
    lookup_value_regex = "[0-9a-fA-F-]{36}"

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.queryset
        return selectors.configurations(self.request.user)

    @extend_schema(responses=forms.CTCSetupSerializer)
    def list(self, request):
        return Response(
            {
                "companies": list(selectors.companies(request.user).values("id", "name")),
                "locations": list(selectors.locations(request.user).values("id", "name", "company")),
                "versions": self.get_serializer(self.get_queryset(), many=True).data,
            }
        )

    @extend_schema(request=forms.ConfigurationInput)
    def create(self, request):
        config = service.create_configuration(actor=request.user, **validated(forms.ConfigurationInput, request.data))
        return Response(self.get_serializer(config).data, status=201)

    def _change(self, request, activate):
        config = service.change_status(actor=request.user, configuration_id=self.get_object().pk, activate=activate)
        return Response(self.get_serializer(config).data)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        return self._change(request, True)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        return self._change(request, False)


class CTCProposalViewSet(TenantScopedMixin, PrivateResponses, viewsets.GenericViewSet):
    queryset = CTCProposal.objects.none()
    serializer_class = forms.ProposalSerializer
    pagination_class = None

    @extend_schema(parameters=[forms.ApplicationInput], responses=forms.CTCWorkspaceSerializer)
    def list(self, request):
        params = validated(forms.ApplicationInput, request.query_params)
        app = selectors.application(request.user, params["application"])
        config = selectors.effective(app.job.company_id)
        return Response(
            {
                **selectors.baseline(app),
                "version": config.version if config else None,
                "automatic_pt": bool(config and config.professional_tax_slabs.filter(is_deleted=False).exists()),
                "history": self.get_serializer(selectors.history(app), many=True).data,
            }
        )

    @extend_schema(request=forms.PreviewInput, responses=forms.CTCSnapshotSerializer)
    @action(detail=False, methods=["post"])
    def preview(self, request):
        return Response(service.preview(actor=request.user, **validated(forms.PreviewInput, request.data)))

    @extend_schema(request=forms.SaveInput)
    def create(self, request):
        item = service.save_proposal(actor=request.user, **validated(forms.SaveInput, request.data))
        return Response(self.get_serializer(item).data, status=201)

    @extend_schema(request=forms.FinalizeInput)
    @action(detail=False, methods=["post"])
    def finalize(self, request):
        item = service.finalize(actor=request.user, **validated(forms.FinalizeInput, request.data))
        return Response(self.get_serializer(item).data)
