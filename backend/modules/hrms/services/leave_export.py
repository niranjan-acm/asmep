from datetime import date, datetime
from io import BytesIO

from docx import Document
from docx.shared import Pt
from openpyxl import Workbook

from kernel.common.exceptions import DomainError
from modules.hrms.services.offer_document import pdf


def display_value(value):
    if isinstance(value, datetime):
        return value.strftime("%d-%m-%Y %H:%M")
    if isinstance(value, date):
        return value.strftime("%d-%m-%Y")
    if isinstance(value, str) and len(value) == 10 and value[4] == "-":
        try:
            return date.fromisoformat(value).strftime("%d-%m-%Y")
        except ValueError:
            return value
    return value


def render(rows, format_name):
    if not rows:
        raise DomainError("No records match this report.")
    output = BytesIO()
    fields = list(rows[0])
    if format_name == "pdf":
        doc = Document()
        doc.styles["Normal"].font.name = "Arial"
        doc.styles["Normal"].font.size = Pt(10)
        doc.add_heading("Leave report", level=1)
        for row in rows:
            labels = (f"{key.replace('_', ' ').title()} {display_value(row[key])}" for key in fields)
            doc.add_paragraph("   |   ".join(labels))
        doc.save(output)
        return pdf(output.getvalue())
    book = Workbook()
    sheet = book.active
    sheet.title = "Leave"
    sheet.append(fields)
    for index, row in enumerate(rows, 2):
        for column, key in enumerate(fields, 1):
            cell = sheet.cell(index, column, display_value(row[key]))
            if cell.data_type == "f":
                cell.data_type = "s"
    sheet.freeze_panes = "A2"
    book.save(output)
    return output.getvalue()
