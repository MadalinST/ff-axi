"""Table VII of Moreira and Muir (2017): one common volatility for all factors (p. 1631).

Every factor is divided by the same variable, the previous month's first principal
component of the factors' realized variances, with c set as in Table I. METHOD.md has
the evidence behind the choices the paper leaves open.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from .errors import EXIT_DATA, AxiError
from .moreira_muir import (
    CHOSEN,
    FACTORS,
    Convention,
    FamilyData,
    manage,
    monthly_series,
    ols,
)

LONG = ("Mkt", "SMB", "HML", "Mom")  # the factors whose daily files reach back to 1926


class NonPositiveScore(ValueError):
    """The scaling variable is zero or negative in some month, so it cannot be a variance."""


@dataclass(frozen=True)
class CommonConvention:
    """Choices on which Table VII is silent. One set applies to every factor."""

    loadings: str = "correlation"  # or covariance: the matrix behind the component
    # raw: loadings times the variances; standardized: times variance / its standard
    # deviation; centred: times variance less its mean, which is negative in calm months
    score: str = "raw"
    # longest: the four factors that start in 1926, in all months; renormalized: loadings
    # of all six, rescaled to the factors that exist; spliced: own loadings before 1963-07
    members: str = "longest"

    def describe(self) -> dict[str, str]:
        return {f"pc_{k}": v for k, v in vars(self).items()}


COMMON = CommonConvention()


def first_component(x: np.ndarray, matrix: str) -> tuple[np.ndarray, float]:
    """Unit-length loadings of the first component of the columns, and its variance share.

    The sign is the one that makes the loadings sum to a positive number.
    """
    sigma = np.cov(x, rowvar=False) if matrix == "covariance" else np.corrcoef(x, rowvar=False)
    values, vectors = np.linalg.eigh(sigma)
    v = vectors[:, -1]
    return (v if v.sum() > 0 else -v), float(values[-1] / values.sum())


def variance_weights(x: np.ndarray, conv: CommonConvention) -> np.ndarray:
    """Weight of each realized variance in the score, scaled to sum to one.

    The scale is free: the constant c absorbs it.
    """
    v, _ = first_component(x, conv.loadings)
    if conv.score == "standardized":
        v = v / x.std(axis=0, ddof=1)
    return v / v.sum()


@dataclass(frozen=True)
class CommonSeries:
    first_month: int
    values: np.ndarray
    members: tuple[str, ...]
    loadings: np.ndarray  # unit length
    share: float  # of the variance behind the loadings
    weights: np.ndarray  # on the variances


def _variances(
    data: dict[str, FamilyData], names: tuple[str, ...], conv: Convention
) -> tuple[int, np.ndarray]:
    """Months by factors, over the months that all have and that can enter a regression."""
    rv = [data[FACTORS[n][0]].realized_variance(FACTORS[n][1], conv.rv) for n in names]
    first = max(min(r) for r in rv)
    months = range(first, conv.end_month)
    if not months or any(t not in r for t in months for r in rv):
        raise AxiError("missing_data", "a realized variance is missing in the sample", EXIT_DATA)
    return first, np.array([[r[t] for r in rv] for t in months])


def common_series(
    data: dict[str, FamilyData],
    conv: Convention = CHOSEN,
    common: CommonConvention = COMMON,
) -> CommonSeries:
    """The scaling variable by month. The loadings use the whole sample and look ahead."""
    first, long = _variances(data, LONG, conv)

    def score(x: np.ndarray, w: np.ndarray) -> np.ndarray:
        return (x - x.mean(axis=0)) @ w if common.score == "centred" else x @ w

    names, x, w = LONG, long, variance_weights(long, common)
    values = score(long, w)
    if common.members != "longest":
        names = tuple(FACTORS)
        later, x = _variances(data, names, conv)
        early = long[: later - first]
        all_w = variance_weights(x, common)
        if common.members == "renormalized":
            w = all_w[: len(LONG)] / all_w[: len(LONG)].sum()
        values = np.concatenate([score(early, w), score(x, all_w)])
        w = all_w
    if not (values > 0).all():
        raise NonPositiveScore(int((values <= 0).sum()))
    v, share = first_component(x, common.loadings)
    return CommonSeries(first, values, names, v, share, w)


def average_variance(
    data: dict[str, FamilyData], conv: Convention = CHOSEN, columns: tuple[str, ...] = LONG
) -> CommonSeries:
    """The alternative of footnote 15 (p. 1630), used for a diagnostic only."""
    first, x = _variances(data, columns, conv)
    w = np.full(len(columns), 1 / len(columns))
    return CommonSeries(first, x @ w, columns, w, float("nan"), w)


@dataclass(frozen=True)
class CommonFactor:
    start: int
    end: int
    c: float
    cells: dict[str, float]


@dataclass(frozen=True)
class CommonResult:
    series: CommonSeries
    factors: dict[str, CommonFactor]


def table_seven(
    data: dict[str, FamilyData],
    conv: Convention = CHOSEN,
    common: CommonConvention = COMMON,
    columns: tuple[str, ...] = tuple(FACTORS),
    series: Callable[..., CommonSeries] | None = None,
) -> CommonResult:
    """Table VII for the six French-library factors; `series` replaces the component."""
    scale = common_series(data, conv, common) if series is None else series(data, conv)
    rv = {scale.first_month + i: float(v) for i, v in enumerate(scale.values)}
    out = {}
    for name in columns:
        family, column = FACTORS[name]
        m = manage(name, monthly_series(data[family], column, conv.monthly_return), rv, conv)
        fit = ols(12 * m.managed, 12 * m.buy_hold)
        out[name] = CommonFactor(
            int(m.months[0]),
            int(m.months[-1]),
            m.c,
            {
                "alpha": float(fit.coef[0]),
                "alpha_se": float(fit.robust_se(conv.se)[0]),
                "N": fit.n,
                "R2": fit.r2,
                "RMSE": fit.rmse(conv.rmse_dof),
            },
        )
    return CommonResult(scale, out)
