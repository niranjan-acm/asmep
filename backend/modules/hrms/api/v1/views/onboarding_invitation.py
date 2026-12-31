from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework.decorators import action
from rest_framework.response import Response

from modules.hrms.api.v1.serializers.onboarding_invitation import InvitationCommand
from modules.hrms.selectors import onboarding_invitation as query
from modules.hrms.services import onboarding_invitation as invitations


class InvitationActions:
    @extend_schema(responses=OpenApiTypes.OBJECT)
    @action(detail=True, methods=["get"])
    def invitation(self, request, pk=None):
        return Response(query.details(actor=request.user, pk=pk))

    @extend_schema(request=InvitationCommand, responses=OpenApiTypes.OBJECT)
    @action(detail=True, methods=["post"], url_path="manage-invitation")
    def manage_invitation(self, request, pk=None):
        form = InvitationCommand(data=request.data)
        form.is_valid(raise_exception=True)
        return Response(invitations.manage(actor=request.user, pk=pk, **form.validated_data))
