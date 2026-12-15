import hashlib
import secrets
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from kernel.audit.services import record_audit
from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.tenancy.context import tenant_context
from modules.hrms.access import can_act_for, can_decide_for
from modules.hrms.models import (
    Attendance,
    AttendancePunch,
    AttendanceRegularization,
    BiometricDevice,
    Employee,
    Location,
    Shift,
)

DEFAULT_FULL, DEFAULT_HALF = 480, 240


def _tz(employee: Employee) -> ZoneInfo:
    return ZoneInfo(employee.company.timezone)


def evaluate(shift: Shift | None, check_in: datetime, check_out: datetime | None, tz: ZoneInfo):
    """Return (status, work_minutes, is_late) for a day."""
    full = shift.full_day_minutes if shift else DEFAULT_FULL
    half = shift.half_day_minutes if shift else DEFAULT_HALF
    is_late = False
    if shift:
        local_in = check_in.astimezone(tz)
        limit = datetime.combine(local_in.date(), shift.start_time) + timedelta(minutes=shift.grace_minutes)
        is_late = local_in.replace(tzinfo=None) > limit
    if check_out is None:
        return Attendance.Status.INCOMPLETE, 0, is_late
    minutes = int((check_out - check_in).total_seconds() // 60)
    if minutes >= full:
        return Attendance.Status.PRESENT, minutes, is_late
    if minutes >= half:
        return Attendance.Status.HALF_DAY, minutes, is_late
    return Attendance.Status.ABSENT, minutes, is_late


def recompute_day(employee: Employee, day: date) -> Attendance | None:
    """Rebuild the attendance row of `day` from raw punches (first = in, last = out)."""
    existing = Attendance.objects.filter(employee=employee, date=day).first()
    if existing and (existing.is_regularized or existing.leave_request_id):
        return existing  # approved edits and leave days are never overwritten by punches
    tz = _tz(employee)
    start = datetime.combine(day, datetime.min.time(), tzinfo=tz)
    punches = list(
        AttendancePunch.objects.filter(
            employee=employee, punched_at__gte=start, punched_at__lt=start + timedelta(days=1)
        ).order_by("punched_at")
    )
    if not punches:
        return existing
    check_in = punches[0].punched_at
    check_out = punches[-1].punched_at if len(punches) > 1 else None
    status, minutes, is_late = evaluate(employee.shift, check_in, check_out, tz)
    row, _ = Attendance.objects.update_or_create(
        employee=employee,
        date=day,
        defaults={
            "check_in": check_in,
            "check_out": check_out,
            "work_minutes": minutes,
            "status": status,
            "is_late": is_late,
            "source": Attendance.Source.PUNCH,
        },
    )
    return row


@transaction.atomic
def record_punches(*, entries: list[tuple[Employee, datetime]], source: str, device=None) -> dict:
    created = duplicates = 0
    touched: set[tuple[Employee, date]] = set()
    for employee, punched_at in entries:
        _, was_created = AttendancePunch.objects.get_or_create(
            employee=employee, punched_at=punched_at, defaults={"device": device, "source": source}
        )
        if was_created:
            created += 1
            touched.add((employee, punched_at.astimezone(_tz(employee)).date()))
        else:
            duplicates += 1
    for employee, day in touched:
        recompute_day(employee, day)
    return {"created": created, "duplicates": duplicates}


def web_punch(*, employee: Employee) -> Attendance:
    now = timezone.now()
    record_punches(entries=[(employee, now)], source=AttendancePunch.Source.WEB)
    return Attendance.objects.get(employee=employee, date=now.astimezone(_tz(employee)).date())


# ---------------- biometric devices ----------------
def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


@transaction.atomic
def register_device(
    *, actor, name: str, serial_number: str = "", location: Location | None = None, is_active: bool = True
):
    """Returns (device, plaintext_key). The key is shown ONCE and only its hash is stored."""
    key = secrets.token_urlsafe(32)
    device = BiometricDevice.objects.create(
        name=name, serial_number=serial_number, location=location, is_active=is_active, key_hash=_hash(key)
    )
    record_audit(
        action="register",
        entity_type="hrms.BiometricDevice",
        entity_id=device.id,
        actor=actor,
        changes={"is_active": is_active},
    )
    return device, key


def authenticate_device(key: str) -> BiometricDevice | None:
    """Cross-tenant lookup by key hash (a device is not a user; it carries its tenant)."""
    return BiometricDevice.all_objects.filter(key_hash=_hash(key), is_active=True).first()


def ingest_device_punches(*, device: BiometricDevice, rows: list[dict]) -> dict:
    """rows: [{"employee_code": "E001", "timestamp": <aware datetime>}, ...]"""
    with tenant_context(device.tenant_id):
        codes = {r["employee_code"] for r in rows}
        employees = {
            e.employee_code: e
            for e in Employee.objects.select_related("company", "shift").filter(
                employee_code__in=codes, is_deleted=False
            )
        }
        entries, rejected = [], []
        for r in rows:
            emp = employees.get(r["employee_code"])
            if emp is None or emp.status in ("resigned", "terminated"):
                rejected.append(r["employee_code"])
            else:
                entries.append((emp, r["timestamp"]))
        result = record_punches(entries=entries, source=AttendancePunch.Source.BIOMETRIC, device=device)
        BiometricDevice.all_objects.filter(pk=device.pk).update(last_seen_at=timezone.now())
    return {**result, "rejected_codes": sorted(set(rejected))}


# ---------------- regularization ----------------
@transaction.atomic
def request_regularization(
    *, actor, employee: Employee, day: date, check_in: datetime, check_out: datetime, reason: str
) -> AttendanceRegularization:
    if not can_act_for(actor, employee):
        raise PermissionDeniedError("You can only request regularization for yourself.")
    if day > timezone.localdate():
        raise DomainError("You cannot regularize a future date.")
    if check_out <= check_in:
        raise DomainError("check_out must be after check_in.")
    if AttendanceRegularization.objects.filter(
        employee=employee, date=day, status=AttendanceRegularization.Status.PENDING
    ).exists():
        raise DomainError("A regularization for this date is already pending.")
    reg = AttendanceRegularization.objects.create(
        employee=employee,
        date=day,
        requested_check_in=check_in,
        requested_check_out=check_out,
        reason=reason,
    )
    record_audit(action="request", entity_type="hrms.AttendanceRegularization", entity_id=reg.id, actor=actor)
    return reg


@transaction.atomic
def decide_regularization(
    *, actor, regularization: AttendanceRegularization, approve: bool, note: str = ""
) -> AttendanceRegularization:
    reg = (
        AttendanceRegularization.objects.select_for_update()
        .select_related("employee", "employee__company", "employee__shift")
        .get(pk=regularization.pk)
    )
    if reg.status != AttendanceRegularization.Status.PENDING:
        raise DomainError(f"Only pending requests can be decided (this one is {reg.status}).")
    if not can_decide_for(actor, reg.employee, right="attendance.approve"):
        raise PermissionDeniedError("You are not allowed to decide this request.")

    reg.status = AttendanceRegularization.Status.APPROVED if approve else AttendanceRegularization.Status.REJECTED
    reg.reviewed_by, reg.reviewed_at, reg.review_note = actor, timezone.now(), note
    reg.save()
    if approve:
        status, minutes, is_late = evaluate(
            reg.employee.shift, reg.requested_check_in, reg.requested_check_out, _tz(reg.employee)
        )
        Attendance.objects.update_or_create(
            employee=reg.employee,
            date=reg.date,
            defaults={
                "check_in": reg.requested_check_in,
                "check_out": reg.requested_check_out,
                "work_minutes": minutes,
                "status": status,
                "is_late": is_late,
                "source": Attendance.Source.MANUAL,
                "is_regularized": True,
                "leave_request": None,
                "notes": f"Regularized: {reg.reason}"[:255],
            },
        )
    record_audit(
        action="approve" if approve else "reject",
        entity_type="hrms.AttendanceRegularization",
        entity_id=reg.id,
        actor=actor,
        changes={"note": note},
    )
    return reg
