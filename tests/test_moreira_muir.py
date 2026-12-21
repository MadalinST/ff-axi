"""Formulas on small hand-checked data."""

import numpy as np
import pytest
from conftest import daily_csv

from ff_axi.data import parse_daily_csv
from ff_axi.errors import AxiError
from ff_axi.moreira_muir import (
    managed_return,
    monthly_from_daily,
    ols,
    realized_variance,
    scale_constant,
)

# Two months of daily returns: [1, 2, 3] and [2, -2].
DAILY = np.array([1.0, 2.0, 3.0, 2.0, -2.0])
MONTHS = np.array([10, 10, 10, 11, 11])


@pytest.mark.parametrize(
    ("kind", "first", "second"),
    [
        ("sum_demeaned", 2, 8),
        ("sum_raw", 14, 8),
        ("var_ddof0", 2 / 3, 4),
        ("var_ddof1", 1, 8),
        ("mean_square", 14 / 3, 4),
        # mean is 6/22: (16/22)^2 + (38/22)^2 + (60/22)^2 = 5300/484
        ("literal_22", 5300 / 484, 8),
    ],
)
def test_realized_variance_by_calendar_month(kind, first, second):
    rv = realized_variance(DAILY, MONTHS, kind)
    assert rv == {10: pytest.approx(first), 11: pytest.approx(second)}


@pytest.mark.parametrize(
    ("kind", "divisor"),
    [("trail22_var_ddof1", 21), ("trail22_var_ddof0", 22), ("trail22_eq2_sum", 1)],
)
def test_trailing_22_day_window_crosses_months(kind, divisor):
    # 21 days in month 1, then 2 days in month 2: month 2 uses 20 + 2 days.
    daily = np.array([50.0] + [1.0, -1.0] * 10 + [2.0, -2.0])
    months = np.array([1] * 21 + [2] * 2)
    rv = realized_variance(daily, months, kind)
    assert np.isnan(rv[1])  # fewer than 22 days so far
    # the first day (50) is out; the window has mean 0 and squares 20 x 1 + 2 x 4 = 28
    assert rv[2] == pytest.approx(28 / divisor)


def test_monthly_return_from_daily():
    assert monthly_from_daily(DAILY, MONTHS, "daily_sum") == {10: 6.0, 11: 0.0}
    comp = monthly_from_daily(DAILY, MONTHS, "daily_compound")
    assert comp[11] == pytest.approx(-0.04)  # 1.02 * 0.98 = 0.9996


def test_managed_return_and_full_sample_constant():
    f = np.array([1.0, 2.0, 3.0])
    rv = np.array([1.0, 2.0, 0.5])
    unscaled = f / rv  # 1, 1, 6: variance 25/3
    c = scale_constant(f, unscaled)
    assert c == pytest.approx(1 / np.sqrt(25 / 3))
    managed = managed_return(f, rv, c)
    np.testing.assert_allclose(managed, c * np.array([1, 1, 6]))
    assert managed.std(ddof=1) == pytest.approx(f.std(ddof=1))


def test_ols_hand_checked():
    # y = [0, 2, 1], x = [-1, 0, 1]: slope 1/2, intercept 1, residuals [-1/2, 1, -1/2]
    fit = ols(np.array([0.0, 2.0, 1.0]), np.array([-1.0, 0.0, 1.0]))
    np.testing.assert_allclose(fit.coef, [1, 0.5])
    assert fit.ssr == pytest.approx(1.5)
    assert fit.r2 == pytest.approx(0.25)
    # HC0: var(intercept) = sum(e^2)/9, var(slope) = sum(x^2 e^2)/4
    np.testing.assert_allclose(fit.se_hc0, [np.sqrt(1.5 / 9), np.sqrt(0.5 / 4)])
    np.testing.assert_allclose(fit.se_hc1, fit.se_hc0 * np.sqrt(3 / 1))
    assert fit.rmse() == pytest.approx(np.sqrt(1.5))  # n - k = 1
    assert fit.rmse(dof_adjusted=False) == pytest.approx(np.sqrt(0.5))


def test_ols_several_regressors_recovers_exact_fit():
    rng = np.random.default_rng(1)
    a, b = rng.normal(size=(2, 30))
    fit = ols(2 + 3 * a - b, a, b)
    np.testing.assert_allclose(fit.coef, [2, 3, -1])
    assert fit.k == 3 and fit.r2 == pytest.approx(1)


def test_daily_parser():
    text = daily_csv(["A", "B"], [(20200131, [1.0, -99.99]), (20200203, [-0.5, 2.0])])
    t = parse_daily_csv(text)
    assert (t.vintage, t.factors) == ("201509", ("A", "B"))
    assert t.dates.tolist() == [20200131, 20200203]
    assert t.months.tolist() == [2020 * 12, 2020 * 12 + 1]
    assert np.isnan(t.values[0, 1]) and t.values[1, 0] == -0.5


@pytest.mark.parametrize("dates", [(20200230, 20200302), (20200203, 20200131), (202001, 202002)])
def test_daily_parser_rejects_bad_dates(dates):
    with pytest.raises(AxiError) as e:
        parse_daily_csv(daily_csv(["A"], [(d, [1.0]) for d in dates]))
    assert e.value.code == "parse_error"
