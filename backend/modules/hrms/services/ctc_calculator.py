"""Recruitment estimates in INR. Rates are configurable assumptions, independent of payroll."""

from dataclasses import dataclass, fields
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

CENT = Decimal("0.01")
ZERO = Decimal("0.00")
MAX_AMOUNT = Decimal("9999999999.99")


class Mode(StrEnum):
    MONTHLY_GROSS = "monthly_gross"
    ANNUAL_CTC = "annual_ctc"
    ANNUAL_CTC_FIXED_PF = "annual_ctc_fixed_pf"


def _money(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def _validate(name: str, value: Decimal, *, rate: bool = False) -> None:
    limit = 100 if rate else MAX_AMOUNT
    if not isinstance(value, Decimal) or not value.is_finite() or not ZERO <= value <= limit:
        raise ValueError(f"Invalid {name}. Expected a Decimal between 0 and {limit}.")
    if not rate and value != _money(value):
        raise ValueError(f"{name} must be in whole paise.")


@dataclass(frozen=True)
class Rules:
    """Percentages use percentage points. Fixed amounts and thresholds are monthly."""

    basic_percent: Decimal = Decimal("50")
    hra_percent: Decimal = Decimal("50")
    employee_pf_percent: Decimal = Decimal("12")
    employer_pf_percent: Decimal = Decimal("12")
    fixed_pf: Decimal = Decimal("1800")
    esi_limit: Decimal = Decimal("21000")
    employee_esi_percent: Decimal = Decimal("0.75")
    employer_esi_percent: Decimal = Decimal("3.25")
    gratuity_percent: Decimal = Decimal("4.81")
    lower_limit: Decimal = Decimal("10000")
    upper_limit: Decimal = Decimal("15000")
    lower_allowance: Decimal = Decimal("500")
    middle_allowance: Decimal = Decimal("1000")
    conveyance: Decimal = Decimal("1600")
    medical: Decimal = Decimal("1250")

    def __post_init__(self) -> None:
        for field in fields(self):
            _validate(field.name, getattr(self, field.name), rate=field.name.endswith("_percent"))
        if self.lower_limit >= self.upper_limit:
            raise ValueError("Allowance thresholds must be increasing.")

    def allowances(self, gross: Decimal) -> tuple[Decimal, Decimal]:
        if gross <= self.lower_limit:
            return self.lower_allowance, self.lower_allowance
        if gross < self.upper_limit:
            return self.middle_allowance, self.middle_allowance
        return self.conveyance, self.medical


@dataclass(frozen=True)
class Breakdown:
    basic_da: Decimal
    hra: Decimal
    conveyance: Decimal
    medical: Decimal
    flexi: Decimal
    gross: Decimal
    employee_pf: Decimal
    employee_esi: Decimal
    professional_tax: Decimal
    estimated_tds: Decimal
    employer_pf: Decimal
    employer_esi: Decimal
    gratuity: Decimal
    reimbursement: Decimal
    variable_pay: Decimal
    total_ctc: Decimal

    @property
    def deductions(self) -> Decimal:
        return self.employee_pf + self.employee_esi + self.professional_tax + self.estimated_tds

    @property
    def net_salary(self) -> Decimal:
        return self.gross - self.deductions

    @property
    def employer_contribution(self) -> Decimal:
        return self.employer_pf + self.employer_esi

    @property
    def rounding_adjustment(self) -> Decimal:
        """Residual from displaying annual components as monthly averages."""
        extras = self.gratuity + self.reimbursement + self.variable_pay
        return self.total_ctc - self.gross - self.employer_contribution - extras


@dataclass(frozen=True)
class Estimate:
    mode: Mode
    monthly: Breakdown
    annual: Breakdown
    hike_percent: Decimal | None


def _split_budget(budget: Decimal, rules: Rules) -> tuple[Decimal, Decimal]:
    # Above the threshold prefer the full, ESI-exempt gross when both splits are possible.
    if budget > rules.esi_limit * 12:
        return budget, ZERO
    gross = _money(budget * 100 / (100 + rules.employer_esi_percent))
    return gross, budget - gross


def _band(gross: Decimal, bands: dict) -> Decimal:
    threshold = max((start for start in bands if start <= gross), default=None)
    if threshold is None:
        raise ValueError("Missing gross salary band.")
    return threshold


def calculate(
    *,
    mode: Mode,
    amount: Decimal,
    rules: Rules | None = None,
    allowance_bands: dict[Decimal, tuple[Decimal, Decimal]] | None = None,
    tax_bands: dict[Decimal, Decimal] | None = None,
    monthly_professional_tax: Decimal = ZERO,
    annual_estimated_tds: Decimal = ZERO,
    monthly_reimbursement: Decimal = ZERO,
    annual_variable_pay: Decimal = ZERO,
    current_annual_ctc: Decimal | None = None,
) -> Estimate:
    """Calculate an offer without writing records. Annual figures are authoritative.

    Gross mode takes monthly gross. Both CTC modes take the annual employer budget.
    Reimbursements and variable pay contribute to CTC outside regular take-home pay.
    Callers supply PT and estimated TDS. Omitted taxes are excluded from the estimate.
    """
    if rules is None:
        rules = Rules()
    mode = Mode(mode)
    for name, value in (
        ("amount", amount),
        ("professional tax", monthly_professional_tax),
        ("estimated TDS", annual_estimated_tds),
        ("reimbursement", monthly_reimbursement),
        ("variable pay", annual_variable_pay),
    ):
        _validate(name, value)
    if amount == ZERO:
        raise ValueError("Salary must be positive.")
    if current_annual_ctc is not None:
        _validate("current CTC", current_annual_ctc)

    gross_mode = mode == Mode.MONTHLY_GROSS
    base = amount * 12 if gross_mode else amount
    basic = _money(base * rules.basic_percent / 100)
    hra = _money(basic * rules.hra_percent / 100)
    gratuity = _money(basic * rules.gratuity_percent / 100)
    if mode == Mode.ANNUAL_CTC_FIXED_PF:
        employee_pf = employer_pf = rules.fixed_pf * 12
    else:
        employee_pf = _money(basic * rules.employee_pf_percent / 100)
        employer_pf = _money(basic * rules.employer_pf_percent / 100)

    reimbursement = monthly_reimbursement * 12
    costs = employer_pf + gratuity + reimbursement + annual_variable_pay
    if gross_mode:
        gross = base
        employer_esi = ZERO
        if amount <= rules.esi_limit:
            employer_esi = _money(gross * rules.employer_esi_percent / 100)
    else:
        if costs >= base:
            raise ValueError("Employer costs exhaust the CTC budget.")
        gross, employer_esi = _split_budget(base - costs, rules)

    employee_esi = ZERO
    if gross <= rules.esi_limit * 12:
        employee_esi = _money(gross * rules.employee_esi_percent / 100)
    monthly_gross = _money(gross / 12)
    if allowance_bands is None:
        conveyance, medical = rules.allowances(gross / 12)
    else:
        conveyance, medical = allowance_bands[_band(monthly_gross, allowance_bands)]
        _validate("conveyance", conveyance)
        _validate("medical", medical)
    if tax_bands is not None:
        monthly_professional_tax = tax_bands[_band(monthly_gross, tax_bands)]
        _validate("professional tax", monthly_professional_tax)
    total = gross + costs + employer_esi

    def breakdown(periods: int) -> Breakdown:
        def share(value: Decimal) -> Decimal:
            return _money(value / periods)

        months = 12 // periods
        flexi = share(gross) - share(basic) - share(hra) - (conveyance + medical) * months
        if flexi < ZERO:
            raise ValueError("Negative flexi allowance. Review earnings and employer costs.")
        result = Breakdown(
            basic_da=share(basic),
            hra=share(hra),
            conveyance=conveyance * months,
            medical=medical * months,
            flexi=flexi,
            gross=share(gross),
            employee_pf=share(employee_pf),
            employee_esi=share(employee_esi),
            professional_tax=monthly_professional_tax * months,
            estimated_tds=share(annual_estimated_tds),
            employer_pf=share(employer_pf),
            employer_esi=share(employer_esi),
            gratuity=share(gratuity),
            reimbursement=share(reimbursement),
            variable_pay=share(annual_variable_pay),
            total_ctc=share(total),
        )
        if result.net_salary < ZERO:
            raise ValueError("Employee deductions exceed gross salary.")
        return result

    hike = None
    if current_annual_ctc:
        hike = _money((total - current_annual_ctc) * 100 / current_annual_ctc)
    return Estimate(mode=mode, monthly=breakdown(12), annual=breakdown(1), hike_percent=hike)
