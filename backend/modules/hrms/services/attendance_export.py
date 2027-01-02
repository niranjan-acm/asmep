from io import BytesIO

from openpyxl import Workbook


def workbook(rows: list[dict]) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = "Attendance"
    fields = [
        "code",
        "name",
        "day",
        "status",
        "mode",
        "in",
        "out",
        "minutes",
        "breaks",
        "late",
        "early",
        "overtime",
        "approved",
    ]
    sheet.append(fields)
    for index, row in enumerate(rows, start=2):
        sheet.append([row[key] for key in fields])
        for column in range(1, len(fields) + 1):
            cell = sheet.cell(index, column)
            if cell.data_type == "f":
                cell.data_type = "s"
    sheet.freeze_panes = "D2"
    output = BytesIO()
    book.save(output)
    return output.getvalue()
