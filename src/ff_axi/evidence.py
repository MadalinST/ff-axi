"""What the authors' earlier versions, and the paper's own printed numbers, say about the misses.

Nothing here changes a reproduced value or a status. There are two kinds of evidence:

- numbers and method statements in archived earlier versions of the paper, cited by page. A number
  that an earlier version already prints was computed on the data of that time;
- arithmetic on the published numbers. Every printed number stands for a rounding interval, so a
  statement that holds over the whole interval is proven from the page alone.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

import numpy as np

from .moreira_muir import CHOSEN, FamilyData, build_managed, ols, scale_constant
from .mve import MveResult
from .timing import FORECAST_MODELS, fit_ar, forecast_variance, lag_matrix

# (short name, what it is, SHA-256 of the file that was read, where it was found)
DOCUMENTS = (
    (
        "draft 2015-11-23",
        "Volatility Managed Portfolios, dated November 23, 2015, 64 pages",
        "25b29995c3af1d7480d0621f2b32c8271e8a38704d6fc82e01eca704f28ec1d0",
        "Wayback capture 20160509145933 of faculty.som.yale.edu/tylermuir/documents/VolatilityPaper237.pdf",
    ),
    (
        "slides 2016-02-04",
        "Volatility Managed Portfolios, slides dated February 4, 2016, 35 pages",
        "b627eac266bb825de4d08bd6dcde2d788c8f61085480f3d15b65653cf8ac2200",
        "Wayback capture 20160607070241 of faculty.som.yale.edu/alanmoreira/Papers/SlidesVol.pdf",
    ),
    (
        "draft 2016-04-06",
        "Volatility Managed Portfolios, dated April 6, 2016, 76 pages",
        "6604a598c337fbbd87fa38c1fe8205251fc2ef4399c1740c3476b2baf206ef4f",
        "Wayback capture 20160607070246 of faculty.som.yale.edu/alanmoreira/Papers/Vol.pdf",
    ),
    (
        "NBER w22208",
        "NBER working paper 22208, April 2016",
        "-",
        "nber.org",
    ),
)

# (published part, first version that prints the same numbers, where, what that shows)
FIRST_PRINTED = (
    (
        "Table I Panel A, except BAB and two FX cells",
        "draft 2015-11-23",
        "Table 1, p. 38",
        "computed on files downloaded before that day; N ends the sample in 2015-04",
    ),
    (
        "Table I Panel B, except BAB",
        "NBER w22208",
        "Table 1",
        "added between April 6 and the NBER version",
    ),
    (
        "Table II, all rows but the Original Sharpe",
        "slides 2016-02-04",
        "p. 9 (Panel A); Panel B in the draft of 2016-04-06, p. 40",
        (
            "the row that the slides and drafts call Sharpe is the published Vol-Managed row for every "
            "portfolio but the market; the Original Sharpe row appears in print only"
        ),
    ),
    ("Table III", "draft 2015-11-23", "Table 3, p. 40", "as for Table I"),
    (
        "Table IV, first three rows",
        "draft 2015-11-23",
        "Table 4, p. 41",
        "the exchanged alphas of realized vol and expected variance are in print since then",
    ),
    (
        "Table IV capped rows, Table V Panel A, Table VII",
        "NBER w22208",
        "Tables 4, 5 and 7",
        "the draft of 2016-04-06 (p. 46) has another strategy in place of the two capped rows",
    ),
    ("Table V Panel B", "draft 2016-04-06", "Table 7, p. 45", "no cause for the one open cell"),
    ("Table VI and BAB", "draft 2016-04-06", "Table 6, p. 44", "no statement on the weights"),
)

# (topic, what the authors write, where, consequence here)
STATEMENTS = (
    (
        "Realized variance",
        "the variance of the past daily returns in the month",
        "draft 2015-11-23, p. 8; draft 2016-04-06, p. 6",
        (
            "supports the variance used here against the sum of eq. 2. The choice was inferred from the "
            "numbers before; now it also has the authors' words. Nothing changes"
        ),
    ),
    (
        "Forecast of variance",
        "3 lags of realized log variance",
        "draft 2015-11-23, p. 9 and p. 14; draft 2016-04-06, p. 55",
        (
            "said of the appendix table on expected variance, whose market column is the expected-variance "
            "row of Table V. The AR(3) stays, now with a citation"
        ),
    ),
    (
        "MVE portfolios",
        "the ex-post efficient combination with constant unconditional weights",
        "draft 2015-11-23, p. 7; draft 2016-04-06, p. 8",
        (
            "the full sample is what the authors describe in every version. No version names other "
            "months, a constraint or a scale, so the weights used here stay"
        ),
    ),
    (
        "Risk parity weights",
        "1 / RV in place of one over the three-year volatility",
        "draft 2016-04-06, Table 6, p. 44",
        (
            "replaced in the NBER version and in print by a rolling three-year volatility, so the "
            "published wording is followed"
        ),
    ),
)

# Market column of the 2015 draft's appendix Table 8 (p. 56) and the 2016 draft's Table 10 (p. 68).
DRAFT_FORECAST = {
    "beta": "0.73",
    "beta_se": "0.06",
    "alpha": "3.85",
    "alpha_se": "1.36",
    "N": "1063",
    "R2": "0.53",
    "RMSE": "44.33",
}


def forecast_statistics(data: FamilyData, model: str) -> dict[str, float]:
    """The expected-variance strategy of the market regressed on the market, as in the draft."""
    m = build_managed(data, "Mkt-RF", CHOSEN)
    rv = data.realized_variance("Mkt-RF", CHOSEN.rv)
    lags = lag_matrix(rv, m.months, FORECAST_MODELS[model].lags)
    unscaled = m.buy_hold / forecast_variance(lags, fit_ar(m.lagged_rv, model))
    has = ~np.isnan(unscaled)
    managed = scale_constant(m.c_reference, unscaled[has]) * unscaled[has]
    fit = ols(12 * managed, 12 * m.buy_hold[has])
    return {
        "beta": float(fit.coef[1]),
        "beta_se": float(fit.se_hc1[1]),
        "alpha": float(fit.coef[0]),
        "alpha_se": float(fit.se_hc1[0]),
        "N": float(fit.n),
        "R2": fit.r2,
        "RMSE": fit.rmse(),
    }


# ------------------------------------------------- arithmetic on printed numbers


@dataclass(frozen=True)
class Interval:
    low: float
    high: float

    def overlaps(self, other: Interval) -> bool:
        return self.low <= other.high and other.low <= self.high


def printed(text: str) -> Interval:
    """Every value that rounds to the printed text."""
    value = Decimal(text)
    half = Decimal(1).scaleb(value.as_tuple().exponent) / 2
    return Interval(float(value - half), float(value + half))


def printed_volatility(rmse: str, r2: str) -> Interval:
    """Volatility, percent a year, of the unmanaged series that a printed RMSE and R2 imply.

    c gives the managed series the volatility of the unmanaged one, so the residual variance is
    (1 - R2) times that variance. The RMSE is monthly x 12.
    """
    e, r = printed(rmse), printed(r2)
    return Interval(
        e.low / np.sqrt(12 * (1 - r.low)).item(), e.high / np.sqrt(12 * (1 - r.high)).item()
    )


def printed_market_mean(mean_managed: str, alpha: str, beta: str) -> Interval:
    """Mean of the unmanaged factor from E[managed] = alpha + beta E[f], all positive."""
    m, a, b = printed(mean_managed), printed(alpha), printed(beta)
    return Interval((m.low - a.high) / b.high, (m.high - a.low) / b.low)


def ratio(top: Interval, bottom: Interval) -> Interval:
    return Interval(top.low / bottom.high, top.high / bottom.low)


@dataclass(frozen=True)
class Contradiction:
    what: str
    implied: Interval
    printed_text: str
    detail: str

    @property
    def proven(self) -> bool:
        return not self.implied.overlaps(printed(self.printed_text))


def contradictions() -> list[Contradiction]:
    """Published cells that other published cells rule out, over their whole rounding ranges."""
    volatility = printed_volatility("51.39", "0.37")
    mean = printed("9.47")
    return [
        Contradiction(
            "Table IV mean return 9.47 of the baseline against the market Sharpe ratio of Table II",
            ratio(printed_market_mean("9.47", "4.86", "0.61"), volatility),
            "0.42",
            (
                "9.47 = 4.86 + 0.61 x market mean gives the market mean; over the volatility that RMSE "
                "51.39 and R2 0.37 imply it is the Sharpe ratio of the market"
            ),
        ),
        Contradiction(
            "Table IV mean return 9.47 of the baseline against the managed Sharpe ratio of Table V",
            ratio(mean, volatility),
            "0.52",
            "9.47 over the same volatility is the Sharpe ratio of the managed market",
        ),
        Contradiction(
            "Table V appraisal ratio of the baseline against Table I",
            Interval(
                np.sqrt(12).item() * printed("4.86").low / printed("51.39").high,
                np.sqrt(12).item() * printed("4.86").high / printed("51.39").low,
            ),
            "0.34",
            "sqrt(12) x alpha / RMSE with 4.86 and 51.39",
        ),
    ]


@dataclass(frozen=True)
class WeightCheck:
    """Can the printed row of Table II come from the full-sample weights on these files?"""

    portfolio: str
    printed: Interval  # volatility implied by the printed RMSE and R2
    full_sample: float  # volatility of the portfolio used here
    from_1986: float

    @property
    def full_sample_fits(self) -> bool:
        return self.printed.low <= self.full_sample <= self.printed.high


def annual_volatility(r: MveResult) -> float:
    return float(np.sqrt(12) * r.managed.c_reference.std(ddof=1))


def weight_checks(
    cells: dict[tuple[str, str], str], full: dict[str, MveResult], late: dict[str, MveResult]
) -> list[WeightCheck]:
    """`cells` holds the printed (column, statistic) of Table II Panel A."""
    return [
        WeightCheck(
            name,
            printed_volatility(cells[name, "RMSE"], cells[name, "R2"]),
            annual_volatility(full[name]),
            annual_volatility(late[name]),
        )
        for name in full
        if name != "Mkt"
    ]
