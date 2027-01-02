import hashlib
import secrets
from datetime import date, datetime, timedelta
from uuid import UUID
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
from modules.hrms.services.attendance_calculation import calculate, validate_times
from modules.hrms.services.attendance_period import ensure_open
from modules.hrms.services.attendance_policy import policy_for, today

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


@transaction.atomic
def recompute_day(employee: Employee, day: date) -> Attendance | None:
    """Pair company-local punches chronologically."""
    ensure_open(employee, day)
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
    row, _ = Attendance.objects.update_or_create(
        employee=employee,
        date=day,
        defaults={
            **calculate(employee, day, [p.punched_at for p in punches]),
            "source": Attendance.Source.PUNCH,
        },
    )
    record_audit(action="calculate", entity_type="hrms.Attendance", entity_id=row.pk)
    return row


@transaction.atomic
def record_punches(*, entries: list[tuple[Employee, datetime]], source: str, device=None, actor=None) -> dict:
    created = duplicates = 0
    touched: set[tuple[Employee, date]] = set()
    for employee, punched_at in sorted(entries, key=lambda item: (item[0].company_id, item[0].pk, item[1])):
        if employee.profile_status != "active" or employee.is_deleted or punched_at > timezone.now():
            raise DomainError("Use an active employee and a past punch.")
        punch, was_created = AttendancePunch.objects.get_or_create(
            employee=employee, punched_at=punched_at, defaults={"device": device, "source": source}
        )
        if was_created:
            record_audit(action="punch", entity_type="hrms.AttendancePunch", entity_id=punch.pk, actor=actor)
            created += 1
            touched.add((employee, punched_at.astimezone(_tz(employee)).date()))
        else:
            duplicates += 1
    for employee, day in sorted(touched, key=lambda item: (item[0].company_id, item[0].pk, item[1])):
        recompute_day(employee, day)
    return {"created": created, "duplicates": duplicates}


@transaction.atomic
def web_punch(*, employee: Employee) -> Attendance:
    now = timezone.now()
    ensure_open(employee, now.astimezone(_tz(employee)).date())
    if employee.status not in ("active", "on_notice", "probation"):
        raise DomainError("Web punches require active employment.")
    if AttendancePunch.objects.filter(employee=employee, punched_at__gt=now - timedelta(seconds=15)).exists():
        raise DomainError("Punch already received. Wait 15 seconds.")
    record_punches(entries=[(employee, now)], source=AttendancePunch.Source.WEB, actor=employee.user)
    return Attendance.objects.get(employee=employee, date=now.astimezone(_tz(employee)).date())


# ---------------- biometric devices ----------------
def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


@transaction.atomic
def register_device(
    *, actor, name: str, serial_number: str = "", location: Location | None = None, is_active: bool = True
):
    """Returns (device, plaintext_key). The key is shown ONCE and only its hash is stored."""
    key = f"{actor.tenant_id}.{secrets.token_urlsafe(32)}"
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


def authenticate_device(key: str, tenant: str = "") -> BiometricDevice | None:
    """Legacy keys require a tenant hint. The digest must match within that tenant."""
    try:
        tenant_id = UUID(key.split(".", 1)[0] if "." in key else tenant)
    except ValueError:
        return None
    with tenant_context(tenant_id):
        return BiometricDevice.objects.filter(key_hash=_hash(key), is_active=True, tenant__is_active=True).first()


@transaction.atomic
def ingest_device_punches(*, device: BiometricDevice, rows: list[dict]) -> dict:
    """rows: [{"employee_code": "E001", "timestamp": <aware datetime>}, ...]"""
    with tenant_context(device.tenant_id):
        device = BiometricDevice.objects.select_for_update().filter(pk=device.pk, is_active=True).first()
        if device is None:
            raise PermissionDeniedError("Inactive device.")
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
            if (
                emp is None
                or emp.profile_status != "active"
                or emp.status not in ("active", "on_notice", "probation")
                or (device.location_id and device.location_id != emp.location_id)
            ):
                rejected.append(r["employee_code"])
            else:
                entries.append((emp, r["timestamp"]))
        result = record_punches(entries=entries, source=AttendancePunch.Source.BIOMETRIC, device=device)
        BiometricDevice.objects.filter(pk=device.pk).update(last_seen_at=timezone.now())
        record_audit(action="ingest", entity_type="hrms.BiometricDevice", entity_id=device.pk, changes=result)
    return {**result, "rejected_codes": sorted(set(rejected))}


# ---------------- regularization ----------------
@transaction.atomic
def request_regularization(
    *, actor, employee: Employee, day: date, check_in: datetime, check_out: datetime, reason: str
) -> AttendanceRegularization:
    if not can_act_for(actor, employee):
        raise PermissionDeniedError("You can only request regularization for yourself.")
    if not reason.strip():
        raise DomainError("Give a correction reason.")
    ensure_open(employee, day)
    validate_times(employee, day, check_in, check_out)
    policy = policy_for(employee, day)
    if policy and (today(employee.company) - day).days > policy.window:
        raise DomainError("The correction window has closed.")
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
def manage(*, actor, company, op: str, payload: dict) -> dict:
    from modules.hrms.access import is_hr
    from modules.hrms.services.attendance_calculation import manual
    from modules.hrms.services.attendance_import import import_punches
    from modules.hrms.services.attendance_period import change_period, overtime
    from modules.hrms.services.attendance_policy import activate

    if not is_hr(actor) or company.tenant_id != actor.tenant_id or not company.is_active:
        raise PermissionDeniedError("Active company HR access required.")
    employee = payload.get("employee")
    if employee and (employee.company_id != company.pk or employee.is_deleted or employee.profile_status != "active"):
        raise DomainError("Select an active employee of this company.")
    if employee and employee.tenant_id != actor.tenant_id:
        raise PermissionDeniedError("Invalid employee scope.")
    if op == "policy":
        activate(actor=actor, company=company, **payload)
    elif op == "period":
        change_period(actor=actor, company=company, **payload)
    elif op == "manual":
        if employee.user_id == actor.pk:
            raise DomainError("Request a correction for your own attendance.")
        for field in ("start", "end"):
            payload[field] = datetime.combine(payload["day"], payload[field], _tz(employee))
        manual(actor=actor, **payload)
    elif op == "overtime":
        overtime(actor=actor, **payload)
    elif op == "import":
        return import_punches(actor=actor, company=company, **payload)
    else:
        raise DomainError("Unknown attendance operation.")
    return {"saved": True}


@transaction.atomic
def decide_regularization(
    *, actor, regularization: AttendanceRegularization, approve: bool, note: str = ""
) -> AttendanceRegularization:
    reg = (
        AttendanceRegularization.objects.select_for_update()
        .select_related("employee", "employee__company")
        .get(pk=regularization.pk)
    )
    if reg.status != AttendanceRegularization.Status.PENDING:
        raise DomainError(f"Only pending requests can be decided (this one is {reg.status}).")
    if not can_decide_for(actor, reg.employee, right="attendance.approve"):
        raise PermissionDeniedError("You are not allowed to decide this request.")

    ensure_open(reg.employee, reg.date)
    if (
        approve
        and Attendance.objects.filter(employee=reg.employee, date=reg.date, leave_request__isnull=False).exists()
    ):
        raise DomainError("Resolve leave before approving a correction.")
    reg.status = AttendanceRegularization.Status.APPROVED if approve else AttendanceRegularization.Status.REJECTED
    reg.reviewed_by, reg.reviewed_at, reg.review_note = actor, timezone.now(), note
    reg.save()
    if approve:
        row, _ = Attendance.objects.update_or_create(
            employee=reg.employee,
            date=reg.date,
            defaults={
                **calculate(reg.employee, reg.date, [reg.requested_check_in, reg.requested_check_out]),
                "source": Attendance.Source.MANUAL,
                "is_regularized": True,
                "leave_request": None,
                "notes": f"Regularized: {reg.reason}"[:255],
            },
        )
        record_audit(action="correct", entity_type="hrms.Attendance", entity_id=row.pk, actor=actor)
    record_audit(
        action="approve" if approve else "reject",
        entity_type="hrms.AttendanceRegularization",
        entity_id=reg.id,
        actor=actor,
        changes={"note": note},
    )
    return reg
