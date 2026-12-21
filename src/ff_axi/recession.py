"""Table III of Moreira and Muir (2017): recession betas by factor (p. 1624)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .data import month_index
from .moreira_muir import CHOSEN, FACTORS, Convention, FamilyData, build_managed, ols

NBER_URL = "https://www.nber.org/research/data/us-business-cycle-expansions-and-contractions"
# (peak year, month, trough year, month) of every US recession touching 1926-2015,
# from the page above, read 2026-12-12. The last cycle of the sample was dated by
# the NBER in 2010, so the list was the same when the authors wrote.
CHRONOLOGY = (
    (1926, 10, 1927, 11),
    (1929, 8, 1933, 3),
    (1937, 5, 1938, 6),
    (1945, 2, 1945, 10),
    (1948, 11, 1949, 10),
    (1953, 7, 1954, 5),
    (1957, 8, 1958, 4),
    (1960, 4, 1961, 2),
    (1969, 12, 1970, 11),
    (1973, 11, 1975, 3),
    (1980, 1, 1980, 7),
    (1981, 7, 1982, 11),
    (1990, 7, 1991, 3),
    (2001, 3, 2001, 11),
    (2007, 12, 2009, 6),
)
COLUMNS = ("Mkt", "HML", "Mom", "RMW", "CMA")
# Months between the peak and the first recession month.
START_LAG = {"month_after_peak": 1, "peak_month": 0}
RECESSION_START = "month_after_peak"


def recession_dummy(months: np.ndarray, start: str = RECESSION_START) -> np.ndarray:
    """1 in recession months, 0 otherwise. The trough month is the last recession month."""
    out = np.zeros(months.size)
    for py, pm, ty, tm in CHRONOLOGY:
        first = month_index(py, pm) + START_LAG[start]
        out[(months >= first) & (months <= month_index(ty, tm))] = 1.0
    return out


def interaction_cells(managed: np.ndarray, f: np.ndarray, rec: np.ndarray, se: str) -> dict:
    """managed = a0 + a1 rec + b0 f + b1 rec f + e (Table III note)."""
    fit = ols(managed, rec, f, rec * f)
    errors = fit.robust_se(se)
    return {
        "beta0": float(fit.coef[2]),
        "beta0_se": float(errors[2]),
        "beta1_rec": float(fit.coef[3]),
        "beta1_rec_se": float(errors[3]),
        "N": fit.n,
        "R2": fit.r2,
    }


@dataclass(frozen=True)
class RecessionResult:
    start: int
    end: int
    c: float
    recession_months: int
    cells: dict[str, float]


def table_three(
    data: dict[str, FamilyData],
    conv: Convention = CHOSEN,
    start: str = RECESSION_START,
    columns: tuple[str, ...] = COLUMNS,
) -> dict[str, RecessionResult]:
    """Table III for the French-library factors, on the Table I managed series."""
    out = {}
    for name in columns:
        family, column = FACTORS[name]
        m = build_managed(data[family], column, conv)
        rec = recession_dummy(m.months, start)
        out[name] = RecessionResult(
            int(m.months[0]),
            int(m.months[-1]),
            m.c,
            int(rec.sum()),
            interaction_cells(12 * m.managed, 12 * m.buy_hold, rec, conv.se),
        )
    return out
