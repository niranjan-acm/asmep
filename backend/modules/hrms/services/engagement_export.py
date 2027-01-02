from io import BytesIO

from openpyxl import Workbook

from modules.hrms.selectors.engagement_reports import report
from modules.hrms.services.compliance_document import file_result, render
from modules.hrms.services.compliance_export import literal
from modules.hrms.services.engagement_master import audit, check


def export(*, ctx):
    d = ctx.data
    check(not d.get("from_date") or not d.get("to_date") or d["from_date"] <= d["to_date"])
    rows = [[literal(value) for value in row] for row in report(ctx)]
    audit(ctx.actor, ctx.company, "export")
    if d["format"] == "PDF":
        return file_result(render(d["report"], [" | ".join(row) for row in rows]), "engagement.pdf")
    book = Workbook()
    for row in rows:
        book.active.append(row)
    stream = BytesIO()
    book.save(stream)
    return file_result(stream.getvalue(), "engagement.xlsx")
