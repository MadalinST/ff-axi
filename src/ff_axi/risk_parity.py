"""Table VI of Moreira and Muir (2017): a risk parity factor as a control (p. 1630).

RP_t = sum_i b_i f_i,t with b_i = (1/sigma_i) / sum_j (1/sigma_j), where sigma_i is the
factor's volatility over the three years that end in month t-1. The dependent variable
is the volatility-managed MVE portfolio of Table II. METHOD.md has the evidence behind
the choices the paper leaves open.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .moreira_muir import CHOSEN, Convention, FamilyData, Fit, ManagedFactor, ols
from .mve import PORTFOLIOS, Members, MveResult, common_members

WINDOW_MONTHS = 36


@dataclass(frozen=True)
class RiskParityConvention:
    """Choices on which Table VI is silent. One set applies to every portfolio."""

    # monthly returns, as in Asness, Frazzini and Pedersen (2012); or daily
    parity_volatility: str = "monthly"
    # What to do before 36 past months exist. expanding: all past months, and equal
    # weights while no volatility exists; equal: equal weights; drop: leave them out
    parity_start: str = "expanding"

    def describe(self) -> dict[str, str]:
        return dict(vars(self))


RISK_PARITY = RiskParityConvention()


def inverse_volatility_weights(sigma: np.ndarray) -> np.ndarray:
    """b_i = (1/sigma_i) / sum_j (1/sigma_j) along the last axis."""
    inverse = 1 / sigma
    return inverse / inverse.sum(axis=-1, keepdims=True)


def parity_weights(
    m: Members, months: np.ndarray, conv: RiskParityConvention = RISK_PARITY
) -> np.ndarray:
    """One row of weights per month t, from returns of months t-36 to t-1 only.

    A month without a weight under the starting rule is a row of NaN.
    """
    if conv.parity_volatility == "monthly":
        returns, when = m.monthly.values, m.monthly.first_month + np.arange(len(m.monthly.values))
    else:
        returns, when = m.daily.values, m.daily.months
    k = returns.shape[1]
    out = np.full((len(months), k), np.nan)
    for i, t in enumerate(months):
        # `when` is sorted, so the window is a slice that ends before month t.
        lo, hi = np.searchsorted(when, (t - WINDOW_MONTHS, t))
        full = when[0] <= t - WINDOW_MONTHS
        if not full and conv.parity_start == "drop":
            continue
        if hi - lo < 2 or (not full and conv.parity_start == "equal"):
            out[i] = 1 / k
        else:
            out[i] = inverse_volatility_weights(returns[lo:hi].std(axis=0, ddof=1))
    return out


@dataclass(frozen=True)
class RiskParityResult:
    members: tuple[str, ...]
    start: int
    end: int
    short_window_months: int  # months with fewer than 36 past months behind the weight
    mean_weights: np.ndarray
    parity_beta: float | None  # None where the control is the portfolio itself
    cells: dict[str, float]


def control_regression(managed: ManagedFactor, parity: np.ndarray | None) -> Fit:
    """The managed portfolio on the static one and, unless it is the same series, the control."""
    controls = [] if parity is None else [12 * parity]
    return ols(12 * managed.managed, 12 * managed.buy_hold, *controls)


def table_six(
    data: dict[str, FamilyData],
    portfolios: dict[str, MveResult],
    conv: Convention = CHOSEN,
    parity: RiskParityConvention = RISK_PARITY,
) -> dict[str, RiskParityResult]:
    """Table VI for the portfolios computed by table_two."""
    out = {}
    for name, two in portfolios.items():
        managed = two.managed
        m = common_members(data, PORTFOLIOS[name])
        weights = parity_weights(m, managed.months, parity)
        factor = None
        if len(two.members) > 1:
            returns = m.monthly.values[managed.months - m.monthly.first_month]
            factor = (weights * returns).sum(axis=1)
            keep = ~np.isnan(factor)
            factor, weights = factor[keep], weights[keep]
            managed = ManagedFactor(
                managed.months[keep],
                managed.buy_hold[keep],
                managed.managed[keep],
                managed.c,
                managed.lagged_rv[keep],
                managed.c_reference,
            )
        # With one factor the weight is 1 and the risk parity factor is the static portfolio.
        # The two regressors would be collinear, so the control is left out (None).
        fit = control_regression(managed, factor)
        out[name] = RiskParityResult(
            two.members,
            int(managed.months[0]),
            int(managed.months[-1]),
            int((managed.months - m.monthly.first_month < WINDOW_MONTHS).sum()),
            np.nanmean(weights, axis=0),
            None if factor is None else float(fit.coef[2]),
            {
                "alpha": float(fit.coef[0]),
                "alpha_se": float(fit.robust_se(conv.se)[0]),
                "N": fit.n,
                "R2": fit.r2,
                "RMSE": fit.rmse(conv.rmse_dof),
            },
        )
    return out
