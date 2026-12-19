from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.response import Response

from kernel.audit.models import AuditLog
from kernel.rbac.permissions import IsHROrAdmin


class MasterEvent(serializers.Serializer):
    created_at = serializers.DateTimeField()
    actor = serializers.CharField()
    action = serializers.CharField()
    fields = serializers.ListField(child=serializers.CharField())


def master_events(obj):
    logs = list(
        AuditLog.objects.filter(tenant_id=obj.tenant_id, entity_type=obj._meta.label, entity_id=str(obj.pk)).order_by(
            "-created_at", "-id"
        )
    )
    actors = dict(
        get_user_model()
        .objects.filter(tenant_id=obj.tenant_id, id__in=[entry.actor_id for entry in logs])
        .values_list("id", "username")
    )
    return [
        dict(
            created_at=entry.created_at,
            actor=actors.get(entry.actor_id, "System"),
            action=entry.action,
            fields=entry.changes.get("fields", sorted(entry.changes)) if isinstance(entry.changes, dict) else [],
        )
        for entry in logs
    ]


class MasterHistory:
    @extend_schema(responses=MasterEvent(many=True))
    @action(detail=True, methods=["get"], pagination_class=None)
    def history(self, request, pk=None):
        if not IsHROrAdmin().has_permission(request, self):
            self.permission_denied(request)
        return Response(MasterEvent(master_events(self.get_object()), many=True).data)
