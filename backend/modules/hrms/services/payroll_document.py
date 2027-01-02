from modules.hrms.services.payroll_export import document, encode_file
from modules.hrms.services.payroll_master import audit, require


def payslip_file(actor, slip):
    require(slip.status == "published", "Publish this payslip before download.")
    title = f"Payslip {slip.period_month:02d}-{slip.period_year}"
    rows = [
        dict(
            employee=slip.breakdown.get("employee", slip.employee.full_name),
            code=slip.breakdown.get("employee_code", slip.employee.employee_code),
            company=slip.breakdown.get("company", slip.employee.company.name),
            paid_days=slip.paid_days,
            unpaid_days=slip.lop_days,
        )
    ]
    for key in ("earnings", "deductions", "employer"):
        rows.extend({key: line["name"], "amount": line["amount"]} for line in slip.breakdown.get(key, []))
    rows.append(
        dict(
            gross=slip.gross_earnings,
            deductions=slip.total_deductions,
            reimbursement=slip.breakdown.get("reimbursement", "0"),
            net_inr=slip.net_pay,
        )
    )
    audit(actor, slip, "download_payslip")
    return encode_file(document(title, rows), f"payslip-{slip.period_year}-{slip.period_month:02d}.pdf")
