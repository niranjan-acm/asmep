from collections import Counter
from decimal import Decimal

from modules.hrms.models import EmployeeProjectAssignment, Payslip
from modules.hrms.services.payroll_master import plain

REPORTS = (
    "Monthly salary",
    "Employee salary",
    "Department salary",
    "Branch salary",
    "Project allocation",
    "Attendance and LOP",
    "Overtime",
    "Earnings",
    "Deductions",
    "PF",
    "ESI",
    "Professional tax",
    "TDS",
    "Loans outstanding",
    "Reimbursements",
    "Leave encashment",
    "Bank payments",
    "Salary comparison",
    "Arrears",
    "Reconciliation",
    "Annual salary",
    "Payslips",
)


def register(company, month, report, employee=None):
    slips = Payslip.objects.filter(employee__company=company, period_year=month.year)
    if employee:
        slips = slips.filter(employee=employee)
    if report == "Annual salary":
        slips = slips.filter(status="published")
    else:
        slips = slips.filter(period_month=month.month)
    rows = []
    for slip in slips.select_related("employee", "employee__branch", "employee__department"):
        emp = slip.employee
        detail = slip.breakdown
        identity = {
            "code": detail.get("employee_code", emp.employee_code),
            "employee": detail.get("employee", emp.full_name),
        }
        if report == "Project allocation":
            assignments = EmployeeProjectAssignment.objects.filter(employee=emp, from_date__lte=month)
            for allocation in assignments:
                if not allocation.to_date or allocation.to_date >= month:
                    rows.append(
                        dict(
                            identity,
                            project=str(allocation.project_id),
                            percent=allocation.allocation_percent,
                            allocated_net=round(slip.net_pay * allocation.allocation_percent / 100, 2),
                        )
                    )
        elif report in ("PF", "ESI", "Professional tax", "TDS", "Earnings", "Deductions"):
            for kind in ("earnings", "deductions", "employer"):
                for line in detail.get(kind, []):
                    if report in ("Earnings", "Deductions"):
                        if report.lower() != kind:
                            continue
                    elif report.lower() not in line["name"].lower().replace("_", " "):
                        continue
                    rows.append(dict(identity, kind=kind, **line))
        elif report == "Overtime":
            amount = sum(Decimal(v["amount"]) for v in detail["earnings"] if v["name"] == "Overtime")
            rows.append(dict(identity, minutes=detail.get("overtime_minutes", 0), amount=amount))
        elif report == "Attendance and LOP":
            tally = Counter(detail.get("attendance", {}).values())
            rows.append(
                dict(
                    identity,
                    present=tally["present"],
                    absent=tally["absent"],
                    leave=tally["on_leave"],
                    half=tally["half_day"],
                    paid=slip.paid_days,
                    lop=slip.lop_days,
                    outside=detail.get("outside_employment", 0),
                )
            )
        elif report == "Salary comparison":
            prior = Payslip.objects.filter(employee=emp, status="published").exclude(pk=slip.pk)
            prior = next((p for p in prior if (p.period_year, p.period_month) < (month.year, month.month)), None)
            previous = prior.net_pay if prior else 0
            rows.append(dict(identity, previous=previous, net=slip.net_pay, difference=slip.net_pay - previous))
        else:
            rows.append(
                dict(
                    identity,
                    department=detail.get("department", str(emp.department or "")),
                    branch=detail.get("branch", str(emp.branch or "")),
                    month=slip.period_month,
                    gross=slip.gross_earnings,
                    deductions=slip.total_deductions,
                    reimbursement=detail.get("reimbursement", "0"),
                    net=slip.net_pay,
                    status=slip.status,
                )
            )
    if report in ("Department salary", "Branch salary", "Annual salary"):
        group = {"Department salary": "department", "Branch salary": "branch", "Annual salary": "code"}[report]
        totals = {}
        for row in rows:
            bucket = totals.setdefault(row[group], {group: row[group], "gross": 0, "deductions": 0, "net": 0})
            for key in ("gross", "deductions", "net"):
                bucket[key] += row[key]
        rows = list(totals.values())
    return plain(rows)
