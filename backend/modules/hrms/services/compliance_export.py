from datetime import date, datetime
from io import BytesIO

from openpyxl import Workbook

from modules.hrms.selectors.compliance_reports import report
from modules.hrms.services.compliance_document import file_result, render
from modules.hrms.services.compliance_master import audit, require


def literal(value):
    if isinstance(value, datetime):
        return value.strftime("%d-%m-%Y %H:%M %Z")
    if isinstance(value, date):
        return value.strftime("%d-%m-%Y")
    text = "" if value is None else str(value)
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def export(*, ctx):
    name = ctx.data["report"]
    result = report(ctx, name)
    header = [field.replace("__", " ").replace("_", " ").title() for field in result.query.values_select]
    rows = [header, *[[literal(value) for value in row] for row in result]]
    audit(ctx.actor, ctx.company, "export")
    if ctx.data["format"] == "PDF":
        return file_result(render(name, [" | ".join(row) for row in rows]), "report.pdf")
    require(ctx.data["format"] == "Excel")
    book = Workbook()
    for row in rows:
        book.active.append(row)
    stream = BytesIO()
    book.save(stream)
    return file_result(stream.getvalue(), "report.xlsx")
