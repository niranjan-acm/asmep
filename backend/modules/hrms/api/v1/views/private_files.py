from django.http import FileResponse
from rest_framework.exceptions import NotFound

from kernel.audit.services import record_audit


def private_file(request, instance, field, action: str) -> FileResponse:
    if not field:
        raise NotFound()
    try:
        handle = field.open("rb")
    except FileNotFoundError as exc:
        raise NotFound() from exc
    record_audit(actor=request.user, action=action, entity_type=instance._meta.label, entity_id=instance.pk)
    return FileResponse(
        handle,
        as_attachment=True,
        content_type="application/octet-stream",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )
