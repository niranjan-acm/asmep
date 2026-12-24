"""Build a blank employee workbook from authorized master labels supplied by the caller."""

from collections.abc import Mapping, Sequence
from io import BytesIO
from uuid import UUID

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet

TEMPLATE_VERSION = "1.0"
ENTRY_ROWS = 1000
MASTERS = (
    "Company",
    "Branch",
    "Department",
    "Designation",
    "Location",
    "Grade",
    "Employment Type",
    "Employee Status",
    "Shift",
)
HEADERS = (
    "Employee Code",
    "First Name",
    "Middle Name",
    "Last Name",
    "Joining Date",
    *MASTERS,
    "Reporting Manager Code",
)
REQUIRED = {"Employee Code", "First Name", "Last Name", "Joining Date", "Company"}
HEADER_FILL = PatternFill("solid", fgColor="FF010073")
HEADER_FONT = Font(name="Arial", bold=True, color="FFFFFFFF")


def _header(sheet: Worksheet, labels: Sequence[str]) -> None:
    sheet.append(list(labels))
    sheet.freeze_panes = "A2"
    sheet.row_dimensions[1].height = 26
    for cell in sheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(vertical="center")
        sheet.column_dimensions[cell.column_letter].width = max(20, len(cell.value) + 6)


def _add_list(book: Workbook, master: Worksheet, entries: Worksheet, label: str, values: Sequence[str]) -> None:
    if isinstance(values, str):
        raise TypeError("Supply a list of labels for each master.")
    if not values:
        return
    index = MASTERS.index(label) + 1
    column = get_column_letter(index)
    for row, value in enumerate(values, start=2):
        if not isinstance(value, str) or not value.strip() or len(value) > 32767:
            raise ValueError(f"Invalid reference label for {label}.")
        cell = master.cell(row, index, value)
        # Master labels are literal text, including labels starting with '='.
        cell.data_type = "s"
        cell.number_format = "@"
    name = "List_" + label.replace(" ", "_")
    target = f"'Master Data'!${column}$2:${column}${len(values) + 1}"
    book.defined_names.add(DefinedName(name, attr_text=target))
    rule = DataValidation(
        type="list",
        formula1=f"={name}",
        allow_blank=label not in REQUIRED,
        showErrorMessage=True,
        errorStyle="stop",
        error="Choose a value from the list.",
    )
    entries.add_data_validation(rule)
    field = get_column_letter(HEADERS.index(label) + 1)
    rule.add(f"{field}2:{field}{ENTRY_ROWS + 1}")


def build_employee_import_template(master_data: Mapping[str, Sequence[str]]) -> bytes:
    """Return XLSX bytes without querying the database or writing a workbook to disk."""
    if set(master_data).difference(MASTERS):
        raise ValueError("Unknown master column.")
    book = Workbook()
    guide = book.active
    guide.title = "Instructions"
    entries = book.create_sheet("Employee Master")
    master = book.create_sheet("Master Data")
    _header(guide, ("ASMEP Employee Import", "Instructions"))
    guide.column_dimensions["A"].width = 30
    guide.column_dimensions["B"].width = 90
    guide.append(["Template version", TEMPLATE_VERSION])
    guide.append(["Rows", f"Enter one employee per row in the first {ENTRY_ROWS} input rows."])
    guide.append(["Required fields", "Complete every column marked with an asterisk (*)."])
    guide.append(["Employee codes", "Keep leading zeros. Use a unique employee code per tenant."])
    guide.append(["Joining date", "Enter an Excel date displayed as DD-MM-YYYY."])
    guide.append(["Master values", "Use the dropdowns. Ask HR about missing reference values."])
    guide.append(["Reference codes", "Keep the full dropdown label, including codes in brackets."])
    guide.append(["Reporting manager", "Enter the manager's employee code, including any zeros."])
    guide.append(["Workbook", "Keep sheet names, headings and reference values unchanged."])
    guide.append(["Privacy", "Do not include passwords, declarations or bank details."])
    _header(entries, [f"{key} *" if key in REQUIRED else key for key in HEADERS])
    _header(master, MASTERS)
    entries.auto_filter.ref = f"A1:{get_column_letter(len(HEADERS))}{ENTRY_ROWS + 1}"
    for key in ("Employee Code", "Reporting Manager Code", "Joining Date"):
        index = HEADERS.index(key) + 1
        fmt = "DD-MM-YYYY" if key == "Joining Date" else "@"
        for row in range(2, ENTRY_ROWS + 2):
            entries.cell(row, index).number_format = fmt
    for label in MASTERS:
        _add_list(book, master, entries, label, master_data.get(label, ()))
    output = BytesIO()
    book.save(output)
    return output.getvalue()


def build_company_employee_import_template(*, actor: object, company_id: UUID) -> bytes:
    """Resolve authorized references before generating the blank workbook."""
    from modules.hrms.selectors.employee_import_selectors import employee_import_masters

    masters = employee_import_masters(actor=actor, company_id=company_id)
    return build_employee_import_template(masters)
