from django.db import models

from kernel.common.models import BaseModel


class OutboxEvent(BaseModel):
    event_type = models.CharField(max_length=150, db_index=True)
    payload = models.JSONField(default=dict)
    tenant_id = models.UUIDField(null=True, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True, db_index=True)
    attempts = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True)

    class Meta:
        ordering = ["created_at"]
