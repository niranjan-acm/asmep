from decimal import Decimal

import pytest

from modules.hrms.services.ctc_calculator import Mode, Rules, calculate

D = Decimal


def test_monthly_gross_to_ctc():
    result = calculate(
        mode=Mode.MONTHLY_GROSS,
        amount=D("30000"),
        monthly_professional_tax=D("200"),
        annual_estimated_tds=D("12000"),
        monthly_reimbursement=D("1000"),
        annual_variable_pay=D("24000"),
    )
    month = result.monthly
    assert month.gross == 30000
    assert month.basic_da == 15000
    assert month.hra == 7500
    assert month.flexi == 4650
    assert month.employee_pf == month.employer_pf == 1800
    assert month.deductions == 3000
    assert month.net_salary == 27000
    assert month.gratuity == D("721.50")
    assert month.total_ctc == D("35521.50")
    assert result.annual.total_ctc == 426258
    assert result.annual.net_salary == 324000
    assert result.annual.reimbursement == 12000
    assert result.hike_percent is None


def test_annual_percentage_pf():
    result = calculate(mode=Mode.ANNUAL_CTC, amount=D("800000"), current_annual_ctc=D("600000"))
    year = result.annual
    assert year.basic_da == 400000
    assert year.employee_pf == year.employer_pf == 48000
    assert year.gratuity == 19240
    assert year.gross == 732760
    assert year.flexi == 98560
    assert year.net_salary == 684760
    assert result.hike_percent == D("33.33")


def test_annual_fixed_pf():
    result = calculate(
        mode=Mode.ANNUAL_CTC_FIXED_PF,
        amount=D("600000"),
        current_annual_ctc=D("800000"),
    )
    assert result.monthly.employee_pf == result.monthly.employer_pf == 1800
    assert result.annual.gross == 563970
    assert result.annual.net_salary == 542370
    assert result.annual.flexi == 79770
    assert result.hike_percent == -25


@pytest.mark.parametrize(
    ("amount", "conveyance", "medical"),
    [("10000", 500, 500), ("10000.01", 1000, 1000), ("14999.99", 1000, 1000), ("15000", 1600, 1250)],
)
def test_allowance_thresholds(amount, conveyance, medical):
    month = calculate(mode=Mode.MONTHLY_GROSS, amount=D(amount)).monthly
    assert (month.conveyance, month.medical) == (conveyance, medical)


def test_esi_boundary_and_reverse_calculation():
    at_limit = calculate(mode=Mode.MONTHLY_GROSS, amount=D("21000")).monthly
    assert at_limit.employee_esi == D("157.50")
    assert at_limit.employer_esi == D("682.50")
    above = calculate(mode=Mode.MONTHLY_GROSS, amount=D("21000.01")).monthly
    assert above.employer_esi == above.employee_esi == 0

    year = calculate(mode=Mode.ANNUAL_CTC, amount=D("270000"), annual_variable_pay=D("745.50")).annual
    assert year.gross == 238800
    assert year.employer_esi == 7761
    assert year.employee_esi == 1791
    assert year.total_ctc == 270000


def test_prefer_exempt_gross_when_both_budget_splits_are_possible():
    year = calculate(mode=Mode.ANNUAL_CTC, amount=D("280000")).annual
    assert year.gross == 256466
    assert year.employer_esi == year.employee_esi == 0


def test_custom_rules_and_zero_baseline():
    rules = Rules(
        basic_percent=D("40"),
        hra_percent=D("25"),
        employee_pf_percent=D("10"),
        employer_pf_percent=D("13"),
        gratuity_percent=D("0"),
        esi_limit=D("0"),
        fixed_pf=D("1500"),
    )
    result = calculate(
        mode=Mode.MONTHLY_GROSS,
        amount=D("20000"),
        rules=rules,
        current_annual_ctc=D("0"),
    )
    assert result.hike_percent is None
    month = result.monthly
    assert month.basic_da == 8000
    assert month.hra == 2000
    assert month.employee_pf == 800
    assert month.employer_pf == 1040
    assert month.gratuity == month.employee_esi == month.employer_esi == 0
    fixed = calculate(mode=Mode.ANNUAL_CTC_FIXED_PF, amount=D("600000"), rules=rules)
    assert fixed.monthly.employee_pf == fixed.monthly.employer_pf == 1500


@pytest.mark.parametrize("mode", list(Mode))
def test_rounding_and_reconciliation(mode):
    amount = D("31567.89") if mode == Mode.MONTHLY_GROSS else D("600001.07")
    result = calculate(
        mode=mode,
        amount=amount,
        annual_estimated_tds=D("1200.06"),
        annual_variable_pay=D("1234.56"),
        monthly_reimbursement=D("42.15"),
    )
    assert result.monthly.estimated_tds == D("100.01")
    if mode == Mode.MONTHLY_GROSS:
        assert result.monthly.gross == amount
    else:
        assert result.annual.total_ctc == amount
    assert result.annual.rounding_adjustment == 0
    assert abs(result.monthly.rounding_adjustment) <= D("0.03")
    for row in (result.annual, result.monthly):
        assert row.gross == row.basic_da + row.hra + row.conveyance + row.medical + row.flexi
        assert row.net_salary + row.deductions == row.gross
        assert row.total_ctc == (
            row.gross
            + row.employer_contribution
            + row.gratuity
            + row.reimbursement
            + row.variable_pay
            + row.rounding_adjustment
        )


@pytest.mark.parametrize("value", ["0", "-1", "1.005", "Infinity", "NaN", "10000000000"])
def test_bad_amount(value):
    with pytest.raises(ValueError):
        calculate(mode=Mode.MONTHLY_GROSS, amount=D(value))


@pytest.mark.parametrize(
    "field",
    [
        "monthly_professional_tax",
        "annual_estimated_tds",
        "annual_variable_pay",
        "monthly_reimbursement",
        "current_annual_ctc",
    ],
)
def test_negative_inputs(field):
    with pytest.raises(ValueError):
        calculate(mode=Mode.ANNUAL_CTC, amount=D("600000"), **{field: D("-1")})


def test_invalid_rules_and_mode():
    with pytest.raises(ValueError):
        Rules(employee_pf_percent=D("101"))
    with pytest.raises(ValueError):
        Rules(lower_limit=D("15000"))
    with pytest.raises(ValueError):
        calculate(mode="unknown", amount=D("10000"))


def test_impossible_breakups():
    with pytest.raises(ValueError, match="flexi"):
        calculate(mode=Mode.MONTHLY_GROSS, amount=D("3000"))
    with pytest.raises(ValueError, match="exhaust"):
        calculate(mode=Mode.ANNUAL_CTC_FIXED_PF, amount=D("20000"))
    with pytest.raises(ValueError, match="deductions"):
        calculate(mode=Mode.MONTHLY_GROSS, amount=D("30000"), annual_estimated_tds=D("360000"))
