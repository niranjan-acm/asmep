from django.db import models

from kernel.common.models import BaseModel


class AuditLog(BaseModel):
    """Append-only trail of state changes. Never update or delete rows."""

    tenant_id = models.UUIDField(null=True, blank=True, db_index=True)
    actor_id = models.UUIDField(null=True, blank=True)
    action = models.CharField(max_length=100)
    entity_type = models.CharField(max_length=100)
    entity_id = models.CharField(max_length=64)
    changes = models.JSONField(default=dict, blank=True)

    class Meta:
        indexes = [models.Index(fields=["entity_type", "entity_id"])]
