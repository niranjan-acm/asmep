from io import BytesIO

from openpyxl import load_workbook

from modules.hrms.selectors.leave_reports import report
from modules.hrms.services.leave_export import render


def test_reports_hide_notes_and_escape_formulas():
    rows = report({"requests": [{"name": "=1+1", "reason": "Private", "note": "Private"}]}, "requests")
    assert rows == [{"name": "=1+1"}]
    book = load_workbook(BytesIO(render(rows, "xlsx")))
    assert book.active["A2"].data_type == "s"
