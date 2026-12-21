"""Timing variants with costs, and a real-time evaluation, for any factor with daily data.

Both start from the Moreira and Muir (2017) construction of paper_volmanage.

timing_variants   the five weights of Tables IV and V for any factor, with c and the
                  forecast model from the whole sample or only from months before t.
real_time         in the spirit of Cederburg, O'Doherty, Wang and Yan (2020) and of Liu,
                  Tang and Zhou (2019): a mean-variance investor who learns c, the means and
                  the covariances as time passes. It is not a replication of either paper.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from .errors import EXIT_DATA, AxiError
from .moreira_muir import CHOSEN, Fit, ols, scale_constant
from .timing import (
    CAPS,
    alpha_after_cost,
    appraisal_ratio,
    breakeven_bps,
    fit_ar,
    forecast_variance,
    mean_abs_change,
    sharpe_ratio,
)

AR_MODEL = "ar1_log_variance"
MIN_EVALUATED = 12  # months; fewer say nothing about turnover or a Sharpe ratio
RISK_AVERSION = 5.0
MAX_EXPOSURE = 5.0
NO_RISK = 1e-9  # a residual volatility below this is rounding noise


def check_months(n: int, what: str) -> None:
    if n < MIN_EVALUATED:
        raise AxiError(
            "insufficient_data",
            f"{what}: {n} months to evaluate, at least {MIN_EVALUATED} are needed",
            EXIT_DATA,
            help=["use a wider --start/--end window"],
        )


# ---------------------------------------------------------------- variants


def _realized(lagged_rv: np.ndarray) -> np.ndarray:
    return lagged_rv


def _expected(lagged_rv: np.ndarray) -> np.ndarray:
    """exp(a + b log RV_(t-1)), with a and b fitted on exactly the variances given."""
    return forecast_variance(lagged_rv[:, None], fit_ar(lagged_rv, AR_MODEL))


# What each weight divides c by, as a function of RV_(t-1) up to the last month given.
SIGNALS: dict[str, Callable[[np.ndarray], np.ndarray]] = {
    "realized_variance": _realized,
    "realized_vol": np.sqrt,
    "expected_variance": _expected,
}


def scaled_weights(
    f: np.ndarray,
    lagged_rv: np.ndarray,
    signal: Callable[[np.ndarray], np.ndarray],
    reference: np.ndarray | None = None,
    min_history: int | None = None,
) -> np.ndarray:
    """c / signal(RV_(t-1)) for every month.

    With min_history None, c and the signal are estimated once on all months; reference is
    the returns whose standard deviation sets c (default f). Otherwise month t repeats that
    estimation on the returns before t and the variances up to RV_(t-1), so it uses nothing
    from month t or later, and is NaN until min_history returns exist. A signal may be NaN in
    its first months, when it needs more history than RV_(t-1).
    """
    if min_history is None:
        s = signal(lagged_rv)
        return scale_constant(f if reference is None else reference, f / s) / s
    out = np.full(f.size, np.nan)
    for t in range(min_history, f.size):
        s = signal(lagged_rv[: t + 1])  # its last element is RV_(t-1), known before month t
        unscaled = f[:t] / s[:t]
        out[t] = scale_constant(f[:t], unscaled[~np.isnan(unscaled)]) / s[t]
    return out


def timing_variants(
    f: np.ndarray,
    lagged_rv: np.ndarray,
    reference: np.ndarray | None = None,
    min_history: int | None = None,
    max_leverage: float | None = None,
) -> dict[str, np.ndarray]:
    """Weights of every variant. A cap applies after c is set and does not change c."""
    w = {
        name: scaled_weights(f, lagged_rv, signal, reference, min_history)
        for name, signal in SIGNALS.items()
    }
    caps = dict(CAPS)
    if max_leverage is not None and max_leverage not in caps.values():
        caps[f"leverage_{max_leverage:g}"] = max_leverage
    return w | {name: np.minimum(w["realized_variance"], cap) for name, cap in caps.items()}


@dataclass(frozen=True)
class Performance:
    fit: Fit
    alpha: float  # percent a year
    alpha_se: float
    sharpe: float
    appraisal: float | None  # None when the strategy is the factor times a constant
    abs_dw: float
    net_alpha: dict[float, float]  # cost in basis points -> alpha
    breakeven: float | None  # None without trading or without a positive alpha


def performance(f: np.ndarray, w: np.ndarray, costs: tuple[float, ...]) -> Performance:
    """Regression of the managed on the raw factor, and what trading costs do to its alpha."""
    managed = w * f
    fit = ols(12 * managed, 12 * f)
    alpha, dw = float(fit.coef[0]), mean_abs_change(w)
    rmse = fit.rmse(CHOSEN.rmse_dof)
    return Performance(
        fit,
        alpha,
        float(fit.robust_se(CHOSEN.se)[0]),
        sharpe_ratio(managed),
        appraisal_ratio(alpha, rmse) if rmse > NO_RISK else None,
        dw,
        {b: alpha_after_cost(alpha, dw, b) for b in costs},
        breakeven_bps(alpha, dw) if dw > 0 and alpha > 0 else None,
    )


# --------------------------------------------------------------- real time


def mean_variance(returns_pct: np.ndarray, gamma: float) -> np.ndarray:
    """Weights that maximize mean - gamma/2 variance: Sigma^-1 mu / gamma, decimal returns."""
    r = returns_pct / 100
    sigma = np.atleast_2d(np.cov(r, rowvar=False, ddof=1))
    return np.linalg.solve(sigma, r.mean(axis=0)) / gamma


def certainty_equivalent(returns_pct: np.ndarray, gamma: float) -> float:
    """12 (mean - gamma/2 variance) of monthly excess returns, in percent a year."""
    r = returns_pct / 100
    return float(1200 * (r.mean() - gamma / 2 * r.var(ddof=1)))


@dataclass(frozen=True)
class RealTime:
    """Positions in the factor for each evaluated month; row t of f is months[first + t]."""

    first: int
    combination: np.ndarray
    raw_only: np.ndarray
    managed: np.ndarray  # expanding c / RV_(t-1)
    bounded: dict[str, int]  # months in which the bound on the exposure applied


def real_time(
    f: np.ndarray,
    lagged_rv: np.ndarray,
    initial: int,
    gamma: float = RISK_AVERSION,
    bound: float = MAX_EXPOSURE,
) -> RealTime:
    """Positions set before month t from the months before it, after `initial` of them.

    The investor holds x_f of the factor and x_m of the managed factor, so the position in the
    factor is x_f + x_m c_t / RV_(t-1). It is limited to -bound..bound.
    """
    both, raw, managed = [], [], []
    for t in range(initial, f.size):
        past, unscaled = f[:t], f[:t] / lagged_rv[:t]
        c = scale_constant(past, unscaled)
        weight = c / lagged_rv[t]
        x_f, x_m = mean_variance(np.column_stack([past, c * unscaled]), gamma)
        both.append(x_f + x_m * weight)
        raw.append(float(mean_variance(past[:, None], gamma)[0]))
        managed.append(weight)
    free = {"combination": np.array(both), "raw_only": np.array(raw)}
    held = {k: np.clip(v, -bound, bound) for k, v in free.items()}
    return RealTime(
        initial,
        held["combination"],
        held["raw_only"],
        np.array(managed),
        {k: int((np.abs(v) > bound).sum()) for k, v in free.items()},
    )
