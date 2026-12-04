from kernel.audit.models import AuditLog
from kernel.tenancy.context import get_current_tenant_id


def record_audit(*, action: str, entity_type: str, entity_id, actor=None, changes: dict | None = None):
    return AuditLog.objects.create(
        tenant_id=get_current_tenant_id(),
        actor_id=getattr(actor, "id", None),
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        changes=changes or {},
    )
