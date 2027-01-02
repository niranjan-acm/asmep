from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from kernel.common.exceptions import DomainError
from modules.hrms.services.engagement_master import check


def money(value):
    try:
        check("e" not in str(value).lower(), "Use a plain decimal amount.")
        number = Decimal(str(value))
        check(
            number.is_finite() and 0 <= number < 10**16 and number.as_tuple().exponent >= -2,
            "Use a non-negative amount with up to two decimal places.",
        )
        return number.quantize(Decimal(".01"))
    except (InvalidOperation, ValueError) as exc:
        raise DomainError("Invalid amount.") from exc


def percent(amount, rate):
    check(0 <= rate <= 100, "Percentages must be between zero and 100.")
    return money((amount * rate / 100).quantize(Decimal(".01"), rounding=ROUND_HALF_UP))


def month_at(day, offset):
    year, month = divmod(day.month - 1 + offset, 12)
    return date(day.year + year, month + 1, 1)


def total(budget):
    return money(budget.base + percent(budget.base, budget.reserve))


def cost(budget, basis, price, quantity, frequency):
    check(quantity > 0 and frequency > 0 and price > 0)
    if basis == "payroll":
        return money(percent(budget.payroll, price) * frequency)
    if basis == "employee":
        quantity = budget.headcount
    return money(quantity * price * frequency)
