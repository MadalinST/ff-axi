"""Tables IV and V of Moreira and Muir (2017): market timing variants.

Five weight series for the market factor over the Table I sample, their trading
costs (Table IV, p. 1625) and their performance and leverage (Table V Panel A,
p. 1626), plus the two columns of Table V Panel B that use no options. The evidence behind each convention is in METHOD.md.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from .data import month_index
from .moreira_muir import (
    CHOSEN,
    Convention,
    FamilyData,
    ManagedFactor,
    build_managed,
    ols,
    scale_constant,
)

STRATEGIES = {
    "realized_variance": "c / RV_(t-1)",
    "realized_vol": "c / sqrt(RV_(t-1))",
    "expected_variance": "c / E_(t-1)[RV_t]",
    "no_leverage": "min(c / RV_(t-1), 1)",
    "leverage_1.5": "min(c / RV_(t-1), 1.5)",
}
CAPS = {"no_leverage": 1.0, "leverage_1.5": 1.5}  # applied to the realized_variance weight
COSTS_BPS = (1, 10, 14)
PERCENTILES = (50, 75, 90, 99)


# --------------------------------------------------------------- formulas


@dataclass(frozen=True)
class ForecastModel:
    """An autoregression of g(RV) on its own lags; back() maps a forecast to a variance."""

    lags: int
    g: Callable[[np.ndarray], np.ndarray]
    back: Callable[[np.ndarray], np.ndarray]
    # log E[RV] minus log of the mapped forecast, per unit of residual variance
    jensen: float


def _log_variance(lags: int) -> ForecastModel:
    return ForecastModel(lags, np.log, np.exp, 0.5)


FORECAST_MODELS = {
    "ar1_log_variance": _log_variance(1),
    "ar1_log_vol": ForecastModel(1, lambda v: np.log(v) / 2, lambda x: np.exp(2 * x), 2.0),
    "ar1_variance": ForecastModel(1, lambda v: v, lambda x: x, 0.0),
    "ar2_log_variance": _log_variance(2),
    "ar3_log_variance": _log_variance(3),
}


class NonPositiveForecast(ValueError):
    """The model predicts a variance of zero or less, so 1 / forecast is no weight."""

    def __init__(self, count: int):
        super().__init__(f"{count} non-positive variance forecasts")
        self.count = count


@dataclass(frozen=True)
class Ar:
    """g(RV_t) = a + phi[0] g(RV_{t-1}) + phi[1] g(RV_{t-2}) + ... + e, residual variance s2."""

    model: str
    a: float
    phi: tuple[float, ...]
    s2: float


def fit_ar(rv: np.ndarray, model: str) -> Ar:
    """OLS of g(RV) on its own lags; consecutive months are assumed."""
    spec = FORECAST_MODELS[model]
    x, p = spec.g(rv), spec.lags
    fit = ols(x[p:], *(x[p - i : x.size - i] for i in range(1, p + 1)))
    a, *phi = (float(v) for v in fit.coef)
    return Ar(model, a, tuple(phi), fit.ssr / (fit.n - fit.k))


def forecast_variance(lags: np.ndarray, ar: Ar, lognormal: bool = False) -> np.ndarray:
    """One-month-ahead variance. lags has one row per month: RV_{t-1}, RV_{t-2}, ...

    A month without enough history (NaN) has no forecast. A non-positive forecast
    is an error, never clipped. lognormal adds the Jensen term of the log models.
    """
    spec = FORECAST_MODELS[ar.model]
    out = spec.back(ar.a + spec.g(lags[:, : spec.lags]) @ np.array(ar.phi))
    bad = int((out <= 0).sum())
    if bad:
        raise NonPositiveForecast(bad)
    return out * np.exp(spec.jensen * ar.s2) if lognormal else out


def sharpe_ratio(returns: np.ndarray) -> float:
    """Annualized Sharpe ratio of monthly excess returns."""
    return float(np.sqrt(12) * returns.mean() / returns.std(ddof=1))


def appraisal_ratio(alpha: float, rmse: float) -> float:
    """Annualized alpha / RMSE when both are monthly numbers times 12 (p. 1620, footnote 11)."""
    return float(np.sqrt(12) * alpha / rmse)


def mean_abs_change(w: np.ndarray, from_zero: bool = False) -> float:
    """Average |w_t - w_{t-1}|. from_zero also counts building the first position."""
    return float(np.abs(np.diff(w, prepend=0.0) if from_zero else np.diff(w)).mean())


def alpha_after_cost(alpha_pct: float, abs_dw: float, bps: float) -> float:
    """Annual alpha in percent less 12 months of bps times the monthly turnover."""
    return alpha_pct - 12 * bps / 100 * abs_dw


def breakeven_bps(alpha_pct: float, abs_dw: float) -> float:
    """Cost in basis points at which alpha_after_cost is zero."""
    return 100 * alpha_pct / (12 * abs_dw)


# ------------------------------------------------------------------ tables


@dataclass(frozen=True)
class TimingConvention:
    """Choices on which Tables IV and V are silent. One set applies to both tables."""

    forecast_model: str = "ar3_log_variance"  # a key of FORECAST_MODELS
    ar_fit: str = "regression"  # the RV_(t-1) of the sample months; or through_end, whole_file
    forecast: str = "exp"  # or lognormal
    forecast_c: str = "own"  # or baseline: the c of the realized-variance weight
    turnover: str = "changes"  # or from_zero
    percentile: str = "inverted_cdf"  # a numpy.percentile method; or hazen, linear, ...
    costs: str = "unrounded"  # or printed: from alpha and |dw| rounded to 2 decimals
    option_panel_c: str = "full_sample"  # or subsample: c from 1986-04 to 2012-01 only

    def describe(self) -> dict[str, str]:
        return dict(vars(self))


TIMING = TimingConvention()


@dataclass(frozen=True)
class Constants:
    """Everything estimated on the full sample, hence the whole look-ahead."""

    ar: Ar
    c: dict[str, float]  # realized_variance, realized_vol, expected_variance


# Panel B sample (Table V note, p. 1626).
PANEL_B = (month_index(1986, 4), month_index(2012, 1))


@dataclass(frozen=True)
class OptionFree:
    """The buy-and-hold and volatility-timing columns of Table V Panel B."""

    start: int
    end: int
    n: int
    c: float
    cells: dict[tuple[str, str], float]  # (column, statistic) -> unrounded


@dataclass(frozen=True)
class TimingResult:
    months: np.ndarray
    constants: Constants
    weights: dict[str, np.ndarray]  # NaN where a forecast lacks history
    cells: dict[tuple[str, str, str], float]  # (table, column, statistic) -> unrounded
    panel_b: OptionFree


def lag_matrix(rv: dict[int, float], months: np.ndarray, lags: int) -> np.ndarray:
    """RV_{t-1}, ..., RV_{t-lags} for each month t; NaN before the data starts."""
    return np.array([[rv.get(int(t) - i, np.nan) for i in range(1, lags + 1)] for t in months])


def strategy_weights(
    lags: np.ndarray, k: Constants, lognormal: bool = False
) -> dict[str, np.ndarray]:
    """Weights for month t from RV_{t-1} and earlier and the constants only."""
    base = k.c["realized_variance"] / lags[:, 0]
    return {
        "realized_variance": base,
        "realized_vol": k.c["realized_vol"] / np.sqrt(lags[:, 0]),
        "expected_variance": k.c["expected_variance"] / forecast_variance(lags, k.ar, lognormal),
        **{name: np.minimum(base, cap) for name, cap in CAPS.items()},
    }


def option_free_panel_b(m: ManagedFactor, conv: Convention, c_sample: str) -> OptionFree:
    """Table V Panel B without its option columns, on April 1986 to January 2012."""
    s = (m.months >= PANEL_B[0]) & (m.months <= PANEL_B[1])
    f, unscaled = m.buy_hold[s], m.buy_hold[s] / m.lagged_rv[s]
    c = scale_constant(f, unscaled) if c_sample == "subsample" else m.c
    fit = ols(12 * c * unscaled, 12 * f)
    alpha = float(fit.coef[0])
    return OptionFree(
        *PANEL_B,
        fit.n,
        c,
        {
            ("buy_and_hold", "sharpe"): sharpe_ratio(f),
            ("vol_timing", "sharpe"): sharpe_ratio(c * unscaled),
            ("vol_timing", "alpha"): alpha,
            ("vol_timing", "alpha_se"): float(fit.robust_se(conv.se)[0]),
            ("vol_timing", "beta"): float(fit.coef[1]),
            ("vol_timing", "appraisal_ratio"): appraisal_ratio(alpha, fit.rmse(conv.rmse_dof)),
        },
    )


def strategy_cells(
    w: np.ndarray, f: np.ndarray, conv: Convention = CHOSEN, timing: TimingConvention = TIMING
) -> tuple[dict[str, float], dict[str, float]]:
    """The Table IV and the Table V Panel A statistics of one weight series without gaps."""
    managed = w * f
    fit = ols(12 * managed, 12 * f)
    alpha = float(fit.coef[0])
    dw = mean_abs_change(w, timing.turnover == "from_zero")
    a, d = (round(alpha, 2), round(dw, 2)) if timing.costs == "printed" else (alpha, dw)
    four = {
        "abs_dw": dw,
        "mean_return_pct": 12 * float(managed.mean()),
        "alpha_pct": alpha,
        **{f"alpha_{b}bps": alpha_after_cost(a, d, b) for b in COSTS_BPS},
        "breakeven_bps": breakeven_bps(a, d),
    }
    levels = np.percentile(w, PERCENTILES, method=timing.percentile)
    five = {
        "alpha": alpha,
        "alpha_se": float(fit.robust_se(conv.se)[0]),
        "sharpe": sharpe_ratio(managed),
        "appraisal_ratio": appraisal_ratio(alpha, fit.rmse(conv.rmse_dof)),
        **{f"w_p{p}": float(v) for p, v in zip(PERCENTILES, levels, strict=True)},
    }
    return four, five


def market_timing(
    data: FamilyData, conv: Convention = CHOSEN, timing: TimingConvention = TIMING
) -> TimingResult:
    """Every computed cell of Tables IV and V; each strategy is computed once."""
    m = build_managed(data, "Mkt-RF", conv)
    f, lagged = m.buy_hold, m.lagged_rv

    rv = data.realized_variance("Mkt-RF", conv.rv)
    if timing.ar_fit == "regression":
        history = lagged
    else:
        last = conv.end_month if timing.ar_fit == "through_end" else max(rv)
        history = np.array([rv[t] for t in sorted(rv) if t <= last])
    ar = fit_ar(history, timing.forecast_model)
    lags = lag_matrix(rv, m.months, FORECAST_MODELS[ar.model].lags)
    lognormal = timing.forecast == "lognormal"
    unscaled = f / forecast_variance(lags, ar, lognormal)
    own = scale_constant(m.c_reference, unscaled[~np.isnan(unscaled)])
    constants = Constants(
        ar,
        {
            "realized_variance": m.c,
            "realized_vol": scale_constant(m.c_reference, f / np.sqrt(lagged)),
            "expected_variance": m.c if timing.forecast_c == "baseline" else own,
        },
    )
    weights = strategy_weights(lags, constants, lognormal)

    cells: dict[tuple[str, str, str], float] = {}
    for name, series in weights.items():
        has = ~np.isnan(series)  # an AR(p) has no forecast for the first p - 1 months
        four, five = strategy_cells(series[has], f[has], conv, timing)
        cells |= {("IV", name, s): v for s, v in four.items()}
        cells |= {("V", name, s): v for s, v in five.items()}
    panel_b = option_free_panel_b(m, conv, timing.option_panel_c)
    return TimingResult(m.months, constants, weights, cells, panel_b)
