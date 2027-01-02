from kernel.common.exceptions import DomainError
from modules.hrms.services import salary_calculation
from modules.hrms.services.payroll_master import plain
from modules.hrms.services.salary_calculation import charge as charge


def calculate(employee, period, policies):
    return salary_calculation.calculate(employee=employee, period=period, policies=policies)


def preview(employee, period, policies):
    try:
        values, issues = calculate(employee, period, policies)
    except DomainError as exc:
        return None, {}, [str(exc)]
    snapshot = plain({key: value for key, value in values.items() if key != "salary_structure"})
    return values, snapshot, issues
