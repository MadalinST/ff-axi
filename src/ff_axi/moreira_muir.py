"""Moreira and Muir (2017) formulas: pure functions plus the Table I builder.

Page numbers refer to J. Finance 72(4). The evidence behind every convention
the paper leaves open is in replication/moreira-muir/METHOD.md.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from .data import DailyTable, Table, month_label
from .errors import EXIT_DATA, AxiError

# --------------------------------------------------------------- formulas

RV_KINDS: dict[str, Callable[[np.ndarray], float]] = {
    "sum_demeaned": lambda x: float(((x - x.mean()) ** 2).sum()),
    "sum_raw": lambda x: float((x**2).sum()),
    "var_ddof0": lambda x: float(x.var(ddof=0)),
    "var_ddof1": lambda x: float(x.var(ddof=1)),
    "mean_square": lambda x: float((x**2).mean()),
    "literal_22": lambda x: float(((x - x.sum() / 22) ** 2).sum()),
}

# The same formulas over the last 22 trading days ending on the month's last
# trading day, instead of over the calendar month. Convention search only. With
# a fixed count they differ only by a factor, which c absorbs.
WINDOW = 22
TRAILING_KINDS = {
    "trail22_var_ddof1": "var_ddof1",
    "trail22_var_ddof0": "var_ddof0",
    "trail22_eq2_sum": "literal_22",
}


def _by_month(values: np.ndarray, months: np.ndarray) -> dict[int, np.ndarray]:
    """Split daily values (sorted by date) into calendar months."""
    uniq, first = np.unique(months, return_index=True)
    return dict(zip((int(m) for m in uniq), np.split(values, first[1:]), strict=True))


def realized_variance(daily: np.ndarray, months: np.ndarray, kind: str) -> dict[int, float]:
    """Variance proxy of each calendar month from that month's daily returns (eq. 2).

    The trailing kinds use the last 22 daily returns up to the month's last
    trading day; a month with fewer than 22 so far has no value (NaN).
    """
    if kind in TRAILING_KINDS:
        fn = RV_KINDS[TRAILING_KINDS[kind]]
        uniq, first = np.unique(months, return_index=True)
        ends = [*first[1:], months.size]
        return {
            int(m): (fn(daily[e - WINDOW : e]) if e >= WINDOW else np.nan)
            for m, e in zip(uniq, ends, strict=True)
        }
    fn = RV_KINDS[kind]
    with np.errstate(invalid="ignore", divide="ignore"):
        return {m: (fn(x) if x.size > 1 else np.nan) for m, x in _by_month(daily, months).items()}


def monthly_from_daily(daily: np.ndarray, months: np.ndarray, how: str) -> dict[int, float]:
    """Monthly return in percent as the sum or the compounding of daily returns."""
    if how == "daily_sum":
        return {m: float(x.sum()) for m, x in _by_month(daily, months).items()}
    if how == "daily_compound":
        return {
            m: float((np.prod(1 + x / 100) - 1) * 100) for m, x in _by_month(daily, months).items()
        }
    raise ValueError(how)


def scale_constant(buy_hold: np.ndarray, unscaled: np.ndarray) -> float:
    """c giving c*unscaled the standard deviation of buy_hold (p. 1616).

    It uses the full sample, so it looks ahead in the level of exposure only:
    Sharpe ratio, alpha t-statistic and appraisal ratio do not depend on it.
    """
    return float(np.std(buy_hold, ddof=1) / np.std(unscaled, ddof=1))


def managed_return(f: np.ndarray, lagged_rv: np.ndarray, c: float) -> np.ndarray:
    """Managed factor c / RV_{t-1} * f_t (eq. 1)."""
    return c / lagged_rv * f


@dataclass(frozen=True)
class Fit:
    coef: np.ndarray  # intercept first
    se_hc0: np.ndarray
    se_hc1: np.ndarray
    r2: float
    ssr: float
    n: int
    k: int  # estimated coefficients, including the intercept

    def robust_se(self, kind: str) -> np.ndarray:
        return self.se_hc1 if kind == "HC1" else self.se_hc0

    def rmse(self, dof_adjusted: bool = True) -> float:
        return float(np.sqrt(self.ssr / (self.n - self.k if dof_adjusted else self.n)))


def ols(y: np.ndarray, *regressors: np.ndarray) -> Fit:
    """OLS with intercept and White (1980) standard errors.

    HC0 is the plain sandwich; HC1 multiplies the variance by n / (n - k).
    """
    x = np.column_stack([np.ones(y.size), *regressors])
    n, k = x.shape
    if n <= k:
        raise ValueError("not enough observations")
    bread = np.linalg.inv(x.T @ x)
    coef = bread @ (x.T @ y)
    resid = y - x @ coef
    cov = bread @ ((x * resid[:, None] ** 2).T @ x) @ bread
    hc0 = np.sqrt(np.diag(cov))
    ssr = float(resid @ resid)
    sst = float(((y - y.mean()) ** 2).sum())
    return Fit(coef, hc0, hc0 * np.sqrt(n / (n - k)), 1 - ssr / sst, ssr, n, k)


# ----------------------------------------------------------------- Table I


@dataclass(frozen=True)
class Convention:
    """Choices the paper does not pin down. One set applies to every factor."""

    rv: str = "var_ddof1"
    monthly_return: str = "monthly_file"  # or daily_sum, daily_compound
    c_sample: str = "all_months"  # or regression
    se: str = "HC1"  # or HC0
    rmse_dof: bool = True
    end_month: int = 2015 * 12 + 3  # 2015-04

    def describe(self) -> dict[str, str]:
        return {
            "rv": self.rv,
            "monthly_return": self.monthly_return,
            "c_sample": self.c_sample,
            "se": self.se,
            "rmse_dof": "n-k" if self.rmse_dof else "n",
            "end_month": month_label(self.end_month),
        }


CHOSEN = Convention()

# paper column -> (file family, column in the French file)
FACTORS = {
    "Mkt": ("ff3", "Mkt-RF"),
    "SMB": ("ff3", "SMB"),
    "HML": ("ff3", "HML"),
    "Mom": ("mom", "Mom"),
    "RMW": ("ff5", "RMW"),
    "CMA": ("ff5", "CMA"),
}
FF3 = ("Mkt", "SMB", "HML")


@dataclass(frozen=True)
class FamilyData:
    daily: DailyTable
    monthly: Table
    # Realized variances already computed, by (column, kind). The search reuses them.
    _rv: dict[tuple[str, str], dict[int, float]] = field(
        default_factory=dict, compare=False, repr=False
    )

    def realized_variance(self, name: str, kind: str) -> dict[int, float]:
        key = (name, kind)
        if key not in self._rv:
            self._rv[key] = realized_variance(
                column_values(self.daily, name), self.daily.months, kind
            )
        return self._rv[key]


@dataclass(frozen=True)
class ManagedFactor:
    """One factor over its regression sample, in percent per month."""

    months: np.ndarray
    buy_hold: np.ndarray
    managed: np.ndarray
    c: float
    lagged_rv: np.ndarray  # RV_{t-1} for each month t
    c_reference: np.ndarray  # the buy-and-hold months whose standard deviation sets c


def column_values(table: DailyTable | Table, name: str) -> np.ndarray:
    # French's older files label the momentum column UMD.
    for candidate in (name, "UMD") if name == "Mom" else (name,):
        if candidate in table.factors:
            return table.values[:, table.factors.index(candidate)]
    raise AxiError("parse_error", f"column {name!r} not in {table.factors}", EXIT_DATA)


def monthly_series(data: FamilyData, name: str, how: str) -> dict[int, float]:
    if how == "monthly_file":
        col = column_values(data.monthly, name)
        return {data.monthly.first_month + i: float(v) for i, v in enumerate(col)}
    return monthly_from_daily(column_values(data.daily, name), data.daily.months, how)


def build_managed(data: FamilyData, name: str, conv: Convention) -> ManagedFactor:
    """One factor managed with its own realized variance."""
    returns = monthly_series(data, name, conv.monthly_return)
    return manage(name, returns, data.realized_variance(name, conv.rv), conv)


def manage(
    name: str, returns: dict[int, float], rv: dict[int, float], conv: Convention
) -> ManagedFactor:
    """Every month up to the end month that has a return and a prior-month value of rv."""
    ret = {m: r for m, r in returns.items() if m <= conv.end_month}
    months = np.array([m for m in sorted(ret) if m - 1 in rv], dtype=int)
    if months.size < 3 or months[-1] != conv.end_month:
        raise AxiError(
            "insufficient_data",
            f"{name}: data does not cover the sample to {month_label(conv.end_month)}",
            EXIT_DATA,
        )
    f = np.array([ret[m] for m in months])
    lagged = np.array([rv[m - 1] for m in months])
    everything = np.array([ret[m] for m in sorted(ret)])
    if np.isnan(everything).any() or not (lagged > 0).all() or (np.diff(months) != 1).any():
        raise AxiError("missing_data", f"{name}: missing or constant data in the sample", EXIT_DATA)
    reference = f if conv.c_sample == "regression" else everything
    c = scale_constant(reference, f / lagged)
    return ManagedFactor(months, f, managed_return(f, lagged, c), c, lagged, reference)


@dataclass(frozen=True)
class FactorResult:
    start: int
    end: int
    c: float
    cells: dict[tuple[str, str], float]  # (panel, statistic) -> unrounded value


def table_one(
    data: dict[str, FamilyData],
    conv: Convention = CHOSEN,
    columns: tuple[str, ...] = tuple(FACTORS),
) -> dict[str, FactorResult]:
    """Table I, both panels, for the six French-library factors.

    Returns enter the regressions multiplied by 12 (Table I note, p. 1619), so
    alpha, its standard error and the RMSE are all monthly numbers times 12.
    """
    controls = ff3_controls(data["ff3"], conv)
    return {
        name: factor_result(
            build_managed(data[FACTORS[name][0]], FACTORS[name][1], conv), name, controls, conv
        )
        for name in columns
    }


def ff3_controls(data: FamilyData, conv: Convention = CHOSEN) -> dict[str, dict[int, float]]:
    return {n: monthly_series(data, FACTORS[n][1], conv.monthly_return) for n in FF3}


def factor_result(
    m: ManagedFactor, name: str, controls: dict[str, dict[int, float]], conv: Convention = CHOSEN
) -> FactorResult:
    """The nine Table I statistics of one managed factor; a factor never controls for itself."""
    y, x = 12 * m.managed, 12 * m.buy_hold
    others = [12 * np.array([controls[n][t] for t in m.months]) for n in FF3 if n != name]
    a, b = ols(y, x), ols(y, x, *others)
    se_a, se_b = a.robust_se(conv.se), b.robust_se(conv.se)
    return FactorResult(
        int(m.months[0]),
        int(m.months[-1]),
        m.c,
        {
            ("A", "beta"): float(a.coef[1]),
            ("A", "beta_se"): float(se_a[1]),
            ("A", "alpha"): float(a.coef[0]),
            ("A", "alpha_se"): float(se_a[0]),
            ("A", "N"): a.n,
            ("A", "R2"): a.r2,
            ("A", "RMSE"): a.rmse(conv.rmse_dof),
            ("B", "alpha"): float(b.coef[0]),
            ("B", "alpha_se"): float(se_b[0]),
        },
    )
