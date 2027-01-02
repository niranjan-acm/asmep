from datetime import datetime
from io import BytesIO
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile, ZipFile
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone
from openpyxl import load_workbook

from kernel.common.exceptions import DomainError
from modules.hrms.models import Company, Employee
from modules.hrms.services.attendance_service import record_punches


def read_sheet(upload) -> list[tuple[str, datetime]]:
    if upload.size > 2_000_000 or not upload.name.lower().endswith(".xlsx"):
        raise DomainError("Use an XLSX file up to 2 MB.")
    raw = upload.read()
    try:
        with ZipFile(BytesIO(raw)) as archive:
            if sum(item.file_size for item in archive.infolist()) > 12_000_000:
                raise DomainError("Workbook too large.")
        book = load_workbook(BytesIO(raw), read_only=True, keep_links=False)
        try:
            sheet = book.active
            sheet.reset_dimensions()
            rows = sheet.iter_rows(values_only=True, max_col=3)
            if next(rows, None) != ("employee_code", "timestamp", None):
                raise DomainError("Expected employee_code and timestamp columns.")
            entries = []
            for number, (code, stamp, extra) in enumerate(rows, 2):
                if number > 5001:
                    raise DomainError("Limit each batch to 5,000 punches.")
                if code is None and stamp is None and extra is None:
                    continue
                if not isinstance(code, str) or not code.strip() or extra is not None:
                    raise DomainError(f"Check the employee code and columns on row {number}.")
                if isinstance(stamp, str):
                    try:
                        if len(stamp) < 16:
                            raise ValueError
                        stamp = datetime.fromisoformat(stamp)
                    except ValueError as exc:
                        raise DomainError(f"Invalid timestamp on row {number}.") from exc
                if not isinstance(stamp, datetime):
                    raise DomainError(f"Enter a timestamp on row {number}.")
                entries.append((code.strip(), stamp))
            if not entries:
                raise DomainError("Add at least one punch.")
            return entries
        finally:
            book.close()
    except (BadZipFile, ValueError, KeyError, OSError, TypeError, ParseError, AttributeError) as exc:
        raise DomainError("Invalid XLSX workbook.") from exc


@transaction.atomic
def import_punches(*, actor, company: Company, upload) -> dict:
    rows = read_sheet(upload)
    employees = {
        emp.employee_code: emp
        for emp in Employee.objects.filter(
            company=company,
            is_deleted=False,
            employee_code__in={code for code, _ in rows},
            status__in=["active", "probation", "on_notice"],
        ).select_related("company", "shift")
    }
    entries = []
    for code, stamp in rows:
        if code not in employees:
            raise DomainError(f"Unknown or inactive employee {code}.")
        if timezone.is_naive(stamp):
            stamp = stamp.replace(tzinfo=ZoneInfo(company.timezone))
        entries.append((employees[code], stamp))
    return record_punches(entries=entries, source="import", actor=actor)
