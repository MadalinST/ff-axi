"""Table II of Moreira and Muir (2017): volatility-managed MVE portfolios (p. 1622).

Static weights b = Sigma^-1 mu combine the factors into the portfolio with the
highest in-sample Sharpe ratio (p. 1621). The portfolio is then managed with its
own previous-month realized variance (eq. 5) exactly like a single factor, so the
Table I code and convention are reused. The evidence behind the choices the paper
leaves open is in METHOD.md.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .data import DailyTable, Table, month_index
from .errors import EXIT_DATA, AxiError
from .moreira_muir import (
    CHOSEN,
    Convention,
    FamilyData,
    ManagedFactor,
    build_managed,
    column_values,
    ols,
    scale_constant,
)
from .timing import appraisal_ratio, sharpe_ratio

# paper column -> (file family, French column) of every member. The five-factor
# sets take all five factors, SMB included, from the five-factor file.
_FF3 = (("ff3", "Mkt-RF"), ("ff3", "SMB"), ("ff3", "HML"))
_FF5 = tuple(("ff5", c) for c in ("Mkt-RF", "SMB", "HML", "RMW", "CMA"))
_MOM = (("mom", "Mom"),)
PORTFOLIOS = {
    "Mkt": _FF3[:1],
    "FF3": _FF3,
    "FF3 Mom": _FF3 + _MOM,
    "FF5": _FF5,
    "FF5 Mom": _FF5 + _MOM,
}

# First years of the second and third subsample, as labelled in Panel B.
PANELS = ("B 1926-1955", "B 1956-1985", "B 1986-2015")
EDGE_SHIFT = {"year_earlier": -1, "as_labelled": 0, "year_later": 1}


@dataclass(frozen=True)
class MveConvention:
    """Choices on which Table II is silent. One set applies to every portfolio."""

    # all_months to the end month; or regression: only months that enter the regression;
    # or from_1986: a diagnostic in METHOD.md, against the paper's full-sample weights
    weight_months: str = "all_months"
    covariance: str = "n-1"  # or n
    normalization: str = "sum_to_one"  # or market_vol: the volatility of the market factor
    subsample_weights: str = "full_sample"  # or subsample
    subsample_c: str = "full_sample"  # or subsample
    subsample_edges: str = "year_earlier"  # or as_labelled, year_later

    def describe(self) -> dict[str, str]:
        return dict(vars(self))


MVE = MveConvention()


def mve_weights(returns: np.ndarray, ddof: int = 1) -> np.ndarray:
    """Maximum in-sample Sharpe ratio weights, Sigma^-1 mu scaled to sum to one.

    returns has one row per month and one column per factor. The scale does not
    change the Sharpe ratio, and neither does the covariance divisor.
    """
    sigma = np.atleast_2d(np.cov(returns, rowvar=False, ddof=ddof))
    b = np.linalg.solve(sigma, returns.mean(axis=0))
    if not b.sum() > 0:
        raise ValueError("the weights cannot be scaled to sum to one")
    return b / b.sum()


def max_sharpe(returns: np.ndarray) -> float:
    """The highest annualized Sharpe ratio of any static weights on these months.

    It is sqrt(12 mu' Sigma^-1 mu). Unlike weights estimated on other months, it bounds
    the Sharpe ratio of every fixed-weight portfolio on the same months.
    """
    mu = returns.mean(axis=0)
    sigma = np.atleast_2d(np.cov(returns, rowvar=False, ddof=1))
    return float(np.sqrt(12 * mu @ np.linalg.solve(sigma, mu)))


@dataclass(frozen=True)
class Members:
    """The factors of one portfolio on their common days and months."""

    daily: DailyTable
    monthly: Table


def common_members(data: dict[str, FamilyData], members: tuple[tuple[str, str], ...]) -> Members:
    """Align factors from several files on the dates that all files contain."""
    families = list(dict.fromkeys(f for f, _ in members))
    names = tuple(c for _, c in members)
    days = data[families[0]].daily.dates
    first = max(data[f].monthly.first_month for f in families)
    last = min(data[f].monthly.first_month + len(data[f].monthly.values) for f in families) - 1
    if last < first:
        raise AxiError("missing_data", "the factor files share no months", EXIT_DATA)
    for f in families[1:]:
        days = np.intersect1d(days, data[f].daily.dates)
    daily, monthly = [], []
    for f, c in members:
        d, m = data[f].daily, data[f].monthly
        daily.append(column_values(d, c)[np.isin(d.dates, days)])
        monthly.append(column_values(m, c)[first - m.first_month : last + 1 - m.first_month])
    head = data[families[0]]
    return Members(
        DailyTable(head.daily.vintage, head.daily.source, names, days, np.column_stack(daily)),
        Table(head.monthly.vintage, head.monthly.source, names, first, np.column_stack(monthly)),
    )


def portfolio(m: Members, b: np.ndarray) -> FamilyData:
    """Daily and monthly returns of the fixed-weight portfolio, as a one-factor family."""
    return FamilyData(
        DailyTable(
            m.daily.vintage, m.daily.source, ("MVE",), m.daily.dates, m.daily.values @ b[:, None]
        ),
        Table(
            m.monthly.vintage,
            m.monthly.source,
            ("MVE",),
            m.monthly.first_month,
            m.monthly.values @ b[:, None],
        ),
    )


def subsamples(edges: str, end_month: int) -> dict[str, tuple[int, int]]:
    """Panel -> (first month, last month), both inclusive; the first starts with the data."""
    second, third = (month_index(y + EDGE_SHIFT[edges], 1) for y in (1956, 1986))
    return dict(
        zip(PANELS, ((0, second - 1), (second, third - 1), (third, end_month)), strict=True)
    )


@dataclass(frozen=True)
class PanelB:
    start: int
    end: int
    n: int
    weights: np.ndarray
    c: float


@dataclass(frozen=True)
class MveResult:
    members: tuple[str, ...]
    weights: np.ndarray
    managed: ManagedFactor
    max_sharpe: float  # over the regression months, the sample of the Sharpe ratio cells
    panel_b: dict[str, PanelB]
    cells: dict[tuple[str, str], float]  # (panel, statistic) -> unrounded


def _estimation_rows(m: Members, conv: Convention, mve: MveConvention) -> np.ndarray:
    """Which months of the sample may enter mu and Sigma."""
    months = _months(m.monthly)
    usable = months <= conv.end_month
    if mve.weight_months == "regression":
        usable &= np.isin(months - 1, m.daily.months)
    elif mve.weight_months == "from_1986":
        usable &= months >= month_index(1986, 1)
    return usable


def _months(t: Table) -> np.ndarray:
    return t.first_month + np.arange(len(t.values))


def _weights(m: Members, rows: np.ndarray, mve: MveConvention, market: Table) -> np.ndarray:
    """Portfolio weights from the selected months."""
    returns = m.monthly.values[rows]
    b = mve_weights(returns, 1 if mve.covariance == "n-1" else 0)
    if mve.normalization == "market_vol":
        same = np.isin(_months(market), _months(m.monthly)[rows])
        target = column_values(market, "Mkt-RF")[same]
        b = b * target.std(ddof=1) / (returns @ b).std(ddof=1)
    return b


def table_two(
    data: dict[str, FamilyData],
    panels: dict[str, tuple[str, ...]],
    conv: Convention = CHOSEN,
    mve: MveConvention = MVE,
    columns: tuple[str, ...] = tuple(PORTFOLIOS),
) -> dict[str, MveResult]:
    """Table II for the French-library portfolios; panels lists the Panel B rows of each."""
    market = data["ff3"].monthly
    spans = subsamples(mve.subsample_edges, conv.end_month)
    out = {}
    for name in columns:
        m = common_members(data, PORTFOLIOS[name])
        months, usable = _months(m.monthly), _estimation_rows(m, conv, mve)
        b = _weights(m, usable, mve, market)
        full = build_managed(portfolio(m, b), "MVE", conv)
        fit = ols(12 * full.managed, 12 * full.buy_hold)
        rmse = fit.rmse(conv.rmse_dof)
        cells = {
            ("A", "alpha"): float(fit.coef[0]),
            ("A", "alpha_se"): float(fit.robust_se(conv.se)[0]),
            ("A", "N"): fit.n,
            ("A", "R2"): fit.r2,
            ("A", "RMSE"): rmse,
            ("A", "original_sharpe"): sharpe_ratio(full.buy_hold),
            ("A", "managed_sharpe"): sharpe_ratio(full.managed),
            ("A", "appraisal_ratio"): appraisal_ratio(float(fit.coef[0]), rmse),
        }
        parts = {}
        for panel in panels.get(name, ()):
            lo, hi = spans[panel]
            own, series = b, full
            if mve.subsample_weights == "subsample":
                own = _weights(m, usable & (months >= lo) & (months <= hi), mve, market)
                series = build_managed(portfolio(m, own), "MVE", conv)
            s = (series.months >= lo) & (series.months <= hi)
            f, unscaled = series.buy_hold[s], series.buy_hold[s] / series.lagged_rv[s]
            c = scale_constant(f, unscaled) if mve.subsample_c == "subsample" else series.c
            sub = ols(12 * c * unscaled, 12 * f)
            used = series.months[s]
            parts[panel] = PanelB(int(used[0]), int(used[-1]), sub.n, own, c)
            cells[panel, "alpha"] = float(sub.coef[0])
            cells[panel, "alpha_se"] = float(sub.robust_se(conv.se)[0])
        names = tuple(c for _, c in PORTFOLIOS[name])
        bound = max_sharpe(m.monthly.values[np.isin(months, full.months)])
        out[name] = MveResult(names, b, full, bound, parts, cells)
    return out
