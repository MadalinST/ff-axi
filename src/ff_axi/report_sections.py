"""Report sections on the state of every table and figure, the drafts, the figures and Tables IV
and V up to today. Plain data in, rows of text out; report.py turns them into blocks.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from decimal import Decimal

from . import evidence
from .figure_report import FIGURES, TITLES, Figure, TextCheck, build_figure
from .moreira_muir import FamilyData
from .mve import MVE, table_two
from .replicate import FAIL, PASS, TABLES, Cell, Replication, round_to
from .toon import Table as ToonTable

CERTAINTY = ("proven", "likely", "unknown")

# What stands between this replication and the print, in words; the numbers come from the cells.
WHY_TABLE = {
    "I": (
        "The French files of mid-2015 are not archived, and the older and newer ones differ by about "
        "the size of the misses. All market cells match."
    ),
    "II": (
        "The market column matches. The printed FF3 and FF3 Mom columns need other weights than the "
        "full-sample ones; the five-factor columns need other input files."
    ),
    "III": "Only RMW and CMA differ, from the five-factor files as in Table I.",
    "IV": (
        "Printed values that do not agree with each other: two alphas in opposite order in Tables "
        "IV and V, a turnover that repeats another row and a mean return that the paper's other "
        "numbers rule out. The two capped rows are slightly low, cause open."
    ),
    "V": (
        "Small misses. Two baseline ratios do not agree with the paper's own Tables I and II. The "
        "capped rows and the 99th percentile are open."
    ),
    "VI": "The same portfolios as in Table II, with the same causes.",
    "VII": (
        "The authors' component also holds factors that are not public, and the five-factor files "
        "differ."
    ),
}
WHY_FIGURE = {
    "1": "Plot only. By eye all bars look the same.",
    "2": "Plot only. By eye the same; the currency carry line is missing, its data is not public.",
    "3": "By eye the same. The text prints round numbers, and both end values round to them.",
    "4": (
        "Proven: the printed formula cannot give 60 percent without a limit on these returns. The 65 "
        "percent comes from rounded ratios (likely). The capped lines have the paper's shape at a lower "
        "level. What the authors computed instead is unknown."
    ),
    "5": (
        "The shape of the weight is the same. The text says one lag and the note two; with one lag the "
        "fall rounds to the number of the text. The 12 months are printed as a rough number."
    ),
    "6": (
        "Fama-French + Momentum looks the same, and the market does with blocks from 1927-01. The 18 "
        "months of the text do not agree with the paper's own plot either."
    ),
    "7": "Not built: four simulated equilibrium models.",
}
# How sure the cause is for each number of the text that differs.
CERTAINTY_TEXT = {
    "buy_and_hold_end_value": "likely",
    "managed_end_value": "likely",
    "gain_unrestricted": "proven",
    "gain_cap_1.5_target_1.0": "unknown",
    "gain_cap_1_target_0.6": "unknown",
    "gain_from_sharpe_ratios": "likely",
    "weight_fall_on_impact": "likely",
    "months_weight_below_average": "likely",
    "market_alpha_significant_up_to_months": "unknown",
}


@dataclass(frozen=True)
class FigureSet:
    figures: list[Figure]

    @property
    def checks(self) -> list[TextCheck]:
        return [c for f in self.figures for c in f.checks]


def build_figures(r: Replication, refresh: bool) -> FigureSet:
    return FigureSet([build_figure(i, r.data, refresh) for i in FIGURES])


def _distance(cells: list[Cell], units: Callable[[Cell], int | None]) -> tuple[str, str, str]:
    """(cells off by one unit, largest miss in units, its cell), or dashes."""
    misses = [(u, c.target) for c in cells if c.status == FAIL and (u := units(c)) is not None]
    if not misses:
        return "0", "-", "-"
    top, t = max(misses, key=lambda m: m[0])
    where = " ".join(x for x in (t.panel, t.column, t.statistic) if x)
    return str(sum(u == 1 for u, _ in misses)), str(top), where


STATE_HEADER = [
    *("part", "page", "numbers compared", "match", "differ", "off by one unit"),
    *("largest miss, units", "where", "cause proven", "cause likely", "cause unknown", "why"),
]


def state_rows(
    r: Replication,
    figures: FigureSet,
    certainty: dict[str, str],
    units: Callable[[Cell], int | None],
) -> list[list[str]]:
    """One row per table and per figure. `certainty` maps a reason code to proven, likely, unknown."""
    rows = []
    for name in TABLES:
        own = [c for c in r.cells if c.target.table == name and c.status in (PASS, FAIL)]
        failed = [c for c in own if c.status == FAIL]
        causes = [certainty[c.reason] for c in failed if c.reason]
        pages = "/".join(dict.fromkeys(str(c.target.page) for c in own))
        rows.append(
            [
                *(f"Table {name}", pages, str(len(own)), str(len(own) - len(failed))),
                *(str(len(failed)), *_distance(own, units)),
                *(str(causes.count(k)) for k in CERTAINTY),
                WHY_TABLE[name],
            ]
        )
    for f in figures.figures:
        checks = f.checks
        failed_checks = [c for c in checks if not c.passed]
        misses = [(text_units(c), c.target.quantity) for c in failed_checks]
        top = max(misses, default=None)
        counts = ["-"] * 3
        if failed_checks:
            causes = [CERTAINTY_TEXT.get(c.target.quantity, "unknown") for c in failed_checks]
            counts = [str(causes.count(k)) for k in CERTAINTY]
        rows.append(
            [
                f"Figure {f.id}",
                str(f.page),
                str(len(checks)) if checks else "by eye",
                *(
                    [str(len(checks) - len(failed_checks)), str(len(failed_checks))]
                    if checks
                    else "--"
                ),
                str(sum(u == 1 for u, _ in misses)) if checks else "-",
                *((str(top[0]), top[1]) if top else ("-", "-")),
                *counts,
                WHY_FIGURE[f.id],
            ]
        )
    return rows


def text_units(c: TextCheck) -> int:
    """Distance in units of the last printed digit, as for the table cells."""
    return int(abs(c.reproduced - c.target.published).scaleb(c.target.decimals))


# ------------------------------------------------------------------ the drafts


@dataclass(frozen=True)
class Evidence:
    forecast: ToonTable
    forecast_counts: dict[str, int]  # model -> equal numbers out of seven
    contradictions: ToonTable
    weights: ToonTable


def _rounded(value: float, text: str) -> str:
    return str(round_to(value, max(-Decimal(text).as_tuple().exponent, 0)))


def build_evidence(data: dict[str, FamilyData], r: Replication) -> Evidence:
    models = ("ar3_log_variance", "ar1_log_variance")
    got = {m: evidence.forecast_statistics(data["ff3"], m) for m in models}
    table_v = {
        "alpha": "3.85",
        "alpha_se": "1.36",
    }
    forecast = [
        [s, text, table_v.get(s, "-"), *(_rounded(got[m][s], text) for m in models)]
        for s, text in evidence.DRAFT_FORECAST.items()
    ]
    counts = {
        m: sum(_rounded(got[m][s], t) == t for s, t in evidence.DRAFT_FORECAST.items())
        for m in models
    }
    printed = {
        (t.column, t.statistic): str(t.published)
        for t in r.targets
        if (t.table, t.panel) == ("II", "A")
    }
    checks = evidence.weight_checks(
        printed,
        table_two(data, {}),
        table_two(data, {}, mve=replace(MVE, weight_months="from_1986")),
    )

    def span(i: evidence.Interval, digits: int = 2) -> str:
        return f"{i.low:.{digits}f} to {i.high:.{digits}f}"

    return Evidence(
        ToonTable(["statistic", "draft", "Table V", "AR(3)", "AR(1)"], forecast),
        counts,
        ToonTable(
            ["printed numbers", "they imply", "printed", "disagreement", "how"],
            [
                [
                    *(c.what, span(c.implied, 3), c.printed_text),
                    *("proven" if c.proven else "not proven", c.detail),
                ]
                for c in evidence.contradictions()
            ],
        ),
        ToonTable(
            [
                *("portfolio", "volatility implied by the printed RMSE and R2"),
                *("full-sample weights (used)", "weights from 1986 (not used)"),
                "full-sample weights possible",
            ],
            [
                [
                    *(w.portfolio, span(w.printed), f"{w.full_sample:.2f}", f"{w.from_1986:.2f}"),
                    "yes" if w.full_sample_fits else "no",
                ]
                for w in checks
            ],
        ),
    )


def figure_heading(f: Figure) -> str:
    return f"Figure {f.id} (p. {f.page}): {TITLES[f.id]}"
