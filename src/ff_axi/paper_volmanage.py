"""The volatility-managed construction of Moreira and Muir (2017) for any library factor.

    managed_t = c / RV_(t-1) * f_t

RV_(t-1) is the variance of the factor's daily returns in calendar month t-1. The formulas
and conventions are those of the Table I replication (METHOD.md), on any pair of monthly and
daily files.

full       the paper's c: one constant from all returns of the sample. It looks ahead.
expanding  c at month t equalizes the standard deviations of f_s and f_s / RV_(s-1) over the
           months s < t, so the weight of month t uses nothing from month t or later.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from .data import DailyTable, Table, month_label
from .errors import EXIT_DATA, AxiError
from .moreira_muir import (
    CHOSEN,
    Fit,
    ManagedFactor,
    manage,
    managed_return,
    ols,
    realized_variance,
    scale_constant,
)

MIN_HISTORY = 36  # months with a return and a prior-month variance before the first expanding c
MIN_SAMPLE = 3  # a regression on one factor needs more months than coefficients


@dataclass(frozen=True)
class PaperManaged:
    months: np.ndarray
    raw: np.ndarray  # percent per month
    c: np.ndarray  # the constant used in each month
    weight: np.ndarray  # c / RV_(t-1)
    managed: np.ndarray
    fit: Fit  # managed on raw, both multiplied by 12


def expanding_constants(f: np.ndarray, lagged_rv: np.ndarray) -> np.ndarray:
    """c for each month from the months before it; NaN until MIN_HISTORY of them exist."""
    unscaled = f / lagged_rv
    out = np.full(f.size, np.nan)
    for t in range(MIN_HISTORY, f.size):
        out[t] = scale_constant(f[:t], unscaled[:t])
    return out


def _managed_to(
    factor: str, monthly: Table, daily: DailyTable, start: int | None, end: int
) -> ManagedFactor:
    """Returns of the months start..end, each with the variance of the month before."""
    column = monthly.values[:, monthly.factors.index(factor)]
    returns = {
        monthly.first_month + i: float(v)
        for i, v in enumerate(column)
        if start is None or monthly.first_month + i >= start
    }
    rv = realized_variance(daily.values[:, daily.factors.index(factor)], daily.months, CHOSEN.rv)
    return manage(factor, returns, rv, replace(CHOSEN, end_month=end))


def sample_bounds(
    monthly: Table, daily: DailyTable, start: int | None, end: int | None, c_mode: str
) -> tuple[int, int]:
    """First and last month that can be evaluated; the first may be after the last."""
    first = max(monthly.first_month, int(daily.months[0]) + 1)
    last = min(monthly.last_month, int(daily.months[-1]) + 1)
    if c_mode == "expanding":
        first += MIN_HISTORY
    return max(first, start or first), min(last, end or last)


def managed_sample(
    factor: str,
    monthly: Table,
    daily: DailyTable,
    c_mode: str,
    start: int | None = None,
    end: int | None = None,
) -> tuple[ManagedFactor, np.ndarray]:
    """The months that c may use, and which of them are evaluated.

    With c_mode "full" both are the window start..end. With "expanding" the months before
    the window are there as history and only the window is evaluated.
    """
    if c_mode not in ("full", "expanding"):
        raise ValueError(f"unknown c mode {c_mode!r}")
    lo, hi = sample_bounds(monthly, daily, start, end, c_mode)
    if hi - lo + 1 < MIN_SAMPLE:
        raise AxiError(
            "insufficient_data",
            f"{factor}: the regression needs at least {MIN_SAMPLE} months, "
            f"{month_label(lo)} to {month_label(hi)} has {max(hi - lo + 1, 0)}",
            EXIT_DATA,
            help=["use a wider --start/--end window"],
        )
    m = _managed_to(factor, monthly, daily, start if c_mode == "full" else None, hi)
    return m, np.ones(m.months.size, dtype=bool) if c_mode == "full" else m.months >= lo


def paper_volmanage(
    factor: str,
    monthly: Table,
    daily: DailyTable,
    c_mode: str = "full",
    start: int | None = None,
    end: int | None = None,
) -> PaperManaged:
    """Managed returns and the regression of eq. 3 over the months start..end.

    With c_mode "full", the window is the sample: c comes from its returns only. With
    "expanding", c may also use the months before the window, and the window only selects
    the months that are reported and enter the regression.
    """
    m, keep = managed_sample(factor, monthly, daily, c_mode, start, end)
    if c_mode == "full":
        c = np.full(m.months.size, m.c)
    else:
        c = expanding_constants(m.buy_hold, m.lagged_rv)
    months, raw, c, lagged = m.months[keep], m.buy_hold[keep], c[keep], m.lagged_rv[keep]
    managed = managed_return(raw, lagged, c)
    return PaperManaged(months, raw, c, c / lagged, managed, ols(12 * managed, 12 * raw))
