"""`ff-axi replicate moreira-muir --figure N`: the paper's figures as numbers and drawings.

The paper gives its figures as plots without data. Two things are therefore kept apart:

- numbers that the text prints (figure_targets.csv) are compared like every table cell, PASS only
  when the value rounded to the printed decimals is the printed one;
- a plotted line is compared by eye only. Nothing is read off the plot and scored.
"""

from __future__ import annotations

import csv
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import ROUND_HALF_EVEN, Decimal
from importlib import resources
from pathlib import Path
from typing import Any

import numpy as np

from . import figures as fig
from . import shiller
from .data import month_label
from .errors import EXIT_DATA, EXIT_MISMATCH, EXIT_USAGE, AxiError
from .moreira_muir import FamilyData
from .mve import table_two
from .pinned import PinnedFile
from .plot import (
    BLUE,
    GREY,
    LIGHT,
    ORANGE,
    SERIES_COLORS,
    Line,
    Panel,
    figure_svg,
    standalone,
    ticks,
)
from .recession import CHRONOLOGY
from .replicate import (
    FAIL,
    LOOK_AHEAD,
    PAPER,
    PASS,
    SOURCE,
    VINTAGE,
    load_families,
    number,
    round_to,
    table_one_pins,
)
from .shiller import SOURCE as CAPE_SOURCE
from .shiller import load_cape
from .toon import Table as ToonTable
from .toon import encode
from .views import series_items

FIGURES = ("1", "2", "3", "4", "5", "6", "7")
PAGES = {"1": 1613, "2": 1617, "3": 1620, "4": 1628, "5": 1632, "6": 1634, "7": 1639}
TITLES = {
    "1": "Sorts on the previous month's volatility",
    "2": "Time series of volatility by factor",
    "3": "Cumulative returns to the volatility-managed market return",
    "4": "Utility benefits and leverage constraints",
    "5": "Dynamics of the risk-return trade-off",
    "6": "Results by rebalancing period",
    "7": "Equilibrium models and volatility timing",
}
BY_EYE = (
    "the paper prints this figure as a plot without its numbers, so the lines are compared by eye "
    "only and have no pass or fail"
)


# ------------------------------------------------------------ numbers in the text


@dataclass(frozen=True)
class TextTarget:
    figure: str
    page: int
    quantity: str
    printed: str  # the words around the number
    published: Decimal
    decimals: int
    relation: str  # "=" or ">"


@dataclass(frozen=True)
class TextCheck:
    target: TextTarget
    value: float

    @property
    def reproduced(self) -> Decimal:
        return round_to(self.value, self.target.decimals)

    @property
    def passed(self) -> bool:
        t = self.target
        if t.relation == ">":
            return Decimal(repr(float(self.value))) > t.published
        return self.reproduced == t.published

    @property
    def status(self) -> str:
        return PASS if self.passed else FAIL

    @property
    def same_round_number(self) -> bool:
        """Equal once rounded as coarsely as the text: 4,344 is "about 4,000". Information only."""
        t = self.target
        if t.relation == ">":
            return self.passed
        unit = Decimal(1).scaleb(t.published.normalize().as_tuple().exponent)
        steps = (Decimal(repr(float(self.value))) / unit).quantize(Decimal(1), ROUND_HALF_EVEN)
        return steps * unit == t.published


def figure_targets_path() -> Path:
    repo = Path(__file__).resolve().parents[2] / "replication/moreira-muir/figure_targets.csv"
    if repo.is_file():
        return repo
    return Path(str(resources.files("ff_axi") / "moreira_muir_figure_targets.csv"))


def read_figure_targets() -> list[TextTarget]:
    path = figure_targets_path()
    try:
        with path.open(newline="", encoding="utf-8") as fh:
            return [
                TextTarget(
                    *(r["figure"], int(r["page"]), r["quantity"], r["printed"]),
                    *(Decimal(r["published"]), int(r["decimals"]), r["relation"]),
                )
                for r in csv.DictReader(fh)
            ]
    except OSError as exc:
        raise AxiError("targets_missing", f"cannot read {path}: {exc}", EXIT_DATA) from exc


CHECK_COLUMNS = [
    *("figure", "page", "quantity", "printed", "published", "reproduced", "unrounded", "diff"),
    *("status", "same_round_number"),
]


def check_row(c: TextCheck) -> list[Any]:
    t = c.target
    return [
        *(t.figure, t.page, t.quantity, t.printed, number(t.published)),
        number(c.reproduced),
        round(c.value, 4),
        None if t.relation == ">" else number(c.reproduced - t.published),
        *(c.status, c.same_round_number),
    ]


# ---------------------------------------------------------------- one figure


@dataclass(frozen=True)
class Figure:
    id: str
    svg: str | None
    tables: list[tuple[str, ToonTable]]
    values: dict[str, float] = field(default_factory=dict)  # quantity of the text -> value
    method: list[str] = field(default_factory=list)
    by_eye: str = ""  # what to look at next to the page of the paper
    series: ToonTable | None = None  # every month, printed on request
    inputs: tuple[PinnedFile, ...] = ()

    @property
    def page(self) -> int:
        return PAGES[self.id]

    @property
    def checks(self) -> list[TextCheck]:
        return [
            TextCheck(t, self.values[t.quantity])
            for t in read_figure_targets()
            if t.figure == self.id
        ]


def _recessions() -> list[tuple[float, float]]:
    """NBER recessions as (from, to) in years, for the shading."""
    return [(py + pm / 12, ty + tm / 12) for py, pm, ty, tm in CHRONOLOGY]


def _years(months: np.ndarray) -> np.ndarray:
    return (months + 1) / 12


def _labels(months: np.ndarray) -> list[str]:
    return [month_label(int(m)) for m in months]


def _figure_one(data: dict[str, FamilyData]) -> Figure:
    buckets = fig.figure_one(data)
    names = ["Low Vol", "2", "3", "4", "High Vol"]
    x_ticks = {float(i): n for i, n in enumerate(names)}

    def panel(title: str, attribute: str, top: float, step: float) -> Panel:
        bars = [(float(i), getattr(b, attribute)) for i, b in enumerate(buckets)]
        marks = [round(step * i, 10) for i in range(round(top / step) + 1)]
        return Panel(title, (-0.7, 4.7), (0, top), x_ticks, ticks(marks), bars=bars)

    return Figure(
        "1",
        figure_svg(
            "figure-1",
            "Market return over the month after a month in each fifth of realized volatility",
            [
                panel("Average return, percent a year", "mean", 12, 2),
                panel("Standard deviation, percent a year", "sd", 40, 10),
                panel("E[R] / Var(R)", "mean_over_variance", 8, 2),
                panel("Probability of recession", "recession", 0.5, 0.1),
            ],
            columns=2,
        ),
        [
            (
                "buckets",
                ToonTable(
                    ["bucket", "N", "mean_pct", "sd_pct", "mean_over_variance", "p_recession"],
                    [
                        [
                            *(n, b.n, round(b.mean, 2), round(b.sd, 2)),
                            *(round(b.mean_over_variance, 2), round(b.recession, 3)),
                        ]
                        for n, b in zip(names, buckets, strict=True)
                    ],
                ),
            )
        ],
        method=[
            "Market months of Table I in five equal groups by RV_(t-1), the variance of the month before.",
            (
                "Mean and standard deviation are monthly x 12 and x sqrt(12); their ratio uses annual "
                "fractions; the recession dummy is that of Table III, for month t."
            ),
        ],
        by_eye=(
            "All five bars of the average return, the standard deviation and the recession panel look "
            "the same as on the page. In the E[R]/Var(R) panel the paper's bars stand at whole "
            "numbers (7, 5, 3, 2, 1), which are the values here rounded to whole numbers."
        ),
    )


def _figure_two(data: dict[str, FamilyData]) -> Figure:
    series = fig.figure_two(data)
    order = ("Mkt", "SMB", "HML", "Mom", "RMW", "CMA")
    lines = [
        Line(n, _years(series[n][0]), series[n][1], c, width=0.9)
        for n, c in zip(order, SERIES_COLORS, strict=True)
    ]
    years = [1930, 1940, 1950, 1960, 1970, 1980, 1990, 2000, 2010]
    months = series["Mkt"][0]
    at = {n: dict(zip(map(int, m), v, strict=True)) for n, (m, v) in series.items()}

    def summary(n: str) -> list[Any]:
        m, v = series[n]
        i = int(v.argmax())
        return [
            *(n, month_label(int(m[0])), month_label(int(m[-1])), m.size),
            *(round(float(np.median(v)), 1), round(float(v[i]), 1), month_label(int(m[i]))),
        ]

    return Figure(
        "2",
        figure_svg(
            "figure-2",
            "Realized volatility of each factor, percent a year, with NBER recessions shaded",
            [
                Panel(
                    "Realized volatility, percent a year (recessions shaded)",
                    *((1926.0, 2016.0), (0, 80), ticks(years), ticks([0, 20, 40, 60, 80])),
                    lines=lines,
                    shaded=_recessions(),
                )
            ],
            height=380,
        ),
        [
            (
                "volatility",
                ToonTable(
                    ["factor", "first", "last", "months", "median", "highest", "highest_month"],
                    [summary(n) for n in order],
                ),
            )
        ],
        method=[
            "Square root of 252 times the variance of the month's daily returns, percent a year.",
            (
                "Missing against the paper: the currency carry series, whose daily data is not public. "
                "The paper does not print how it annualizes; its highest values are just under 80."
            ),
        ],
        by_eye=(
            "The market peaks of October 1987 and 2008 reach just under 80 in both, momentum stands "
            "out in 1939 in both, and every series rises in the shaded recessions."
        ),
        series=ToonTable(
            ["month", *order],
            [
                [
                    month_label(int(m)),
                    *(round(float(at[n][int(m)]), 2) if int(m) in at[n] else None for n in order),
                ]
                for m in months
            ],
        ),
    )


def _figure_three(data: dict[str, FamilyData]) -> Figure:
    c = fig.figure_three(data)
    x = _years(c.months)
    look = {"buy_and_hold": ("Buy and hold", GREY), "managed": ("Volatility managed", BLUE)}

    def lines(values: dict[str, np.ndarray]) -> list[Line]:
        return [Line(look[k][0], x, v, look[k][1], width=1.3) for k, v in values.items()]

    powers = {10.0**p: f"{10.0**p:,g}" for p in range(-1, 6)}
    decades = ticks([1930, 1950, 1970, 1990, 2010])
    span = (float(x[0]), float(x[-1]))
    marks = [i for i, m in enumerate(c.months) if m % 120 == 11 or i in (0, c.months.size - 1)]

    def extremes(k: str) -> list[Any]:
        year, down = c.one_year[k], c.drawdown[k]
        low, high, deep = int(np.nanargmin(year)), int(np.nanargmax(year)), int(down.argmin())
        return [
            *(k, round(float(c.wealth[k][-1]), 0)),
            *(round(float(year[low]), 3), month_label(int(c.months[low]))),
            *(round(float(year[high]), 3), month_label(int(c.months[high]))),
            *(round(float(down[deep]), 3), month_label(int(c.months[deep]))),
        ]

    return Figure(
        "3",
        figure_svg(
            "figure-3",
            "Growth, one-year returns and drawdowns of the market and its volatility-managed version",
            [
                Panel(
                    "Value of $1 invested in 1926, nominal, log scale",
                    *(span, (0.1, 1e5), ticks(list(range(1930, 2011, 10))), powers),
                    lines=lines(c.wealth),
                    log=True,
                    wide=True,
                ),
                Panel(
                    "One-year rolling returns, excess, fraction",
                    *(span, (-1, 1.5), decades, ticks([-1, -0.5, 0, 0.5, 1, 1.5])),
                    lines=lines(c.one_year),
                ),
                Panel(
                    "Value as a share of its highest so far",
                    *(span, (0.1, 1), decades, ticks([0.2, 0.4, 0.6, 0.8, 1])),
                    lines=lines(c.drawdown),
                ),
            ],
            columns=2,
        ),
        [
            (
                "end_values_and_extremes",
                ToonTable(
                    [
                        *("strategy", "end_value", "one_year_low", "low_month", "one_year_high"),
                        *("high_month", "deepest_share_of_peak", "deepest_month"),
                    ],
                    [extremes(k) for k in look],
                ),
            ),
            (
                "growth_of_1",
                ToonTable(
                    ["month", *look],
                    [
                        [
                            month_label(int(c.months[i])),
                            *(round(float(c.wealth[k][i]), 2) for k in look),
                        ]
                        for i in marks
                    ],
                ),
            ),
        ],
        {
            "buy_and_hold_end_value": float(c.wealth["buy_and_hold"][-1]),
            "managed_end_value": float(c.wealth["managed"][-1]),
        },
        [
            (
                "The managed series of Table I. The text calls the cumulative returns nominal (p. 1618), "
                "so the Treasury bill return is added to both excess returns before compounding."
            ),
            (
                "One-year returns are the sum of 12 monthly excess returns, the mean times 12. That they "
                "are excess returns is a reading: only the cumulative returns are called nominal."
            ),
        ],
        (
            "Both lines of the top panel, the 1932 low of the market at about 0.16 of its peak and the "
            "1942 low of the managed series near 0.44 look the same as on the page."
        ),
        ToonTable(
            [
                *("month", "value_buy_and_hold", "value_managed", "year_buy_and_hold"),
                *("year_managed", "share_of_peak_buy_and_hold", "share_of_peak_managed"),
            ],
            [
                [
                    month_label(int(m)),
                    *(round(float(c.wealth[k][i]), 4) for k in look),
                    *(round(float(c.one_year[k][i]), 4) for k in look),
                    *(round(float(c.drawdown[k][i]), 4) for k in look),
                ]
                for i, m in enumerate(c.months)
            ],
        ),
    )


CAP_LOOK = {
    "unrestricted": ("Unrestricted", GREY, "", 2.4),
    "leverage_1.5": ("Leverage <= 1.5", BLUE, "8 5", 2.0),
    "no_leverage": ("Leverage <= 1", ORANGE, "2 3", 2.6),
}


def gain_panel(u: fig.UtilityFigure, reading: str, title: str, short_label: bool = False) -> Panel:
    grid = np.linspace(0.02, 1.5, 149)
    lines = [
        Line(
            name, grid, np.array([u.gain(reading, float(t), cap) for t in grid]), color, dash, width
        )
        for cap, (name, color, dash, width) in CAP_LOOK.items()
    ]
    return Panel(
        title,
        *((0, 1.5), (-20, 100), ticks([0, 0.2, 0.4, 0.6, 0.8, 1, 1.2, 1.4])),
        ticks([-20, 0, 20, 40, 60, 80, 100]),
        "target buy-and-hold weight" + ("" if short_label else ", mu / (gamma sigma^2)"),
        lines=lines,
    )


def gain_table(u: fig.UtilityFigure) -> ToonTable:
    return ToonTable(
        [
            "target_weight",
            "risk_aversion",
            *(f"{r}__{cap}" for r in fig.READINGS for cap in CAP_LOOK),
        ],
        [
            [
                *(t, round(u.gamma_at_one / t, 2)),
                *(round(u.gain(r, t, cap), 2) for r in fig.READINGS for cap in CAP_LOOK),
            ]
            for t in fig.TARGETS
        ],
    )


def gain_values(u: fig.UtilityFigure, reading: str = fig.READING) -> dict[str, float]:
    """The quantities that the text prints (pp. 1621 and 1627)."""
    return {
        "gain_unrestricted": u.gain(reading, 1.0, "unrestricted"),
        "gamma_at_target_1.0": u.gamma_at_one,
        "gain_cap_1.5_target_1.0": u.gain(reading, 1.0, "leverage_1.5"),
        "gain_cap_1_target_0.6": u.gain(reading, 0.6, "no_leverage"),
        "gain_from_sharpe_ratios": fig.sharpe_gain(u.sharpe, u.appraisal),
    }


def _figure_four(data: dict[str, FamilyData]) -> Figure:
    u = fig.figure_four(data)
    readings = {r: gain_values(u, r) for r in fig.READINGS}
    bound = fig.most_unrestricted_gain(u.f, u.relative[fig.READING])
    printed_bound = fig.sharpe_ratio_bound("0.42", "0.51")
    return Figure(
        "4",
        figure_svg(
            "figure-4",
            "Percentage utility gain from volatility timing over the target buy-and-hold weight",
            [
                gain_panel(
                    u, "equal_volatility", "Gain in percent, timed portfolio at equal volatility"
                ),
                gain_panel(
                    u, "raw_variance", "Gain in percent, raw realized variance in the weight"
                ),
            ],
            columns=2,
            height=360,
        ),
        [
            (
                "readings",
                ToonTable(
                    ["quantity", "printed_page", *fig.READINGS],
                    [
                        [q, page, *(round(v[q], 2) for v in readings.values())]
                        for q, page in (
                            ("gain_unrestricted", 1627),
                            ("gain_cap_1.5_target_1.0", 1627),
                            ("gain_cap_1_target_0.6", 1627),
                        )
                    ],
                ),
            ),
            (
                "highest_possible_unrestricted_gain",
                ToonTable(
                    ["from", "gain_pct"],
                    [
                        ["these data, any scale of the timed weight", round(bound, 2)],
                        ["the Sharpe ratios 0.42 and 0.51 of Table II", round(printed_bound, 2)],
                    ],
                ),
            ),
            ("gain_pct", gain_table(u)),
        ],
        readings[fig.READING],
        [
            *(f"{k}: {v}." for k, v in fig.READINGS.items()),
            (
                "The paper does not say how sigma_t^2 is brought to the scale of sigma^2. The first reading "
                "is compared with the text. The second one is shown beside it: without a limit it loses "
                "utility, because months of very low variance get very large weights, so it cannot be "
                "what is plotted. No number of the text passes under one reading and fails under the other."
            ),
            (
                "Proven: the 60 percent without a limit cannot come from the printed formula on these "
                "returns. For any scale of the timed weight the gain is at most the squared ratio of the "
                f"two Sharpe ratios less one, {bound:.1f} percent here and at most {printed_bound:.1f} "
                "percent from the Sharpe ratios that Table II prints, over their whole rounding range. "
                "What the authors computed instead is unknown."
            ),
            (
                "The 65 percent of Section I.D follows from rounded numbers: (0.34 / 0.42)^2 is 65.5 "
                f"percent, with the appraisal ratio of the text (p. 1620). Unrounded it is "
                f"{readings[fig.READING]['gain_from_sharpe_ratios']:.1f} percent."
            ),
        ],
        (
            "Shape: the same. The line without a limit is flat, the capped lines start on it, dip near "
            "0.3 and 0.5, recover and then fall towards zero. Level: the paper's lines are higher, "
            "by about 15 points without a limit."
        ),
    )


def _figure_five(data: dict[str, FamilyData], cape: dict[int, float], pin: PinnedFile) -> Figure:
    v = fig.figure_five(data, cape)
    years = np.arange(1, fig.VAR_MONTHS + 1) / 12

    def panel(title: str, attribute: str, low: float, high: float, marks: list[float]) -> Panel:
        band = [
            Line(
                "bootstrapped 95 percent band" if i == 0 else "",
                years,
                getattr(b, attribute),
                LIGHT,
                "6 4",
                1.3,
            )
            for i, b in enumerate((v.low, v.high))
        ]
        return Panel(
            title,
            *((0, 3), (low, high), ticks([0.5, 1, 1.5, 2, 2.5, 3]), ticks(marks)),
            "years after the shock",
            lines=[*band, Line("response", years, getattr(v.point, attribute), BLUE, width=2)],
        )

    steps = (1, 2, 3, 6, 9, 12, 18, 24, 36)
    return Figure(
        "5",
        figure_svg(
            "figure-5",
            "Responses of expected variance, expected return and portfolio weight to a variance shock",
            [
                panel("E[Var], first month = 1", "variance", -0.5, 1, [-0.5, 0, 0.5, 1]),
                panel("E[R], fraction a year", "mean", -0.06, 0.12, [-0.05, 0, 0.05, 0.1]),
                panel("Portfolio weight, change", "weight", -1, 0.5, [-1, -0.5, 0, 0.5]),
            ],
            columns=3,
            height=280,
        ),
        [
            (
                "responses",
                ToonTable(
                    [
                        *("month", "variance", "variance_low", "variance_high", "mean", "mean_low"),
                        *("mean_high", "weight", "weight_low", "weight_high", "weight_one_lag"),
                    ],
                    [
                        [
                            h,
                            *(
                                round(float(getattr(b, a)[h - 1]), 4)
                                for a in ("variance", "mean", "weight")
                                for b in (v.point, v.low, v.high)
                            ),
                            round(float(v.one_lag.weight[h - 1]), 4),
                        ]
                        for h in steps
                    ],
                ),
            ),
            (
                "autocorrelation_of_log_variance_12_months",
                ToonTable(
                    ["source", "value"],
                    [
                        ["implied by the VAR", round(v.var_autocorrelation_12, 4)],
                        ["sample", round(v.sample_autocorrelation_12, 4)],
                    ],
                ),
            ),
        ],
        {
            "weight_fall_on_impact": -100 * float(v.point.weight[0]),
            "months_weight_below_average": float(fig.months_below(v.point.weight)),
            "sample_autocorrelation_12_months": v.sample_autocorrelation_12,
        },
        [
            (
                f"Monthly VAR of log realized variance, the excess market return and log CAPE, "
                f"{month_label(int(v.months[0]))} to {month_label(int(v.months[-1]))}, N {v.months.size}. "
                "One-standard-deviation shock to variance, ordered first so that it moves the two others "
                "in the same month (p. 1632). CAPE in logs follows the drafts of 2015 (p. 14) and 2016 (p. 13)."
            ),
            (
                "The paper gives two lag counts: the text says one (p. 1631) and the figure note "
                f"two (p. 1632). The note is used. With one lag the weight falls by "
                f"{-100 * v.one_lag.weight[0]:.1f} percent on impact."
            ),
            (
                "The weight is E[R] / Var relative to its average, with the sample mean return as average; "
                f"the expected variance is the exponential of the expected log. Bands: {fig.VAR_DRAWS} draws "
                f"of the residuals, seed {fig.VAR_SEED}."
            ),
        ],
        (
            "The variance and the weight have the same shape, and the weight starts a little over 40 "
            "percent down on the page too. The paper's weight recovers more slowly in the first half "
            "year and its bands are wider. The expected return differs: the paper's line starts slightly "
            "above zero and the one here slightly below, both far inside the bands."
        ),
        inputs=(pin,),
    )


def _figure_six(data: dict[str, FamilyData]) -> Figure:
    weights = {n: r.weights for n, r in table_two(data, {}, columns=fig.HORIZON_SETS).items()}
    result = fig.figure_six(data, weights)
    names = {"Mkt": "Market", "FF3": "Fama-French", "FF3 Mom": "Fama-French + Momentum"}
    years = np.array(fig.HORIZONS) / 12
    x_ticks = ticks([0.5, 1, 1.5, 2, 2.5])
    panels = []
    for n, r in result.items():
        alpha, se = (np.array([getattr(p, a) for p in r.own]) for a in ("alpha", "alpha_se"))
        panels += [
            Panel(
                f"Alpha, percent a year: {names[n]}",
                *((1 / 12, 2.5), (-3, 8), x_ticks, ticks([0, 5])),
                "years between rebalancings",
                lines=[
                    Line("90 percent band", years, alpha - fig.Z_90 * se, LIGHT, "6 4", 1.3),
                    Line("", years, alpha + fig.Z_90 * se, LIGHT, "6 4", 1.3),
                    Line("blocks from the first month of the sample", years, alpha, BLUE, width=2),
                    Line(
                        *("blocks from 1927-01", years, np.array([p.alpha for p in r.common])),
                        *(ORANGE, "3 3", 1.6),
                    ),
                ],
            ),
            Panel(
                f"Appraisal ratio: {names[n]}",
                *((1 / 12, 2.5), (-0.15, 1), x_ticks, ticks([0, 0.2, 0.4, 0.6, 0.8, 1])),
                "years between rebalancings",
                lines=[
                    Line(
                        *("blocks from the first month of the sample", years),
                        *(np.array([p.appraisal for p in r.own]), BLUE, "", 2),
                    ),
                    Line(
                        *("blocks from 1927-01", years, np.array([p.appraisal for p in r.common])),
                        *(ORANGE, "3 3", 1.6),
                    ),
                ],
            ),
        ]
    return Figure(
        "6",
        figure_svg("figure-6", "Alpha and appraisal ratio by rebalancing period", panels, 2, 240),
        [
            (
                "horizons",
                ToonTable(
                    [
                        *("portfolio", "blocks_from", "months_held", "N", "alpha", "alpha_se"),
                        *("appraisal_ratio", "different_from_zero_10pct"),
                    ],
                    [
                        [
                            *(n, start, p.horizon, p.n, round(p.alpha, 2), round(p.alpha_se, 2)),
                            *(round(p.appraisal, 3), p.significant),
                        ]
                        for n, r in result.items()
                        for start, points in (("first month", r.own), ("1927-01", r.common))
                        for p in points
                    ],
                ),
            ),
            (
                "significant_without_a_gap_up_to_months",
                ToonTable(
                    ["portfolio", "blocks_from_first_month", "blocks_from_1927-01"],
                    [
                        [n, fig.significant_up_to(r.own), fig.significant_up_to(r.common)]
                        for n, r in result.items()
                    ],
                ),
            ),
        ],
        {"market_alpha_significant_up_to_months": float(fig.significant_up_to(result["Mkt"].own))},
        [
            (
                "Eq. 6 (p. 1633): the weight is c / RV of the month before the block, held for the whole "
                "block; blocks do not overlap, returns compound within a block, and alpha and the "
                "appraisal ratio are annualized. c gives the managed blocks the volatility of the "
                "unmanaged ones. Robust standard errors, 90 percent bands."
            ),
            (
                "The paper does not say in which month the first block starts. The blocks here start with "
                "the sample of each portfolio in Tables I and II. The dotted line starts all blocks in "
                "1927-01, the first month of the momentum portfolio. With few blocks the start matters."
            ),
            (
                "The two lower right panels of the paper, Fama-French and Fama-French + Momentum, show the "
                "same line, and its first point near 0.7 is the 0.69 of the momentum portfolio in Table II, "
                "not the 0.50 of Fama-French. So the Fama-French panel looks like a copy (seen on the page)."
            ),
            (
                "The text says that the market alpha differs from zero at 10 percent for up to 18 months. "
                "On the paper's own plot the lower band is below zero at 6 and at 18 months, as "
                "it is here with blocks from 1927-01."
            ),
        ],
        (
            "Fama-French + Momentum looks the same. For the market the dotted line, with blocks from "
            "1927-01, follows the paper's line and the solid one does not, so the authors' blocks "
            "probably started there (likely, not stated in the paper)."
        ),
    )


FIGURE_SEVEN = [
    (
        "simulated models",
        (
            "habits (Campbell and Cochrane 1999), rare disasters (Wachter 2013), long-run risk (Bansal "
            "and Yaron 2004) and intermediaries (He and Krishnamurthy 2013), each with the calibration of "
            "its own paper (p. 1639)"
        ),
    ),
    (
        "solution",
        (
            "a numerical solution of each model for prices and returns: a fixed point on a grid for the "
            "habits model, differential equations for rare disasters and intermediaries, and a "
            "log-linear solution for long-run risk"
        ),
    ),
    (
        "simulation",
        (
            "1,000 samples of 100 years per model with returns inside each month, so that a realized "
            "variance exists. The paper does not print the time step or the seed"
        ),
    ),
    (
        "comparison",
        (
            "histograms of alpha, appraisal ratio and the slope of eq. 14. The text prints one number, "
            "0.2 percent of the long-run risk samples match the data (p. 1639)"
        ),
    ),
    (
        "judgement",
        (
            "four separate model projects, each to be checked against its own paper first. The method of "
            "this tool for alpha and the appraisal ratio could then be used unchanged"
        ),
    ),
]


def _figure_seven() -> Figure:
    return Figure(
        "7",
        None,
        [("what_it_would_take", ToonTable(["part", "detail"], [list(r) for r in FIGURE_SEVEN]))],
        method=["Not built. The figure shows simulated equilibrium models, not data."],
    )


# ---------------------------------------------------------------- all figures

_BUILDERS: dict[str, Callable[[dict[str, FamilyData]], Figure]] = {
    "1": _figure_one,
    "2": _figure_two,
    "3": _figure_three,
    "4": _figure_four,
    "6": _figure_six,
}


def build_figure(id: str, data: dict[str, FamilyData], refresh: bool = False) -> Figure:
    if id == "5":
        pin = shiller.CAPE_FILE
        return _figure_five(data, load_cape(pin, refresh), pin)
    return _figure_seven() if id == "7" else _BUILDERS[id](data)


def count_checks(checks: list[TextCheck]) -> dict[str, int]:
    return {
        "numbers_in_the_text": len(checks),
        "passed": sum(c.passed for c in checks),
        "failed": sum(not c.passed for c in checks),
        "same_round_number": sum(c.same_round_number for c in checks),
    }


RULE = (
    "PASS means that the value rounded to the printed decimals is the printed number, with no "
    "tolerance. The text prints most of these as round numbers (about, around). same_round_number "
    "says whether the value gives that number when it is rounded as coarsely; it decides nothing"
)


def replicate_figure(
    id: str,
    svg: str | None = None,
    series: bool = False,
    refresh: bool = False,
    full: bool = False,
) -> tuple[str, int]:
    """Render one figure in TOON, and write its drawing to `svg` if given. `series` prints the
    months of figures 2 and 3, the first 10 of a long series unless `full`."""
    families = {"1": ("ff3",), "3": ("ff3",), "4": ("ff3",), "5": ("ff3",), "6": ("ff3", "mom")}
    pins = {
        f: p
        for f, p in table_one_pins().items()
        if id != "7" and f in families.get(id, ("ff3", "mom", "ff5"))
    }
    figure = build_figure(id, load_families(pins, refresh), refresh)
    if series and figure.series is None:
        flag = "--full" if full else "--series"
        raise AxiError("usage", f"{flag} needs --figure 2 or --figure 3", EXIT_USAGE)
    if svg is not None:
        write_svg(figure, svg)
    checks = figure.checks
    failed = any(not c.passed for c in checks)
    files = [*(p for pair in pins.values() for p in pair), *figure.inputs]
    items: list[tuple[str, Any]] = [
        ("vintage", int(VINTAGE)),
        ("source", "; ".join([SOURCE, *([CAPE_SOURCE] if figure.inputs else [])])),
        ("paper", PAPER),
        ("figure", int(id)),
        ("title", TITLES[id]),
        ("page", figure.page),
        *(
            [
                ("text_numbers", ToonTable(CHECK_COLUMNS, [check_row(c) for c in checks])),
                ("rule", RULE),
                ("summary", count_checks(checks) | {"exit": EXIT_MISMATCH if failed else 0}),
            ]
            if checks
            else [("text_numbers", "none: the text prints no number for this figure")]
        ),
        ("plotted_lines", BY_EYE),
        *([("compare_by_eye", figure.by_eye)] if figure.by_eye else []),
        *figure.tables,
        *(series_items("series", figure.series, full) if series and figure.series else []),
        ("method", figure.method),
        *([("look_ahead", LOOK_AHEAD)] if id in ("3", "4", "6") else []),
        *([("svg", svg)] if svg is not None else []),
        (
            "inputs",
            ToonTable(
                ["id", "vintage", "url", "sha256"],
                [[p.id, int(p.vintage), p.url, p.sha256] for p in files],
            ),
        ),
        (
            "help",
            [
                *([] if svg or figure.svg is None else ["add `--svg FILE` to write the drawing"]),
                *(
                    ["add `--series` for every month"]
                    if figure.series is not None and not series
                    else []
                ),
                "run `ff-axi replicate moreira-muir --report` for all figures in one page",
            ],
        ),
    ]
    return encode(items), EXIT_MISMATCH if failed else 0


def write_svg(figure: Figure, path: str) -> None:
    if figure.svg is None:
        raise AxiError(
            "usage", f"Figure {figure.id} is not built, so it has no drawing", EXIT_USAGE
        )
    try:
        Path(path).write_text(standalone(figure.svg), encoding="utf-8")
    except OSError as exc:
        raise AxiError(
            "svg_not_writable", f"cannot write {path}: {exc.strerror or exc}", EXIT_DATA
        ) from exc
