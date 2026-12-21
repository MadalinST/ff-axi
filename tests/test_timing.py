"""Formulas and weights of Tables IV and V on small hand-checked data."""

from dataclasses import replace

import numpy as np
import pytest

from ff_axi import moreira_muir, timing
from ff_axi.replicate import load_families, table_one_pins


def test_ar1_on_log_variance_hand_checked():
    # log RV = 0, 2, 1, 3: regress (2, 1, 3) on (0, 2, 1). Means 2 and 1,
    # slope (0 - 1 + 0) / 2 = -1/2, intercept 5/2, residuals -1/2, -1/2, 1.
    ar1 = timing.fit_ar(np.exp([0.0, 2.0, 1.0, 3.0]), "ar1_log_variance")
    assert ar1.phi == pytest.approx((-0.5,))
    assert ar1.a == pytest.approx(2.5)
    assert ar1.s2 == pytest.approx(1.5)  # SSR 3/2 over 3 - 2


def test_ar3_recovers_exact_coefficients_in_lag_order():
    x = [0.1, 0.9, -0.4, 0.3]
    for _ in range(12):
        x.append(0.2 + 0.5 * x[-1] - 0.3 * x[-2] + 0.1 * x[-3] + 0.05 * (-1) ** len(x))
    x = np.array(x)
    # explicit normal equations on rows (1, x_{t-1}, x_{t-2}, x_{t-3})
    rows = np.array([[1, x[t - 1], x[t - 2], x[t - 3]] for t in range(3, x.size)])
    want = np.linalg.solve(rows.T @ rows, rows.T @ x[3:])
    ar = timing.fit_ar(np.exp(x), "ar3_log_variance")
    np.testing.assert_allclose([ar.a, *ar.phi], want)
    lags = np.exp(np.array([[x[7], x[6], x[5]]]))
    np.testing.assert_allclose(timing.forecast_variance(lags, ar), np.exp(rows[5] @ want))


def test_forecast_variance():
    ar1 = timing.Ar("ar1_log_variance", np.log(2.0), (0.5,), 2 * np.log(3.0))
    # 2 x sqrt(RV), and exp(s2 / 2) = 3 times that
    lags = np.array([[4.0], [9.0]])
    np.testing.assert_allclose(timing.forecast_variance(lags, ar1), [4, 6])
    np.testing.assert_allclose(timing.forecast_variance(lags[:1], ar1, True), [12])
    # log forecast 0.5 x log 4 + 0.25 x log 16 + 0.5 x log 9 = log(2 x 2 x 3)
    ar3 = timing.Ar("ar3_log_variance", 0.0, (0.5, 0.25, 0.5), 0.0)
    got = timing.forecast_variance(np.array([[4.0, 16.0, 9.0], [4.0, 16.0, np.nan]]), ar3)
    assert got[0] == pytest.approx(12)
    assert np.isnan(got[1])  # no forecast without three past months


def test_log_volatility_model_is_the_log_variance_model():
    rv = np.array([1.0, 3.0, 2.0, 5.0, 1.5, 2.5])
    one, two = (timing.fit_ar(rv, f"ar1_log_{k}") for k in ("variance", "vol"))
    lags = rv[:, None]
    for lognormal in (False, True):
        np.testing.assert_allclose(
            timing.forecast_variance(lags, one, lognormal),
            timing.forecast_variance(lags, two, lognormal),
        )


def test_non_positive_forecasts_are_counted_and_refused():
    ar = timing.Ar("ar1_variance", -2.0, (1.0,), 0.0)
    np.testing.assert_allclose(timing.forecast_variance(np.array([[3.0]]), ar), [1])
    with pytest.raises(timing.NonPositiveForecast) as e:
        timing.forecast_variance(np.array([[1.0], [2.0], [3.0]]), ar)
    assert e.value.count == 2


def test_lag_matrix_is_nearest_month_first():
    rv = {10: 1.0, 11: 2.0, 12: 3.0}
    got = timing.lag_matrix(rv, np.array([12, 13]), 3)
    np.testing.assert_array_equal(got, [[2, 1, np.nan], [3, 2, 1]])


def test_strategy_weights_hand_checked():
    k = timing.Constants(
        timing.Ar("ar1_log_variance", 0.0, (0.5,), 0.0),
        {"realized_variance": 2.0, "realized_vol": 3.0, "expected_variance": 4.0},
    )
    w = timing.strategy_weights(np.array([[1.0], [4.0], [1.6]]), k)
    np.testing.assert_allclose(w["realized_variance"], [2, 0.5, 1.25])
    np.testing.assert_allclose(w["realized_vol"][:2], [3, 1.5])
    np.testing.assert_allclose(w["expected_variance"][:2], [4, 2])
    np.testing.assert_allclose(w["no_leverage"], [1, 0.5, 1])  # caps on the baseline weight
    np.testing.assert_allclose(w["leverage_1.5"], [1.5, 0.5, 1.25])


def test_turnover_costs_and_breakeven_hand_checked():
    w = np.array([1.0, 1.5, 0.5])
    assert timing.mean_abs_change(w) == pytest.approx(0.75)
    assert timing.mean_abs_change(w, from_zero=True) == pytest.approx(2.5 / 3)
    # 10 bps is 0.1 percent a month on 0.75, so 0.9 percent a year
    assert timing.alpha_after_cost(4.5, 0.75, 10) == pytest.approx(3.6)
    assert timing.breakeven_bps(4.5, 0.75) == pytest.approx(50)
    assert timing.alpha_after_cost(4.5, 0.75, 50) == pytest.approx(0)


def test_sharpe_and_appraisal_ratio_hand_checked():
    r = np.array([1.0, 2.0, 3.0])  # mean 2, sample std 1
    assert timing.sharpe_ratio(r) == pytest.approx(2 * np.sqrt(12))
    assert timing.appraisal_ratio(6.0, 12.0) == pytest.approx(np.sqrt(3))  # sqrt(12) / 2


def test_percentile_rule_is_the_observed_value_rule():
    # inverted_cdf: the smallest observed value with at least p percent at or below it
    x = np.array([1.0, 2.0, 3.0, 4.0])
    assert np.percentile(x, [50, 75, 76], method=timing.TIMING.percentile).tolist() == [2, 3, 4]


def test_table_cells_against_explicit_loops(pinned_site):
    data = load_families({"ff3": table_one_pins()["ff3"]})["ff3"]
    got = timing.market_timing(data)
    for name, series in got.weights.items():
        missing = np.isnan(series)
        assert missing.tolist() == [name == "expected_variance" and i < 2 for i in range(1065)]
        w = series[~missing]
        months = got.months[~missing]
        f = [data.monthly.values[t - data.monthly.first_month, 0] for t in months]
        y = [12 * a * b for a, b in zip(w, f, strict=True)]
        x = np.column_stack([np.ones(len(f)), 12 * np.array(f)])
        alpha, beta = np.linalg.lstsq(x, np.array(y), rcond=None)[0]
        e = [yi - alpha - beta * 12 * fi for yi, fi in zip(y, f, strict=True)]
        rmse = (sum(v * v for v in e) / (len(f) - 2)) ** 0.5
        dw = sum(abs(w[i] - w[i - 1]) for i in range(1, len(w))) / (len(w) - 1)
        cell = {s: v for (_, column, s), v in got.cells.items() if column == name}
        assert cell["alpha"] == cell["alpha_pct"] == pytest.approx(alpha)
        assert cell["mean_return_pct"] == pytest.approx(sum(y) / len(y))
        assert cell["abs_dw"] == pytest.approx(dw)
        assert cell["alpha_14bps"] == pytest.approx(alpha - 12 * 0.14 * dw)
        assert cell["breakeven_bps"] == pytest.approx(alpha / (0.12 * dw))
        assert cell["appraisal_ratio"] == pytest.approx(12**0.5 * alpha / rmse)
    vol = np.std(data.monthly.values[: got.months[-1] - data.monthly.first_month + 1, 0], ddof=1)
    for name in got.constants.c:  # each c matches the buy-and-hold volatility
        f = data.monthly.values[got.months - data.monthly.first_month, 0]
        assert np.nanstd(got.weights[name] * f, ddof=1) == pytest.approx(vol)


def test_return_of_month_t_cannot_change_weight_of_month_t(pinned_site):
    """With c and the AR(3) held fixed, month t's returns move weights only from t+1."""
    data = load_families({"ff3": table_one_pins()["ff3"]})["ff3"]
    base = timing.market_timing(data)
    t = 500
    month = int(base.months[t])
    daily = data.daily.values.copy()
    daily[data.daily.months == month] *= 3
    monthly = data.monthly.values.copy()
    monthly[month - data.monthly.first_month] += 25
    shocked = moreira_muir.FamilyData(
        replace(data.daily, values=daily), replace(data.monthly, values=monthly)
    )
    m = moreira_muir.build_managed(shocked, "Mkt-RF", moreira_muir.CHOSEN)
    rv = shocked.realized_variance("Mkt-RF", moreira_muir.CHOSEN.rv)
    new = timing.strategy_weights(timing.lag_matrix(rv, m.months, 3), base.constants)
    for name, w in base.weights.items():
        np.testing.assert_array_equal(new[name][: t + 1], w[: t + 1])
        reach = 3 if name == "expected_variance" else 1  # months that see the shock
        np.testing.assert_array_equal(new[name][t + 1 + reach :], w[t + 1 + reach :])
    phi = base.constants.ar.phi
    ratio = {n: new[n][t + 1] / base.weights[n][t + 1] for n in base.constants.c}
    assert ratio["realized_variance"] == pytest.approx(1 / 9)  # the test can fail
    assert ratio["realized_vol"] == pytest.approx(1 / 3)
    assert ratio["expected_variance"] == pytest.approx(9 ** -phi[0])
    third = new["expected_variance"][t + 3] / base.weights["expected_variance"][t + 3]
    assert third == pytest.approx(9 ** -phi[2])


def test_option_free_panel_b_against_explicit_loops(pinned_site):
    data = load_families({"ff3": table_one_pins()["ff3"]})["ff3"]
    m = moreira_muir.build_managed(data, "Mkt-RF", moreira_muir.CHOSEN)
    got = timing.market_timing(data).panel_b
    keep = [i for i, t in enumerate(m.months) if 1986 * 12 + 3 <= t <= 2012 * 12]
    assert got.n == len(keep) == 310 and got.c == m.c
    f = m.buy_hold[keep]
    y = np.array([m.c / m.lagged_rv[i] * m.buy_hold[i] for i in keep])  # the full-sample c
    alpha, beta = np.linalg.lstsq(np.column_stack([np.ones(310), f]), y, rcond=None)[0]
    e = y - alpha - beta * f
    assert got.cells["vol_timing", "alpha"] == pytest.approx(12 * alpha)
    assert got.cells["vol_timing", "beta"] == pytest.approx(beta)
    assert got.cells["buy_and_hold", "sharpe"] == pytest.approx(12**0.5 * f.mean() / f.std(ddof=1))
    ratio = 12**0.5 * alpha / (sum(e**2) / 308) ** 0.5
    assert got.cells["vol_timing", "appraisal_ratio"] == pytest.approx(ratio)
