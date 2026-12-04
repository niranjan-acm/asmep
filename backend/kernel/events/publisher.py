from kernel.events.models import OutboxEvent
from kernel.tenancy.context import get_current_tenant_id


def publish(event_type: str, payload: dict, tenant_id=None) -> OutboxEvent:
    """Write the event in the caller's DB transaction (transactional outbox)."""
    return OutboxEvent.objects.create(
        event_type=event_type,
        payload=payload,
        tenant_id=tenant_id or get_current_tenant_id(),
    )
