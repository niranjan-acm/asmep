from kernel.common.exceptions import DomainError
from modules.hrms.models import LeaveAttachment
from modules.hrms.services.employee_records import cipher
from modules.hrms.services.leave_policy import audit


def store(*, actor, request, upload):
    if upload.size > 5 * 1024 * 1024:
        raise DomainError("Evidence must be at most 5 MB.")
    raw = upload.read()
    if not raw.startswith(b"%PDF-") or b"%%EOF" not in raw[-1024:]:
        raise DomainError("Upload a PDF document.")
    item = LeaveAttachment.objects.create(request=request, content=cipher().encrypt(raw), mime="application/pdf")
    audit(item, actor, "upload")


def read(*, actor, request) -> bytes:
    item = LeaveAttachment.objects.filter(request=request).first()
    if not item:
        raise DomainError("No evidence attached.")
    audit(item, actor, "download")
    return cipher().decrypt(bytes(item.content))
