import base64
from io import BytesIO

from docx import Document
from openpyxl import Workbook

from kernel.audit.services import record_audit
from modules.hrms.access import payroll_access
from modules.hrms.models import PayrollPayment
from modules.hrms.selectors.payroll_management import workspace
from modules.hrms.services.employee_records import bank_display
from modules.hrms.services.offer_document import pdf
from modules.hrms.services.payroll_master import audit, require


def encode_file(content, name):
    return {"filename": name, "data": base64.b64encode(content).decode("ascii")}


def workbook(rows):
    book = Workbook()
    sheet = book.active
    keys = list(dict.fromkeys(k for row in rows for k in row if k != "id"))
    sheet.append(keys)
    for row in rows:
        sheet.append([str(row.get(key, "")) for key in keys])
        for cell in sheet[sheet.max_row]:
            cell.data_type = "s"
    sheet.freeze_panes = "A2"
    stream = BytesIO()
    book.save(stream)
    return stream.getvalue()


def document(title, rows):
    doc = Document()
    doc.add_heading(title, level=1)
    for row in rows:
        for key, value in row.items():
            if key != "id":
                doc.add_paragraph(f"{key.replace('_', ' ').title()}    {value}")
        doc.add_paragraph()
    stream = BytesIO()
    doc.save(stream)
    return pdf(stream.getvalue())


def download(actor, data):
    month = data["month"]
    menu = data["menu"]
    if data["op"] == "bank_file":
        require(menu == "bank-payment" and payroll_access(actor, menu=menu, action="add"), "Payment access required.")
        rows = []
        payments = PayrollPayment.objects.filter(
            batch__period__company_id=data["company"], batch__period__month=month, batch__period__status="payment"
        ).select_related("bank__employee", "batch")
        for payment in payments:
            bank = payment.bank
            require(payment.status == "prepared" and payment.batch.author == actor.pk, "Batch unavailable.")
            require(bank.is_primary and bank.is_active and bank.verification_status == "verified", "Verify bank.")
            require(bank.updated_at <= payment.created_at, "Bank details changed after preparation.")
            number = bank_display(bank, actor=actor)
            require("*" not in number, "Authorized HR bank access required.")
            rows.append(
                dict(
                    batch=payment.batch.reference,
                    holder=bank.account_holder_name,
                    account=number,
                    ifsc=bank.ifsc_code,
                    amount=payment.amount,
                )
            )
            audit(actor, payment, "export_bank_payment")
        require(rows, "No prepared payments.")
        return encode_file(workbook(rows), f"bank-{month:%Y-%m}.xlsx")
    require(menu == "payroll-reports", "Open Payroll Reports.")
    rows = workspace(actor, data)["rows"]
    require(rows, "No matching records.")
    title = f"{data['report']} {month:%m-%Y}"
    content = workbook(rows) if data["op"] == "xlsx" else document(title, rows)
    record_audit(
        actor=actor,
        action="export_payroll",
        entity_type="hrms.Company",
        entity_id=data["company"],
        changes={"report": data["report"], "month": str(month), "rows": len(rows)},
    )
    return encode_file(content, f"payroll-{month:%Y-%m}.{data['op']}")
