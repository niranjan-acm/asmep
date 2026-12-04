import logging

from django.db import connection, transaction
from django.utils import timezone

from kernel.events.models import OutboxEvent
from kernel.events.registry import get_handlers
from kernel.tenancy.context import tenant_context

logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 5


def dispatch_pending(batch_size: int = 100) -> int:
    """Deliver unprocessed events to subscribers. Safe to run from several workers."""
    done = 0
    with transaction.atomic():
        qs = OutboxEvent.objects.filter(processed_at__isnull=True, attempts__lt=MAX_ATTEMPTS)
        if connection.features.has_select_for_update_skip_locked:
            qs = qs.select_for_update(skip_locked=True)
        for event in list(qs.order_by("created_at")[:batch_size]):
            try:
                with transaction.atomic(), tenant_context(event.tenant_id):
                    for handler in get_handlers(event.event_type):
                        handler(event.payload)
                event.processed_at = timezone.now()
                done += 1
            except Exception as exc:  # noqa: BLE001
                logger.exception("Outbox handler failed for %s", event.event_type)
                event.attempts += 1
                event.last_error = str(exc)[:2000]
            event.save(update_fields=["processed_at", "attempts", "last_error", "updated_at"])
    return done
