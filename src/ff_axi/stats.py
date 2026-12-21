"""Performance statistics on monthly or daily percent returns."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

PERIODS_PER_YEAR = 12
DAYS_PER_YEAR = 252


@dataclass(frozen=True)
class Stats:
    n: int
    mean: float  # annualized arithmetic mean, percent (mean x periods a year)
    vol: float  # annualized volatility, percent (sample std x sqrt(periods))
    sharpe: float  # mean / vol; the series is already an excess return
    maxdd: float  # maximum drawdown of the compounded series, percent (<= 0)


def max_drawdown(returns_pct: np.ndarray) -> float:
    """Maximum peak-to-trough loss of the compounded series, in percent (<= 0)."""
    r = np.asarray(returns_pct, dtype=float)
    r = r[~np.isnan(r)]
    if r.size == 0:
        return float("nan")
    wealth = np.concatenate(([1.0], np.cumprod(1.0 + r / 100.0)))
    peak = np.maximum.accumulate(wealth)
    return float((wealth / peak - 1.0).min() * 100.0)


def describe(
    returns_pct: np.ndarray, with_sharpe: bool = True, periods: int = PERIODS_PER_YEAR
) -> Stats:
    """Annualized stats for one series. Missing values are skipped.

    `periods` is the number of observations a year: 12 for months, 252 for trading days.
    Factors are already excess or long-short returns, so the risk-free rate is
    never subtracted here.
    """
    r = np.asarray(returns_pct, dtype=float)
    r = r[~np.isnan(r)]
    n = int(r.size)
    if n == 0:
        nan = float("nan")
        return Stats(0, nan, nan, nan, nan)
    mean = float(r.mean()) * periods
    vol = float(r.std(ddof=1)) * np.sqrt(periods) if n > 1 else float("nan")
    sharpe = mean / vol if with_sharpe and vol and not np.isnan(vol) else float("nan")
    return Stats(n, mean, vol, sharpe, max_drawdown(r))


def correlation(values: np.ndarray) -> np.ndarray:
    """Pairwise-complete correlation matrix of the columns (NaN if n < 3)."""
    k = values.shape[1]
    out = np.full((k, k), np.nan)
    for i in range(k):
        for j in range(i, k):
            ok = ~np.isnan(values[:, i]) & ~np.isnan(values[:, j])
            if ok.sum() < 3:
                continue
            a, b = values[ok, i], values[ok, j]
            if a.std() == 0 or b.std() == 0:
                continue
            c = float(np.corrcoef(a, b)[0, 1])
            out[i, j] = out[j, i] = 1.0 if i == j else c
    return out
