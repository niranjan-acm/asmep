"""Validate the employee template before interpreting any employee fields."""

from contextlib import closing
from dataclasses import dataclass

from openpyxl.workbook.workbook import Workbook

from modules.hrms.services.employee_import_parser import ImportFileError, parse_employee_import
from modules.hrms.services.employee_import_template import (
    ENTRY_ROWS,
    HEADERS,
    MASTERS,
    REQUIRED,
    TEMPLATE_VERSION,
)

SHEETS = {"Instructions", "Employee Master", "Master Data"}
EMPLOYEE_HEADER = tuple(f"{key} *" if key in REQUIRED else key for key in HEADERS)


@dataclass(frozen=True)
class EmployeeImportRowData:
    row_number: int
    values: dict[str, object]


def _blank(value: object) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _check_header(actual: tuple, expected: tuple[str, ...]) -> None:
    if actual[: len(expected)] != expected or any(not _blank(value) for value in actual[len(expected) :]):
        raise ImportFileError("TPL_003", "Restore the original template columns and order.")


def _read_rows(book: Workbook) -> list[EmployeeImportRowData]:
    if len(book.worksheets) != len(SHEETS) or {ws.title for ws in book.worksheets} != SHEETS:
        raise ImportFileError("TPL_002", "Use exactly the three original template sheets.")
    if len(book.sheetnames) != len(SHEETS):
        raise ImportFileError("TPL_002", "Unexpected sheet in the workbook.")

    # Read actual cells even if the workbook reports stale worksheet dimensions.
    for sheet in book.worksheets:
        sheet.reset_dimensions()
    guide = book["Instructions"].iter_rows(max_row=2, values_only=True)
    _check_header(next(guide, ()), ("ASMEP Employee Import", "Instructions"))
    if next(guide, ())[:2] != ("Template version", TEMPLATE_VERSION):
        raise ImportFileError("TPL_001", f"Use employee template version {TEMPLATE_VERSION}.")

    masters = book["Master Data"].iter_rows(max_row=1, values_only=True)
    _check_header(next(masters, ()), MASTERS)
    entries = book["Employee Master"].iter_rows(values_only=True)
    _check_header(next(entries, ()), EMPLOYEE_HEADER)
    rows = []
    for number, cells in enumerate(entries, start=2):
        if number > 1_048_576:
            raise ImportFileError("TPL_004", "Invalid Excel row number.")
        if all(_blank(value) for value in cells):
            continue
        if any(not _blank(value) for value in cells[len(HEADERS) :]):
            raise ImportFileError("TPL_003", f"Unexpected employee data in row {number}.")
        if len(rows) >= ENTRY_ROWS:
            raise ImportFileError("TPL_004", f"Upload at most {ENTRY_ROWS} employee rows.")
        values = {key: cells[i] if i < len(cells) else None for i, key in enumerate(HEADERS)}
        rows.append(EmployeeImportRowData(number, values))
    if not rows:
        raise ImportFileError("TPL_005", "Enter at least one employee row.")
    return rows


def validate_employee_import_structure(*, filename: str, content: bytes) -> list[EmployeeImportRowData]:
    """Return raw field values keyed by canonical headers, retaining worksheet row numbers."""
    with closing(parse_employee_import(filename=filename, content=content)) as book:
        try:
            return _read_rows(book)
        except ImportFileError:
            raise
        except (ValueError, TypeError, KeyError, IndexError, OverflowError):
            # Read-only workbooks decode cells lazily. Never expose cell contents.
            raise ImportFileError("FILE_003", "Cannot read worksheet data.") from None
