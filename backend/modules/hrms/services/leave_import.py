from decimal import Decimal, InvalidOperation
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from django.db import transaction
from openpyxl import load_workbook

from kernel.common.exceptions import DomainError
from modules.hrms.models import Employee, LeaveType
from modules.hrms.services.leave_adjustment import adjust
from modules.hrms.services.leave_policy import require_hr


@transaction.atomic
def import_sheet(*, actor, company, day, upload):
    require_hr(actor)
    if upload.size > 2000000 or not upload.name.lower().endswith(".xlsx"):
        raise DomainError("Use XLSX up to 2 MB.")
    data = upload.read()
    try:
        with ZipFile(BytesIO(data)) as archive:
            if sum(i.file_size for i in archive.infolist()) > 12000000:
                raise DomainError("Workbook too large.")
        book = load_workbook(BytesIO(data), read_only=True, keep_links=False)
        try:
            book.active.reset_dimensions()
            rows = book.active.iter_rows(values_only=True, max_col=5)
            if next(rows, None) != ("employee_code", "leave_code", "days", "reference", "reason"):
                raise DomainError("Check opening balance headers.")
            count = 0
            for index, (code, kind, value, ref, reason) in enumerate(rows, 2):
                if index > 1001 or not all((code, kind, ref, reason)) or len(str(ref)) > 64:
                    raise DomainError(f"Check row {index}. Limit 1000 rows.")
                employee = Employee.objects.filter(
                    company=company, employee_code=code, is_deleted=False, profile_status="active"
                ).first()
                leave_type = LeaveType.objects.filter(code=kind, is_active=True).first()
                amount = Decimal(str(value))
                if not employee or not leave_type or not amount.is_finite() or not 0 < amount <= 9999:
                    raise DomainError(f"Invalid row {index}.")
                adjust(
                    actor=actor,
                    employee=employee,
                    leave_type=leave_type,
                    day=day,
                    days=amount,
                    reference=str(ref),
                    reason=str(reason),
                    kind="import",
                )
                count += 1
            if not count:
                raise DomainError("No allocation rows.")
            return count
        finally:
            book.close()
    except (BadZipFile, InvalidOperation, ValueError, KeyError, OSError, SyntaxError, TypeError, AttributeError) as exc:
        raise DomainError("Invalid opening balance workbook.") from exc
