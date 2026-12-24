"""Tenant-owned import registration and pre-confirmation lifecycle."""

from hashlib import sha256
from uuid import UUID, uuid4

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError
from kernel.rbac.policy import Policy
from modules.hrms.access import is_hr
from modules.hrms.models.employee_import import EmployeeImportBatch, EmployeeImportRow
from modules.hrms.selectors.employee_import_selectors import (
    _authorized_company,
    locked_import_targets,
    locked_preview_rows,
    owned_import_batch,
)
from modules.hrms.services.employee_import_parser import MAX_UPLOAD, ImportFileError
from modules.hrms.services.employee_import_preview import preview_employee_import
from modules.hrms.services.employee_import_structure import validate_employee_import_structure
from modules.hrms.services.employee_import_template import TEMPLATE_VERSION

Mode = EmployeeImportBatch.Mode
Status = EmployeeImportBatch.Status


def _check_mode(actor: object, mode: str) -> None:
    if mode not in Mode.values:
        raise DomainError("Unsupported employee import mode.")
    grant = getattr(actor, "active_assignment", None)
    if grant is None:
        if mode in (Mode.UPDATE, Mode.UPSERT) and not is_hr(actor):
            raise PermissionDenied
        return
    policy = Policy(grant)
    rights = ["view", "add"]
    if mode in (Mode.UPDATE, Mode.UPSERT):
        rights.append("edit")
    if not all(policy.permits("HRMS", "employee-master", right) for right in rights):
        raise PermissionDenied


def _digest(content: bytes) -> str:
    if not content or len(content) > MAX_UPLOAD:
        raise DomainError("Supply a non-empty workbook up to 5 MiB.")
    return sha256(content).hexdigest()


def _audit(batch: EmployeeImportBatch, actor: object) -> None:
    record_audit(
        actor=actor,
        action="import_batch",
        entity_type="hrms.EmployeeImportBatch",
        entity_id=batch.pk,
        changes={"status": str(batch.status), "mode": str(batch.import_mode)},
    )


@transaction.atomic
def register_import_batch(
    *, actor: object, company_id: UUID, mode: str, idempotency_key: UUID, content: bytes
) -> tuple[EmployeeImportBatch, bool]:
    """The tenant's unique key arbitrates concurrent inserts. Never restart a replay."""
    company = _authorized_company(actor, company_id)
    _check_mode(actor, mode)
    if not isinstance(idempotency_key, UUID) or not idempotency_key.int:
        raise DomainError("A nonzero UUID idempotency key is required.")
    digest = _digest(content)
    batch, created = EmployeeImportBatch.objects.select_for_update().get_or_create(
        tenant_id=company.tenant_id,
        idempotency_key=idempotency_key,
        defaults={
            "company": company,
            "imported_by": actor,
            "import_mode": mode,
            "file_digest": digest,
            "template_version": TEMPLATE_VERSION,
            "batch_number": f"EMP-{uuid4().hex}",
        },
    )
    if (
        batch.imported_by_id != actor.pk
        or batch.company_id != company.pk
        or batch.import_mode != mode
        or batch.file_digest != digest
        or batch.template_version != TEMPLATE_VERSION
    ):
        raise DomainError("Idempotency key is unavailable for this request.")
    if created:
        _audit(batch, actor)
    return batch, created


def _transition(batch: EmployeeImportBatch, actor: object, status: Status) -> None:
    batch.status = status
    batch.save(
        update_fields=[
            "status",
            "total_rows",
            "valid_rows",
            "error_rows",
            "warning_rows",
            "completed_at",
            "updated_at",
        ]
    )
    _audit(batch, actor)


def _snapshot(*, batch: EmployeeImportBatch, filename: str, content: bytes, preview: dict) -> list[EmployeeImportRow]:
    """Resolve identifiers internally without exposing employee codes in the public preview."""
    source = validate_employee_import_structure(filename=filename, content=content)
    codes = {row.row_number: str(row.values["Employee Code"]).strip() for row in source}
    targets = locked_import_targets(batch=batch, codes=set(codes.values()))
    actions = {item["row_number"]: item["action"] for item in preview["rows"]}
    if not codes or codes.keys() != actions.keys() or len(codes) != batch.total_rows:
        raise DomainError("Preview rows changed. Start a new batch.")
    rows = []
    for number, code in codes.items():
        target = targets.get(code)
        expected = "update" if target else "create"
        if actions[number] != expected or (target and target.company_id != batch.company_id):
            raise DomainError("Employee targets changed. Start a new batch.")
        if target and target.profile_status in ("submitted", "approved"):
            raise DomainError("Return submitted or approved profiles before importing updates.")
        if target and target.updated_at > batch.updated_at:
            raise DomainError("Employee data changed. Start a new batch.")
        rows.append(
            EmployeeImportRow(
                tenant_id=batch.tenant_id,
                batch=batch,
                sheet_name="Employee Master",
                row_number=number,
                employee_id=target.pk if target else None,
                action=expected,
                status=EmployeeImportRow.Status.VALID,
            )
        )
    return rows


@transaction.atomic
def validate_import_batch(
    *, actor: object, company_id: UUID, batch_id: UUID, filename: str, content: bytes
) -> EmployeeImportBatch:
    """Store aggregate counts and sanitized row identities for confirmable previews."""
    batch = owned_import_batch(actor=actor, company_id=company_id, batch_id=batch_id, for_update=True)
    _check_mode(actor, batch.import_mode)
    if batch.file_digest != _digest(content) or batch.template_version != TEMPLATE_VERSION:
        raise DomainError("Workbook or template version changed. Start a new batch.")
    if batch.status != Status.UPLOADED:
        raise DomainError("This batch is no longer awaiting validation.")
    _transition(batch, actor, Status.VALIDATING)
    try:
        preview = preview_employee_import(
            actor=actor,
            company_id=company_id,
            mode=batch.import_mode,
            filename=filename,
            content=content,
        )
    except ImportFileError:
        _transition(batch, actor, Status.INVALID)
        return batch

    return _store_preview(batch=batch, actor=actor, preview=preview, filename=filename, content=content)


def _store_preview(
    *, batch: EmployeeImportBatch, actor: object, preview: dict, filename: str, content: bytes
) -> EmployeeImportBatch:
    summary = preview["summary"]
    batch.total_rows = summary["total_rows"]
    batch.valid_rows = summary["valid_rows"]
    batch.error_rows = summary["invalid_rows"]
    batch.warning_rows = len({warning["row_number"] for warning in preview["warnings"]})
    if batch.error_rows:
        status = Status.INVALID
    elif batch.import_mode == Mode.VALIDATE:
        status = Status.COMPLETED
        batch.completed_at = timezone.now()
    elif preview["can_confirm"]:
        rows = _snapshot(batch=batch, filename=filename, content=content, preview=preview)
        EmployeeImportRow.objects.bulk_create(rows)
        record_audit(
            actor=actor,
            action="import_preview_rows",
            entity_type="hrms.EmployeeImportBatch",
            entity_id=batch.pk,
            changes={"row_count": len(rows)},
        )
        status = Status.READY
    else:
        status = Status.INVALID
    _transition(batch, actor, status)
    return batch


@transaction.atomic
def register_import_preview(
    *,
    actor: object,
    company_id: UUID,
    mode: str,
    idempotency_key: UUID,
    filename: str,
    content: bytes,
) -> dict:
    """Persist exactly the preview returned to the uploader. Never reopen terminal batches."""
    batch, created = register_import_batch(
        actor=actor,
        company_id=company_id,
        mode=mode,
        idempotency_key=idempotency_key,
        content=content,
    )
    if not created and batch.status != Status.READY:
        raise DomainError("This preview key has already been used. Start a new preview.")
    if created:
        _transition(batch, actor, Status.VALIDATING)
    preview = preview_employee_import(actor=actor, company_id=company_id, mode=mode, filename=filename, content=content)
    if created:
        _store_preview(batch=batch, actor=actor, preview=preview, filename=filename, content=content)
    else:
        if not preview["can_confirm"]:
            raise DomainError("Preview changed. Start a new batch.")
        saved = locked_preview_rows(batch=batch)
        fresh = _snapshot(batch=batch, filename=filename, content=content, preview=preview)
        if [(r.row_number, r.action, r.employee_id) for r in saved] != [
            (r.row_number, r.action, r.employee_id) for r in fresh
        ]:
            raise DomainError("Preview changed. Start a new batch.")
    return {
        **preview,
        "batch_id": batch.pk,
        "batch_number": batch.batch_number,
        "batch_status": batch.status,
    }


@transaction.atomic
def cancel_import_batch(*, actor: object, company_id: UUID, batch_id: UUID) -> EmployeeImportBatch:
    batch = owned_import_batch(actor=actor, company_id=company_id, batch_id=batch_id, for_update=True)
    _check_mode(actor, batch.import_mode)
    if batch.status == Status.CANCELLED:
        return batch
    if batch.status not in (Status.UPLOADED, Status.READY):
        raise DomainError("This batch cannot be cancelled.")
    _transition(batch, actor, Status.CANCELLED)
    return batch
