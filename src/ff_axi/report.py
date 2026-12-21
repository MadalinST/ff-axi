"""`ff-axi replicate moreira-muir --report`: the side-by-side report.

REPORT.md and REPORT.html are two renderings of one list of blocks, built from the
same cells that the command prints. The files hold no clock time, path or host name,
so the same inputs always give the same bytes.
"""

from __future__ import annotations

import hashlib
import html
import os
import re
from collections.abc import Iterator
from contextlib import suppress
from dataclasses import dataclass, replace
from decimal import Decimal
from pathlib import Path
from typing import Any

from . import evidence
from . import extension as ext_mod
from . import extension_timing as xt
from .ballast import (
    BOTH,
    CAUSES,
    CONVENTIONS,
    DATA,
    LATER,
    UNKNOWN,
    BallastCell,
    compare_ballast,
)
from .common_volatility import average_variance, table_seven
from .data import month_label
from .errors import EXIT_DATA, AxiError
from .figure_report import CHECK_COLUMNS, RULE, check_row, count_checks
from .mve import MVE, table_two
from .replicate import (
    BAB_REASON,
    COMMON_METHOD,
    FAIL,
    LOOK_AHEAD,
    MVE_METHOD,
    NOT_IMPLEMENTED,
    NOT_REPLICABLE,
    PAPER,
    PARITY_METHOD,
    PASS,
    REASONS,
    RECESSION_METHOD,
    SOURCE,
    STATUSES,
    TABLES,
    TIMING_METHOD,
    VINTAGE,
    Cell,
    Replication,
    Target,
    common_values,
    compare,
    compute,
    count_statuses,
    mve_panels,
    mve_values,
    not_computed,
    round_to,
    summarize,
)
from .report_sections import (
    STATE_HEADER,
    FigureSet,
    build_evidence,
    build_figures,
    figure_heading,
    state_rows,
)
from .shiller import SOURCE as CAPE_SOURCE
from .toon import Table as ToonTable
from .toon import encode, scalar

DEFAULT_DIR = "replication/moreira-muir"
COMMAND = "uv run ff-axi replicate moreira-muir --report"
NBER = "https://www.nber.org/papers/w22208"
JF = "https://doi.org/10.1111/jofi.12513"
ISSUES = "https://github.com/MadalinST/ff-axi/issues"
BALLAST_HEADING = "Comparison with the public replication ballast"
OPEN_HEADING = "Open differences"
NOT_COMPUTED_TEXT = "not computed"

TITLES = {
    "I": "Volatility-managed factors",
    "II": "Volatility-managed mean-variance efficient portfolios",
    "III": "Recession betas",
    "IV": "Trading costs of volatility timing, market factor",
    "V": "Volatility timing and leverage, market factor",
    "VI": "Alphas with a risk parity control",
    "VII": "Scaling by a common volatility",
}
PANEL_TITLES = {
    ("I", "A"): "Panel A: one regressor",
    ("I", "B"): "Panel B: with the Fama-French three factors as controls",
    ("II", "A"): "Panel A: full sample",
    ("II", "B 1926-1955"): "Panel B: subsample 1926-1955",
    ("II", "B 1956-1985"): "Panel B: subsample 1956-1985",
    ("II", "B 1986-2015"): "Panel B: subsample 1986-2015",
    ("V", "A"): "Panel A: performance and weights",
    ("V", "B 1986-2012"): "Panel B: options, 1986-2012",
}
STATISTICS = {
    "alpha": "alpha, percent a year",
    "alpha_se": "standard error of alpha",
    "beta": "slope on the unmanaged factor",
    "beta_se": "standard error of beta",
    "N": "months",
    "R2": "R squared",
    "RMSE": "residual error, monthly x 12",
    "original_sharpe": "Sharpe ratio, unmanaged",
    "managed_sharpe": "Sharpe ratio, managed",
    "appraisal_ratio": "appraisal ratio",
    "beta0": "beta outside recessions",
    "beta0_se": "its standard error",
    "beta1_rec": "change of beta in recessions",
    "beta1_rec_se": "its standard error",
    "abs_dw": "mean absolute monthly change in weight",
    "mean_return_pct": "mean return, percent a year",
    "alpha_pct": "alpha, percent a year",
    "alpha_1bps": "alpha after a cost of 1 bp",
    "alpha_10bps": "alpha after a cost of 10 bps",
    "alpha_14bps": "alpha after a cost of 14 bps",
    "breakeven_bps": "break-even cost, bps",
    "sharpe": "Sharpe ratio",
    "w_p50": "weight, median",
    "w_p75": "weight, 75th percentile",
    "w_p90": "weight, 90th percentile",
    "w_p99": "weight, 99th percentile",
}

# Reason code of a FAIL cell -> (status of the cause, further notes, what would settle it).
# The status never claims more than METHOD.md supports.
_FRENCH_FILES = (
    "The French files that the authors downloaded in mid-2015 would settle these cells. They are "
    "not archived."
)
_NOT_KNOWN = "Not known. No public source found so far explains these cells."
FAIL_GROUPS = {
    "vintage_drift": ("likely", (), _FRENCH_FILES),
    "vintage_drift_inferred": ("likely", (), _FRENCH_FILES),
    "mve_weights_from_last_subsample": (
        "likely",
        (),
        (
            "The months behind the authors' FF3 weights would settle these cells. Until then the "
            "full-sample weights that the paper describes are kept."
        ),
    ),
    "five_factor_inputs_differ": (
        "proven",
        (
            (
                "Proven is only that the pinned files cannot give these ratios. Why the authors' "
                "inputs differ is likely only."
            ),
        ),
        _FRENCH_FILES,
    ),
    "five_factor_inputs_inferred": ("likely", (), _FRENCH_FILES),
    "option_panel_unexplained": ("unknown", (), _NOT_KNOWN),
    "paper_alpha_swap": (
        "proven",
        (),
        (
            "No other data: it appears to be a transposition in the printed table. The cells stay "
            "FAIL, because the printed table is the target."
        ),
    ),
    "paper_turnover_repeated": (
        "likely",
        (),
        (
            "No other data: the turnover in the 50 percent leverage row appears to repeat the "
            "no-leverage row. The cells stay FAIL, because the printed table is the target."
        ),
    ),
    "paper_sharpe_inconsistent": (
        "proven",
        (),
        "No other data: the paper's own Table II prints the value reproduced here.",
    ),
    "paper_mean_return_inconsistent": (
        "proven",
        (
            (
                "Proven is that the printed numbers do not agree with each other, if all are from "
                "the same months. How the 9.47 came about is not known; a copy from or to the "
                "expected-variance row is possible."
            ),
        ),
        "No data can give all these printed numbers at once.",
    ),
    "paper_rounded_breakeven": (
        "likely",
        (),
        "No other data: the other break-even numbers follow from unrounded or rounded inputs alike.",
    ),
    "paper_appraisal_inconsistent": (
        "proven",
        (),
        (
            "No other data: the paper's own Table II prints 0.33 for the same ratio, and Table I "
            "implies it."
        ),
    ),
    "revision_sized": ("likely", (), _FRENCH_FILES),
    "revision_opposite": (
        "unknown",
        (
            (
                "The HML and Mom numbers of Table I Panel A stand unchanged since the draft of "
                "2015-11-23, so the authors' files are older than that day. A release between the two "
                "archived ones is the natural candidate, and none is archived."
            ),
        ),
        _NOT_KNOWN,
    ),
    "common_component_unproven": (
        "unknown",
        (),
        (
            "The loadings of the authors' component and the factors in it would settle these cells. "
            "The table headed 'scaled by' shows how the average that footnote 15 names would do."
        ),
    ),
    "mve_weights_differ": (
        "unknown",
        (
            (
                "The slides of 2016-02-04 (p. 9) print this column already. The draft of 2015-11-23 "
                "has another portfolio of the same four factors (Table 1, p. 38: RMSE 25.34, R2 0.33), "
                "so the authors changed its weights between the two, without saying how."
            ),
            (
                "The misses in Table VI have the sign of those in Table II and about their size, so they "
                "come with the portfolio and not with the risk parity control."
            ),
        ),
        (
            "How the weights of the two MVE portfolios with data from 1926 were made would settle "
            "these cells."
        ),
    ),
    "capped_rows_unexplained": ("unknown", (), _NOT_KNOWN),
    "unexplained": (
        "unknown",
        (
            (
                "Table IV, mean returns of realized vol and expected variance: 0.10 and 0.06 high here, "
                "with the printed values unchanged since the draft of 2015-11-23. The "
                "expected-variance row prints the same 9.47 as the baseline."
            ),
            "Table V, 99th percentile of the baseline weight: no percentile rule tried gives 6.39.",
        ),
        _NOT_KNOWN,
    ),
}
# Reason code of a cell without a reproduced value -> what would settle it.
OPEN_GROUPS = {
    "fx_daily_data_not_public": "The daily currency carry data would close this gap.",
    "hxz_2015_vintage_not_archived": (
        "The 2015 files of Hou, Xue and Zhang would close this gap. Today's reconstructed files "
        "could only give a labelled approximation, not a replication."
    ),
    "option_data_proprietary": "The option portfolio returns would close this gap.",
    BAB_REASON: (
        "Nothing within this project: BAB is not from the French library, so it is not covered."
    ),
}

# (topic, the paper, the replication, evidence); the figures are rows of METHOD.md.
DEPARTURES = [
    (
        "Variance forecast, Tables IV and V",
        "An AR(1) for log variance (notes to both tables, pp. 1625-1626).",
        "An AR(3) on log variance.",
        (
            "The authors' drafts say 3 lags of realized log variance for this strategy (2015-11-23, "
            "p. 9; 2016-04-06, p. 55), and the AR(3) gives all seven numbers of their market column "
            "there. It matches 37 of 75 cells and the AR(1) 28. With the AR(1), none of the 15 "
            "expected-variance cells match."
        ),
    ),
    (
        "Subsamples, Table II Panel B",
        "Labels 1926-1955, 1956-1985 and 1986-2015 (p. 1622).",
        "Breaks after 1954-12 and 1984-12, one year earlier.",
        (
            "23 of 66 cells match against 18 with the labelled years. All six market cells match "
            "with the earlier breaks and one with the labelled years. Inferred from the numbers."
        ),
    ),
    (
        "Risk parity start, Table VI",
        "Volatility on a rolling three-year basis (p. 1630).",
        "The past months that exist, until 36 do; equal weights while fewer than two exist.",
        (
            "The printed N starts with the first months of the data, which leaves no room for "
            "a three-year start-up."
        ),
    ),
    (
        "Common component, Table VII",
        "First principal component of realized variance across all factors (p. 1630).",
        "The component of Mkt, SMB, HML and Mom only.",
        (
            "FX, ROE and IA have no public data. Leaving RMW and CMA out of the component gives "
            "16 matches of 30, and at most 12 with them in. Inferred from the numbers."
        ),
    ),
    (
        "Realized variance, all tables",
        "A sum of squared deviations over 22 days (eq. 2, p. 1616).",
        "The sample variance of the month's daily returns: divisor n - 1.",
        (
            "31 of 54 French-factor cells of Table I match, against 29 with divisor n and at most 15 for the sum "
            "of squared deviations. The drafts call it the variance of the past daily returns in the "
            "month (2015-11-23, p. 8; 2016-04-06, p. 6)."
        ),
    ),
]
INCONSISTENCY = (
    "Tables IV and V print two alphas in opposite order. For the realized-vol strategy, Table IV "
    "(p. 1625) prints an alpha of 3.85 and Table V (p. 1626) prints 3.30. For the "
    "expected-variance strategy it is the other way round: 3.30 in Table IV and 3.85 in Table V. "
    "The authors' 2015 draft agrees with Table V on expected variance. At least one cell of each "
    "pair must fail. Each strategy is computed once here, the same value is compared with both "
    "tables, and no label is swapped."
)

# --------------------------------------------------------------- blocks


@dataclass(frozen=True)
class Heading:
    level: int
    text: str


@dataclass(frozen=True)
class Para:
    text: str


@dataclass(frozen=True)
class Bullets:
    items: list[str]


@dataclass(frozen=True)
class Code:
    text: str


@dataclass(frozen=True)
class Grid:
    header: list[str]
    rows: list[list[str]]


@dataclass(frozen=True)
class PaperTable:
    """Columns across and statistics down, as printed; None where the paper has no cell."""

    columns: list[str]
    rows: list[tuple[str, list[Cell | None]]]


@dataclass(frozen=True)
class Svg:
    """A drawing that only the HTML shows; the Markdown names it and points to the HTML."""

    svg: str
    caption: str


Block = Heading | Para | Bullets | Code | Grid | PaperTable | Svg

LINES = ("published", "reproduced", "diff", "status", "cause")


def number(x: Decimal, sign: bool = False) -> str:
    """Printed decimals as in targets.csv, without a negative zero."""
    if x == 0:
        return f"{abs(x):f}"
    return f"{x:+f}" if sign else f"{x:f}"


def cell_line(c: Cell | None, line: str) -> str:
    if c is None:
        return "-"
    if line == "published":
        return number(c.target.published)
    if line == "reproduced":
        return NOT_COMPUTED_TEXT if c.reproduced is None else number(c.reproduced)
    if line == "diff":
        return "-" if c.diff is None else number(c.diff, sign=True)
    if line == "status":
        return c.status
    return f"`{c.reason}`" if c.reason else "-"


def paper_table(cells: list[Cell]) -> PaperTable:
    columns = list(dict.fromkeys(c.target.column for c in cells))
    at = {(c.target.statistic, c.target.column): c for c in cells}
    return PaperTable(
        columns, [(s, [at.get((s, n)) for n in columns]) for s in dict.fromkeys(s for s, _ in at)]
    )


def _cells_word(n: int) -> str:
    return f"{n} cell" if n == 1 else f"{n} cells"


def _status_text(cells: list[Cell]) -> str:
    return ", ".join(f"{n} {s}" for s, n in count_statuses(cells).items() if n)


def _page(cells: list[Cell]) -> str:
    return "/".join(dict.fromkeys(str(c.target.page) for c in cells))


def _panel(t: Target) -> str:
    return t.panel or "-"


def _not_covered(cells: list[Cell]) -> int:
    """NOT_REPLICABLE cells whose data is public but is not from the French library."""
    return sum(c.reason == BAB_REASON for c in cells)


def _summary(r: Replication) -> list[Block]:
    s = summarize(r.cells)
    covered = _not_covered(r.cells)
    rows = []
    for name in TABLES:
        own = [c for c in r.cells if c.target.table == name]
        count = count_statuses(own)
        rows.append([name, _page(own), str(len(own)), *(str(count[k]) for k in STATUSES)])
    total = count_statuses(r.cells)
    rows.append(["all", "-", str(len(r.cells)), *(str(total[k]) for k in STATUSES)])
    return [
        Heading(1, "Moreira and Muir (2017), replication report"),
        Para(
            f"{s['cells']} published cells: {s['computed']} computed, of which {s['passed']} PASS "
            f"and {s['failed']} FAIL; {s['not_replicable']} NOT_REPLICABLE and "
            f"{s['not_implemented']} NOT_IMPLEMENTED."
        ),
        Para(
            "PASS means that the reproduced value, rounded to the printed decimals, equals the "
            "published value exactly. There is no tolerance."
            + (" This is not a full replication." if s["exit"] else "")
        ),
        Para(
            f"{s['passed']} of the {s['computed']} computed cells match exactly. Of the "
            f"{s['not_replicable']} cells that are not computed, {s['not_replicable'] - covered} "
            f"need data that is not public and {covered} are BAB cells: BAB is not covered, because "
            "its data is from AQR and Frazzini and Pedersen and not from Kenneth French's library. "
            "Kenneth French's files change from release to release, and the version that the authors "
            "used in mid-2015 is not archived. Whether volatility management works in real time is "
            "debated; see Cederburg, O'Doherty, Wang and Yan (2020), "
            "doi:10.1016/j.jfineco.2020.04.015."
        ),
        Para(f"Corrections are welcome as GitHub issues: {ISSUES}"),
        Grid(["table", "page", "cells", *STATUSES], rows),
        Heading(2, "The paper and how to rerun this"),
        Bullets(
            [
                f"Paper: {PAPER}",
                f"The published Journal of Finance version is the only target: {JF}",
                (
                    f"Free NBER working paper: {NBER} - it is an earlier version and some of its "
                    "numbers differ, so a mismatch with it means nothing here."
                ),
                "Published values: `replication/moreira-muir/targets.csv`, with the page of each.",
                "Method and evidence: `replication/moreira-muir/METHOD.md`.",
            ]
        ),
        Para("This command rewrites both report files from the pinned inputs:"),
        Code(COMMAND),
        Heading(2, "Data vintage and checksums"),
        Para(f"CRSP vintage {VINTAGE}. Source: {SOURCE}. Each file is checked on every run."),
        Grid(["id", "SHA-256", "source URL"], [[p.id, f"`{p.sha256}`", p.url] for p in r.inputs]),
    ]


STATE_HEADING = "Where every table and figure stands"
FIGURES_HEADING = "The paper's figures"
EVIDENCE_HEADING = "What the authors' earlier versions show"


def _grid(t: ToonTable) -> Grid:
    return Grid(list(t.columns), [[_show(v) for v in row] for row in t.rows])


def _state(r: Replication, figures: FigureSet) -> list[Block]:
    """One row per table and figure: how many match, how far the rest are, and why."""
    certainty = {code: group[0] for code, group in FAIL_GROUPS.items()}
    s, count = summarize(r.cells), count_checks(figures.checks)
    causes = [certainty[c.reason] for c in r.cells if c.status == FAIL and c.reason]
    return [
        Heading(2, STATE_HEADING),
        Para(
            f"Tables: {s['passed']} of {s['computed']} computed cells match. Of the {s['failed']} that "
            f"differ, the cause is proven for {causes.count('proven')}, likely for "
            f"{causes.count('likely')} and unknown for {causes.count('unknown')}. Figures: the text "
            f"prints {count['numbers_in_the_text']} numbers for them, of which {count['passed']} match "
            f"exactly; {count['same_round_number']} give the printed number when rounded as coarsely "
            "as the text does."
        ),
        Para(
            "Proven: shown by the data or by the paper's own printed numbers. Likely: it fits the "
            "evidence, but is not shown to be true. Unknown: no cause found. A miss is counted in units "
            "of the last printed digit and is a FAIL whatever its size. Cells without public data are "
            "not counted here. A figure that is compared by eye has no pass or fail."
        ),
        Grid(STATE_HEADER, state_rows(r, figures, certainty, _units)),
    ]


def _figures(figures: FigureSet) -> list[Block]:
    out: list[Block] = [
        Heading(2, FIGURES_HEADING),
        Para(
            "The paper prints its figures as plots without their numbers, so the lines are compared by "
            "eye only and have no pass or fail. Open the page of the paper that is named with each figure next to "
            "the drawing here. The months are the paper's, to 2015-04, on the same archived files as "
            "the tables."
        ),
        Heading(3, "Numbers that the text prints about the figures"),
        Para(RULE + "."),
        _grid(ToonTable(CHECK_COLUMNS, [check_row(c) for c in figures.checks])),
    ]
    for f in figures.figures:
        out.append(Heading(3, figure_heading(f)))
        if f.svg is not None:
            out.append(Svg(f.svg, f"Figure {f.id} rebuilt; compare with p. {f.page} of the paper"))
        if f.by_eye:
            out.append(Para(f"By eye, against p. {f.page}: {f.by_eye}"))
        out.append(Bullets(f.method))
        for name, table in f.tables:
            out += [Para(f"`{name}`:"), _grid(table)]
        if f.inputs:
            out += [
                Para(f"Extra input: {CAPE_SOURCE}."),
                Grid(
                    ["id", "SHA-256", "source URL"],
                    [[p.id, f"`{p.sha256}`", p.url] for p in f.inputs],
                ),
            ]
    return out


def _evidence(r: Replication) -> list[Block]:
    e = build_evidence(r.data, r)
    three, one = (e.forecast_counts[m] for m in ("ar3_log_variance", "ar1_log_variance"))
    total = len(evidence.DRAFT_FORECAST)
    return [
        Heading(2, EVIDENCE_HEADING),
        Para(
            "Archived earlier versions of the paper were read for two things: what they say about the "
            "method, and which numbers they already print. The published paper stays the only target. "
            "No value and no status in this report changed because of them."
        ),
        Grid(
            ["version", "document", "SHA-256 of the file read", "found at"],
            [[a, b, f"`{c}`" if len(c) == 64 else c, d] for a, b, c, d in evidence.DOCUMENTS],
        ),
        Heading(3, "Variance forecast: three lags, in the authors' words and numbers"),
        Para(
            "The published notes to Tables IV and V say AR(1). Both drafts say three lags for the "
            "appendix table on expected variance (2015-11-23, p. 9 and Table 8, p. 56; 2016-04-06, p. 55 "
            "and Table 10, p. 68). Its market column has the alpha and standard error of the "
            f"expected-variance row of Table V. The AR(3) gives {three} of its {total} numbers and the "
            f"AR(1) {one}. The draft's numbers are evidence, not targets."
        ),
        _grid(e.forecast),
        Heading(3, "Where published numbers do not agree with each other"),
        Para(
            "Each printed number stands for every value that rounds to it. If the numbers on the left, "
            "taken over that whole range, cannot give the printed one, the disagreement is proven "
            "from the page alone, as long as all of them are from the same months."
        ),
        _grid(e.contradictions),
        Bullets(
            [
                (
                    "Table IV against Table V: the alphas of realized vol and expected variance are "
                    "exchanged. The draft's appendix settles expected variance at 3.85. That 3.30 "
                    "belongs to realized vol is what remains, and is inferred."
                ),
                (
                    "Table I, currency carry (not computed here): the R2 0.33 and RMSE 25.34 in print are "
                    "those of the MVE portfolio that stood in the column before it in the draft of "
                    "2015-11-23 (p. 38), where the carry column has 0.51 and 21.78. Table III still "
                    "prints 0.51 for carry. The two cells appear to be carried over from that column."
                ),
            ]
        ),
        Heading(3, "Weights of the portfolios in Table II"),
        Para(
            "The managed and the unmanaged portfolio have the same volatility, so a printed RMSE and R2 "
            "fix it, in percent a year. The full-sample weights cannot give the printed rows on these "
            "files. Weights from 1986 come close for FF3, just outside the range, and for no other "
            "portfolio. None of the versions gives another rule, so the weights stay as they are."
        ),
        _grid(e.weights),
        Heading(3, "What the authors write about the method"),
        Grid(
            ["topic", "their words, in short", "where", "consequence here"],
            _rows(evidence.STATEMENTS),
        ),
        Heading(3, "Which version prints a number first"),
        Para(
            "A number that has not changed since an earlier version was computed on the data of that "
            "time."
        ),
        Grid(
            ["published part", "first printed in", "where", "what follows"],
            _rows(evidence.FIRST_PRINTED),
        ),
    ]


def _rows(entries: tuple[tuple[str, ...], ...]) -> list[list[str]]:
    return [list(e) for e in entries]


def _extension_timing(x: xt.TimingExtension) -> list[Block]:
    return [
        Heading(3, "Tables IV and V and Figure 4 up to the latest month"),
        Para(
            "The five strategies of Tables IV and V Panel A and the utility gain of Figure 4, on the "
            "latest files. It is an extension without pass or fail, like the rest of this section."
        ),
        Bullets(xt.timing_findings(x)),
        Bullets(xt.LOOK_AHEAD),
        Para("Table IV, with the t-statistic of alpha before and after costs:"),
        _grid(xt.costs_table(x)),
        Para("Table V Panel A:"),
        _grid(xt.performance_table(x)),
        Para("Figure 4, the quantities that the text prints, in percent except gamma:"),
        _grid(xt.utility_table(x)),
        Svg(xt.utility_svg(x), "Figure 4 for the paper's months and for the full period"),
        Para("Percent gain by target weight:"),
        _grid(xt.utility_curves(x)),
    ]


def _notes() -> list[Block]:
    ahead = dict(MVE_METHOD)["look_ahead_table_II"], dict(TIMING_METHOD)["look_ahead_tables_IV_V"]
    return [
        Heading(2, "What to know before reading the tables"),
        Heading(3, "The paper's Tables IV and V disagree: 3.85 against 3.30"),
        Para(INCONSISTENCY),
        Heading(3, "Where the method departs from the paper's text"),
        Para(
            "These choices follow the printed numbers, or the data that exists, where they differ "
            "from the printed words. `METHOD.md` has the full scores. One setting serves every "
            "factor and strategy."
        ),
        Grid(["topic", "paper", "used here", "evidence"], [list(d) for d in DEPARTURES]),
        Heading(3, "Estimates that look ahead"),
        Bullets(
            [
                f"All tables: {LOOK_AHEAD}.",
                f"Table II: {ahead[0]}.",
                f"Tables IV and V: {ahead[1]}.",
                f"Table VI: {dict(PARITY_METHOD)['look_ahead_table_VI']}.",
                f"Table VII: {dict(COMMON_METHOD)['look_ahead_table_VII']}.",
            ]
        ),
    ]


def _tables(r: Replication) -> list[Block]:
    out: list[Block] = [
        Heading(2, "Paper tables, cell by cell"),
        Para(
            "Factors, portfolios or strategies run across and statistics run down, with the "
            "published value directly above the reproduced one. Diff is reproduced minus "
            "published. A dash means that there is nothing to show; the cause codes are explained "
            'under "Open differences".'
        ),
    ]
    for name in TABLES:
        own = [c for c in r.cells if c.target.table == name]
        out.append(Heading(3, f"Table {name} (p. {_page(own)}): {TITLES[name]}"))
        out.append(Para(f"{_cells_word(len(own))}: {_status_text(own)}."))
        for panel in dict.fromkeys(c.target.panel for c in own):
            part = [c for c in own if c.target.panel == panel]
            if panel:
                title = PANEL_TITLES[name, panel]
                out.append(Heading(4, f"Table {name}, {title} (p. {_page(part)})"))
            out.append(paper_table(part))
    return out


def miss_units(published: Decimal, reproduced: Decimal, decimals: int) -> int:
    """Size of a miss in units of the last printed digit; both values are at that precision."""
    units = abs(reproduced - published).scaleb(decimals)
    if units != units.to_integral_value():
        raise ValueError(f"{published} and {reproduced} are not rounded to {decimals} decimals")
    return int(units)


def _units(c: Cell) -> int | None:
    if c.reproduced is None:
        return None
    return miss_units(c.target.published, c.reproduced, c.target.decimals)


def _miss(cells: list[Cell]) -> int:
    """Sum of the differences in units of the last printed digit."""
    return sum(_units(c) or 0 for c in cells)


def _ff3_diagnostic(r: Replication) -> list[Block]:
    """Table II with the weights of 1986-2015, the alternative that METHOD.md rejects."""
    targets = [t for t in r.targets if t.table == "II"]
    other = table_two(r.data, mve_panels(targets), mve=replace(MVE, weight_months="from_1986"))
    sets = {
        "whole sample (used)": [c for c in r.cells if c.target.table == "II"],
        "1986-01 to 2015-04 (not used)": compare(targets, mve_values(other)),
    }
    names = list(other)

    def passes(cells: list[Cell], column: str | None = None) -> int:
        return sum(c.status == PASS and column in (None, c.target.column) for c in cells)

    weights = ", ".join(
        f"{b:.2f} {f}" for f, b in zip(other["FF3"].members, other["FF3"].weights, strict=True)
    )
    return [
        Para(
            "Information only, not used for any cell: Table II with weights estimated on the last "
            f"subsample. The FF3 weights are then {weights}. Miss is the sum of all differences in "
            "units of the last printed digit. The alternative helps FF3 alone, and a setting for "
            "one column is not allowed."
        ),
        Grid(
            ["weights from", "PASS", "miss", *(f"{n} PASS" for n in names)],
            [
                [
                    label,
                    str(passes(cells)),
                    str(_miss(cells)),
                    *(str(passes(cells, n)) for n in names),
                ]
                for label, cells in sets.items()
            ],
        ),
    ]


def _average_diagnostic(r: Replication) -> list[Block]:
    """Table VII with the average of footnote 15, next to the component that is used."""
    targets = [t for t in r.targets if t.table == "VII"]
    other = common_values(table_seven(r.data, series=average_variance))
    sets = {
        "first principal component (used)": [c for c in r.cells if c.target.table == "VII"],
        "average of the four variances (not used)": compare(targets, other),
    }
    names = list(dict.fromkeys(t.column for t in targets if not_computed(t) is None))
    rows = [
        [
            label,
            str(sum(c.status == PASS for c in cells)),
            str(_miss(cells)),
            *(str(sum(c.status == PASS and c.target.column == n for c in cells)) for n in names),
        ]
        for label, cells in sets.items()
    ]
    return [
        Para(
            "Information only, not used for any cell: footnote 15 (p. 1630) says that an "
            "equal-weighted average across factors gives similar results. The average of the four "
            "realized variances matches more cells than the component. The note to Table VII "
            "names the component, so the component is used."
        ),
        Grid(["scaled by", "PASS", "miss", *(f"{n} PASS" for n in names)], rows),
    ]


def _by_reason(cells: list[Cell], status: str) -> dict[str, list[Cell]]:
    out: dict[str, list[Cell]] = {}
    for c in cells:
        if c.status == status and c.reason:
            out.setdefault(c.reason, []).append(c)
    return out


def _sentence(text: str) -> str:
    return text[0].upper() + text[1:] + "."


def _uncomputed(cells: list[Cell], status: str) -> list[Block]:
    out: list[Block] = []
    for reason, group in _by_reason(cells, status).items():
        rows = []
        for key in dict.fromkeys((c.target.table, c.target.panel) for c in group):
            part = [c.target for c in group if (c.target.table, c.target.panel) == key]
            rows.append(
                [
                    part[0].table,
                    _panel(part[0]),
                    str(part[0].page),
                    ", ".join(dict.fromkeys(t.column for t in part)),
                    ", ".join(dict.fromkeys(t.statistic for t in part)),
                    str(len(part)),
                ]
            )
        out += [
            Heading(4, f"{reason} ({_cells_word(len(group))})"),
            Para(f"Reason: {REASONS[reason]}."),
            Para(f"What would settle it: {OPEN_GROUPS[reason]}"),
            Grid(["table", "panel", "page", "columns", "statistics", "cells"], rows),
        ]
    return out


def _overview_row(label: str, evidence: str, cells: list[Cell], settles: str) -> list[str]:
    misses = [(u, c.target) for c in cells if (u := _units(c)) is not None]
    one = largest = where = "-"
    if misses:
        one = str(sum(u == 1 for u, _ in misses))
        top, t = max(misses, key=lambda m: m[0])  # the first of equal misses
        largest = str(top)
        where = " ".join(x for x in (t.table, t.panel, t.column, t.statistic) if x)
    tables = ", ".join(n for n in TABLES if any(c.target.table == n for c in cells))
    return [label, evidence, tables, str(len(cells)), one, largest, where, settles]


def _overview(r: Replication) -> list[Block]:
    """One row per cause, from the same cells and definitions as the lists below it."""
    failed, missing = _by_reason(r.cells, FAIL), _by_reason(r.cells, NOT_REPLICABLE)
    rows = []
    for reason, group in failed.items():
        status, _, settles = FAIL_GROUPS[reason]
        rows.append(_overview_row(f"`{reason}`", status, group, settles))
    for reason, group in missing.items():
        why = "not covered" if reason == BAB_REASON else "data not available"
        rows.append(_overview_row(f"`{reason}`", why, group, OPEN_GROUPS[reason]))
    listed = [c for group in (*failed.values(), *missing.values()) for c in group]
    rows.append(_overview_row("total", "-", listed, "-"))
    count = count_statuses(r.cells)
    return [
        Heading(3, "Overview: what is open and what would settle it"),
        Para(
            f"One row per cause: {len(failed)} causes for the {count[FAIL]} FAIL cells, then "
            f"{len(missing)} for the {count[NOT_REPLICABLE]} NOT_REPLICABLE cells. Every such cell "
            "is counted once. The lists below show each cell."
        ),
        Para(
            "A miss is the distance between the published and the reproduced value, both at the "
            "printed decimals, in units of the last printed digit: 0.62 against 0.61 is one unit, "
            "and so is 56 against 55. The largest miss names its cell by table, panel, column and "
            "statistic, and the first one listed if several are equal. A dash means that nothing "
            "was computed."
        ),
        Para(
            "The size is information only. A miss of one unit is still a FAIL, and there is no "
            "tolerance. The extension to the latest data (`--extend`) is built with these "
            "mismatches labelled; it is an extension, not a replication, and has no pass or fail."
        ),
        Grid(
            [
                *("cause", "evidence", "tables", "cells", "off by one unit"),
                *("largest miss, units", "cell with the largest miss", "what would settle it"),
            ],
            rows,
        ),
    ]


def _open_differences(r: Replication) -> list[Block]:
    failed = _by_reason(r.cells, FAIL)
    out: list[Block] = [
        Heading(2, OPEN_HEADING),
        *_overview(r),
        Heading(3, f"Cells that do not match ({sum(map(len, failed.values()))} FAIL)"),
        Para(
            "Grouped by cause. Each cause is marked proven, likely (it fits the evidence, but is "
            "not shown to be true) or unknown."
        ),
    ]
    for reason, group in failed.items():
        status, notes, settles = FAIL_GROUPS[reason]
        out += [
            Heading(4, f"{reason} ({_cells_word(len(group))}, {status})"),
            Para(_sentence(REASONS[reason])),
        ]
        if notes:
            out.append(Bullets(list(notes)))
        out.append(Para(f"What would settle it: {settles}"))
        if reason == "mve_weights_from_last_subsample":
            out += _ff3_diagnostic(r)
        if reason == "common_component_unproven":
            out += _average_diagnostic(r)
        out.append(
            Grid(
                [
                    *("table", "panel", "page", "column", "statistic"),
                    *("published", "reproduced", "diff"),
                ],
                [
                    [
                        c.target.table,
                        _panel(c.target),
                        str(c.target.page),
                        c.target.column,
                        c.target.statistic,
                        *(cell_line(c, line) for line in LINES[:3]),
                    ]
                    for c in group
                ],
            )
        )
    count = count_statuses(r.cells)
    return [
        *out,
        Heading(3, f"Cells that are not computed ({count[NOT_REPLICABLE]} NOT_REPLICABLE)"),
        Para(
            f"{count[NOT_REPLICABLE] - _not_covered(r.cells)} of these cells need data that is not "
            f"public. {_not_covered(r.cells)} are BAB cells, which are not covered because their "
            "data is not from the French library. Nothing is computed for any of them."
        ),
        *_uncomputed(r.cells, NOT_REPLICABLE),
        Heading(3, f"Work still open ({count[NOT_IMPLEMENTED]} NOT_IMPLEMENTED)"),
        Para(
            "Nothing is computed for these cells yet. They are not shown to be impossible."
            if count[NOT_IMPLEMENTED]
            else "None: every cell is either computed or listed above."
        ),
        *_uncomputed(r.cells, NOT_IMPLEMENTED),
    ]


# (choice, ballast, this replication); ballast's side is read from its source and PAPER.md.
BALLAST_CONVENTIONS = [
    [
        "Realized variance of month t-1",
        "sum of squared deviations from the month's mean daily return",
        "the same sum divided by the number of days less one",
    ],
    [
        "Robust standard errors",
        "HC0 (White), no small-sample factor",
        "HC1, variance x n / (n - k)",
    ],
    [
        "Months behind the standard deviation of f in c",
        "regression months only",
        "every month, also the first one, which has no prior variance",
    ],
    ["Monthly return", "French monthly file", "the same"],
    ["RMSE", "divisor n - k, x 12", "the same"],
]
BALLAST_CAUSES = {
    DATA: (
        "ballast's conventions on 201509 equal the paper and ballast does not, so the evidence "
        "points to the data release"
    ),
    CONVENTIONS: (
        "ff-axi equals the paper on 201509 and ballast's conventions on the same files do not, so "
        "the conventions alone are enough to lose the cell. The printed value is the one that "
        "ballast has"
    ),
    BOTH: (
        "as for conventions, and the remaining part changes the printed value once more. The "
        "conventions alone would still lose the cell"
    ),
    UNKNOWN: (
        "neither ff-axi nor ballast's conventions on 201509 equal the paper. The parts are measured, but why the paper's "
        "value is not reached is not known"
    ),
}


def _ballast_row(c: BallastCell) -> list[str]:
    def part(x: float) -> str:
        return number(round_to(x, 4), sign=True)

    return [
        c.column,
        c.statistic,
        number(c.paper),
        *(number(c.rounded(v)) for v in (c.ours, c.ballast)),
        number(c.rounded(c.ballast) - c.paper, sign=True),
        number(c.rounded(c.rerun)),
        part(c.convention_part),
        part(c.remaining_part),
        number(c.rounded(c.later)),
        "equals the paper" if c.cause is None else "differs",
        c.cause or "-",
    ]


def _ballast_checks(cells: list[BallastCell]) -> str:
    """The two things taken over from ballast, checked against targets.csv."""
    copied = [f"{c.column} {c.statistic}" for c in cells if c.ballast_paper != c.paper]
    flags = [f"{c.column} {c.statistic}" for c in cells if c.ballast_differs != bool(c.cause)]
    return (
        "The paper values here are those of `targets.csv`. ballast read the NBER version, and the "
        f"paper values in its file {'agree in all cells' if not copied else 'DISAGREE in ' + ', '.join(copied)}. "
        "Its own flags of differing cells "
        f"{'agree with this table.' if not flags else 'DISAGREE in ' + ', '.join(flags) + '.'}"
    )


def _ballast(r: Replication, refresh: bool = False) -> list[Block]:
    """ballast's Table I Panel A, and how much of each gap its conventions make."""
    b = compare_ballast(r, refresh)
    s, cells = b.source, b.cells
    vintage = s["data_vintage"]
    differing = [c for c in cells if c.cause]
    ahead = sum(c.matches(c.ours) and not c.matches(c.ballast) for c in cells)
    behind = sum(c.matches(c.ballast) and not c.matches(c.ours) for c in cells)
    both = sum(c.matches(c.ballast) and c.matches(c.ours) for c in cells)
    same_months = all(theirs == ours for _, theirs, ours in b.samples) and all(
        c.rounded(c.ours) == c.rounded(c.ballast) for c in cells if c.statistic == "N"
    )
    owner = next(ln for ln in s["license"].splitlines() if ln.startswith("Copyright"))

    def close(pick: str) -> list[str]:
        values = [(getattr(c, pick), c) for c in cells if c.statistic != "N"]
        nearer = sum(abs(c.ballast - v) < abs(c.ballast - c.ours) for v, c in values)
        units = sum(abs(c.ballast - v) * 10**c.decimals for v, c in values)
        equal = sum(c.rounded(v) == c.rounded(c.ballast) for v, c in values)
        return [f"{equal} of {len(values)}", f"{units:.0f}", "-" if pick == "ours" else str(nearer)]

    return [
        Heading(2, BALLAST_HEADING),
        Para(
            f"ballast ({s['url']}) is another public replication of Table I. It is a comparison "
            "and never a target: the published paper is the only target, no value here is tuned to "
            "ballast, and nothing in this section changes a PASS or a FAIL."
        ),
        Para(
            f"Of the {len(cells)} French-factor cells of Table I Panel A, ballast differs from the "
            f"paper in {len(differing)} and equals it in {len(cells) - len(differing)}. ff-axi "
            f"equals the paper and ballast does not in {ahead}; ballast equals it and ff-axi "
            f"does not in {behind}; both equal it in {both}, and neither in "
            f"{len(cells) - ahead - behind - both}."
        ),
        Heading(3, "What ballast used"),
        Bullets(
            [
                (
                    f"Values: ballast commit `{s['commit']}`, copied to `ballast_table1.json`. "
                    f"MIT license, {owner}; the notice is in that file. ballast's own result "
                    "files are copied unchanged to `replication/moreira-muir/ballast/`."
                ),
                (
                    f"Data: the files of the CRSP {vintage['crsp_release']} release, downloaded "
                    f"{vintage['downloaded_utc'][:10]}. They are not pinned here, so that release "
                    "was not rerun."
                ),
                _ballast_checks(cells),
            ]
        ),
        Grid(
            ["file in ballast", "SHA-256"], [[f["path"], f"`{f['sha256']}`"] for f in s["sources"]]
        ),
        Grid(["choice", "ballast", "ff-axi"], BALLAST_CONVENTIONS),
        Para(
            "The sample months and N are the same for every factor, so the start and the end of the "
            "sample are ruled out as causes."
            if same_months
            else "The sample months or N are NOT the same for every factor, so the sample is a "
            "possible cause too."
        ),
        Grid(["factor", "months, ballast", "months, ff-axi"], b.samples),
        Heading(3, "Measured parts and causes"),
        Para(
            "ballast's conventions were run on the pinned 201509 files. The convention part is that "
            "value less ff-axi's. The remaining part is ballast's value less that value: it holds "
            "the change of data release plus any code difference that was not detected. Both are "
            "taken before rounding, and together they make ballast less ff-axi. All other columns "
            "are at the printed decimals."
        ),
        Para(
            "One rule, based on the values at the printed decimals, gives every differing cell its "
            "cause. A cause says what the evidence supports; it is not proof. The rule does not weigh "
            "the two parts, so read their sizes next to it."
        ),
        Grid(
            ["cause", "cells", "remaining part is the larger one", "rule"],
            [
                [
                    k,
                    str(sum(c.cause == k for c in cells)),
                    str(sum(c.cause == k and c.remaining_is_larger for c in cells)),
                    BALLAST_CAUSES[k] + ".",
                ]
                for k in CAUSES
            ],
        ),
        Grid(
            [
                *("factor", "statistic", "paper", f"ff-axi on {VINTAGE}", "ballast"),
                *("ballast less paper", f"ballast's conventions on {VINTAGE}"),
                *("convention part", "remaining part", f"ballast's conventions on {LATER}"),
                *("ballast against paper", "cause"),
            ],
            [_ballast_row(c) for c in cells],
        ),
        Heading(3, "Cross-check on a later release"),
        Para(
            f"If the remaining part comes from the data release, the same conventions on a later "
            f"release should come closer to ballast. {LATER} is the latest pinned one. It is not "
            "ballast's release, so an exact match is not expected. N is left out. The distance is "
            "the sum of the unrounded gaps in units of the last printed digit."
        ),
        Grid(
            ["values", "printed value equals ballast's", "distance", "cells nearer than ff-axi"],
            [
                [f"ff-axi on {VINTAGE}", *close("ours")],
                [f"ballast's conventions on {VINTAGE}", *close("rerun")],
                [f"ballast's conventions on {LATER}", *close("later")],
            ],
        ),
        Para(f"Files of the {LATER} release, read for this section only:"),
        Grid(
            ["id", "SHA-256", "source URL"],
            [[p.id, f"`{p.sha256}`", p.url] for p in b.later_files],
        ),
    ]


def _details(r: Replication) -> list[Block]:
    """The sections that the command prints next to the cells, under the same names."""
    out: list[Block] = [Heading(2, "Samples, constants and settings")]
    settings = ("convention", r.run.convention)
    for key, value in [
        *r.run.sections,
        settings,
        *MVE_METHOD,
        *RECESSION_METHOD,
        *TIMING_METHOD,
        *PARITY_METHOD,
        *COMMON_METHOD,
    ]:
        if key.startswith(("look_ahead", "paper_inconsistency")):
            continue  # shown above
        if isinstance(value, str):
            out.append(Para(f"`{key}`: {value}"))
            continue
        if isinstance(value, float):
            out.append(Para(f"`{key}`: {scalar(value)}"))
            continue
        if not isinstance(value, ToonTable):
            value = ToonTable(["setting", "value"], [[k, v] for k, v in value.items()])
        rows = [[_plain(x) for x in row] for row in value.rows]
        out += [Heading(4, key), Grid(value.columns, rows)]
    return out


def _plain(value: Any) -> str:
    return value if isinstance(value, str) else scalar(value)


def _show(value: Any) -> str:
    """A cell of the extension tables: a dash for no value, yes and no for flags."""
    if value is None:
        return "-"
    return ("yes" if value else "no") if isinstance(value, bool) else _plain(value)


EXTENSION_HEADING = "Extension to the latest data (not a replication)"


def _extension(x: ext_mod.Extension) -> list[Block]:
    """The findings, the chart and the numbers of `replicate moreira-muir --extend`."""
    series = ext_mod.chart_series(x)
    names = {
        "look_ahead": "look ahead",
        "N": "N",
        "alpha": "alpha",
        "alpha_se": "s.e.",
        "alpha_t": "t",
        "alpha_reading": "alpha reading",
        "alpha_vs_paper_t": "alpha vs paper, t",
        "beta": "beta",
        "R2": "R2",
        "sharpe_original": "Sharpe original",
        "sharpe_managed": "Sharpe managed",
    }
    keys = [c for c in ext_mod.result_columns(x) if c in names and c != "look_ahead"]
    cols = ["factor", "period", "scaling", "look ahead", "months", *(names[k] for k in keys)]
    rows = []
    for res in x.results:
        row = ext_mod.result_row(x, res)
        rows.append(
            [
                *(_show(row[k]) for k in ("factor", "period", "scaling", "look_ahead")),
                f"{row['first']} to {row['last']}",
                *(_show(row[k]) for k in keys),
            ]
        )
    published = [[_show(v) for v in row] for row in x.published.rows]
    return [
        Heading(2, EXTENSION_HEADING),
        Para(ext_mod.LABEL + "."),
        Para(x.replication["note"] + "."),
        Para(
            f"Latest data release {x.release}, months up to {month_label(x.latest)}. The paper's "
            f"sample ends in {month_label(ext_mod.PAPER_END)}. {ext_mod.CAVEAT}, except where a cost is named."
        ),
        Heading(3, "What the data say, in plain language"),
        Bullets(ext_mod.findings(x)),
        Heading(3, "Original against managed market returns"),
        Para(
            "Growth of 1 in the market factor and in its volatility-managed version over the full "
            "period, starting at the first month that has an expanding c (36 months after the "
            "first month of the sample). The dashed line marks the end of the paper's sample. The "
            "managed series with c from the full period uses the whole period to set its level "
            "and cannot be traded; the other one can."
        ),
        Svg(ext_mod.chart_svg(series), "growth of 1, original and managed market factor"),
        Grid(
            list(ext_mod.chart_table(series).columns),
            [[_show(v) for v in row] for row in ext_mod.chart_table(series).rows],
        ),
        Heading(3, "All results"),
        Para(
            "The paper's months and the full period, each with c from the period itself and, for "
            "the full period, c from earlier months. alpha, its standard error and the "
            "t-statistic are monthly percent x 12 with HC1 standard errors."
        ),
        Grid(cols, rows),
        *_extension_timing(x.timing),
        Heading(3, "The paper's months: published, replication and latest data"),
        Para(
            "`replication_201509` is this tool's value on the archived files of the paper's time, "
            "and its status is the one of the replication; a FAIL there means this extension "
            "does not reproduce that published number either. `latest` is the same construction "
            "on the latest release. The paper does not print Sharpe ratios in Table I."
        ),
        Grid(list(x.published.columns), published),
        Heading(3, "How to read this"),
        Bullets(
            [
                *(f"`{k}`: {v}" for k, v in ext_mod.periods(x).items()),
                *(f"`{k}`: {v}" for k, v in ext_mod.scalings(x).items()),
                ext_mod.investable(x),
                ext_mod.reading_rule(x),
            ]
        ),
        Heading(3, "Not extended"),
        Grid(["factor", "reason"], [[_show(v) for v in row] for row in x.not_extended]),
        Heading(3, "Data release and files"),
        Para(
            f"{ext_mod.SOURCE}. The current files are not pinned, so a later release of the French "
            "library gives other numbers."
        ),
        Grid(
            ["id", "release", "SHA-256", "source URL"],
            [[f.id, f.vintage, f"`{f.sha256}`", f.url] for f in x.files],
        ),
    ]


def build(r: Replication, refresh: bool = False) -> list[Block]:
    """The whole report. Both file formats are rendered from this list."""
    figures = build_figures(r, refresh)
    return [
        *_summary(r),
        *_state(r, figures),
        *_figures(figures),
        *_extension(ext_mod.build(r, refresh)),
        *_evidence(r),
        *_notes(),
        *_tables(r),
        *_open_differences(r),
        *_ballast(r, refresh),
        *_details(r),
    ]


# ------------------------------------------------------------ rendering

_INLINE = re.compile(r"`([^`]+)`|(https?://[^\s<>\"`]*[^\s<>\"`.,;:)])")


def _pieces(text: str) -> Iterator[tuple[str, str]]:
    """Split text into ("code" | "url" | "text", content) pieces."""
    at = 0
    for m in _INLINE.finditer(text):
        yield "text", text[at : m.start()]
        yield ("code", m[1]) if m[1] else ("url", m[2])
        at = m.end()
    yield "text", text[at:]


def _md(text: str) -> str:
    wrap = {"code": "`{}`", "url": "<{}>", "text": "{}"}
    return "".join(
        wrap[kind].format(s if kind != "text" else s.replace("&", "&amp;").replace("<", "&lt;"))
        for kind, s in _pieces(text)
    )


def _html(text: str) -> str:
    wrap = {"code": "<code>{0}</code>", "url": '<a href="{0}">{0}</a>', "text": "{0}"}
    return "".join(wrap[kind].format(html.escape(s)) for kind, s in _pieces(text))


def _md_row(cells: list[str]) -> str:
    return "| " + " | ".join(_md(c).replace("|", "\\|") for c in cells) + " |"


def _md_grid(header: list[str], rows: list[list[str]]) -> str:
    return "\n".join([_md_row(header), "|" + "---|" * len(header), *map(_md_row, rows)])


def to_markdown(blocks: list[Block]) -> str:
    out = []
    for b in blocks:
        match b:
            case Heading(level, text):
                out.append("#" * level + " " + _md(text))
            case Para(text):
                out.append(_md(text))
            case Bullets(items):
                out.append("\n".join(f"- {_md(i)}" for i in items))
            case Code(text):
                out.append(f"```\n{text}\n```")
            case Grid(header, rows):
                out.append(_md_grid(header, rows))
            case Svg(_, caption):
                out.append(
                    f"*Chart ({caption}): see REPORT.html. Its numbers are in the tables below.*"
                )
            case PaperTable(columns, rows):
                lines = [
                    [f"`{s}` {STATISTICS[s]}", line, *(cell_line(c, line) for c in cells)]
                    for s, cells in rows
                    for line in LINES
                ]
                out.append(_md_grid(["statistic", "value", *columns], lines))
    return "\n\n".join(out) + "\n"


_CSS = """
:root { color-scheme: light; }
body { font: 15px/1.5 system-ui, sans-serif; color: #1c1c1c; background: #fff;
  max-width: 1560px; margin: 2rem auto; padding: 0 1rem; }
h2 { margin-top: 2.5rem; border-bottom: 1px solid #ccc; }
h3 { margin-top: 2rem; }
p, li { max-width: 85ch; }
code, pre { font-family: ui-monospace, monospace; font-size: 0.9em; }
pre { background: #f4f4f4; padding: 0.7rem; overflow-x: auto; }
.scroll { overflow-x: auto; margin: 1rem 0; }
table { border-collapse: collapse; font-size: 13px; }
th, td { border: 1px solid #ddd; padding: 0.2rem 0.5rem; text-align: left; vertical-align: top; }
thead th { background: #f0f0f0; }
.paper td { text-align: right; font-variant-numeric: tabular-nums; }
.paper tbody { border-top: 2px solid #888; }
.paper .name small { display: block; font-weight: normal; color: #555; }
.paper .line { font-weight: normal; color: #555; }
.paper .published td, .paper .reproduced td { font-weight: 600; }
.paper .cause td { font-size: 11px; color: #555; min-width: 7rem; overflow-wrap: anywhere; }
.chart { margin: 1rem 0; max-width: 960px; }
.chart svg { width: 100%; height: auto; }
.chart figcaption { color: #555; font-size: 13px; }
td:first-child { min-width: 4.8rem; }
td.pass { background: #e3f4e3; color: #14521b; }
td.fail { background: #fbe3e1; color: #8a1c12; }
td.none { background: #f1f1f1; color: #555; }
"""


def _html_grid(b: Grid) -> str:
    head = "".join(f'<th scope="col">{_html(h)}</th>' for h in b.header)
    body = "\n".join(
        "<tr>" + "".join(f"<td>{_html(c)}</td>" for c in row) + "</tr>" for row in b.rows
    )
    return (
        f'<div class="scroll"><table>\n<thead><tr>{head}</tr></thead>\n'
        f"<tbody>\n{body}\n</tbody>\n</table></div>"
    )


def _html_paper(b: PaperTable) -> str:
    head = "".join(f'<th scope="col">{_html(c)}</th>' for c in ["statistic", "value", *b.columns])
    out = [f'<div class="scroll"><table class="paper">\n<thead><tr>{head}</tr></thead>']
    shade = {PASS: "pass", FAIL: "fail"}
    for s, cells in b.rows:
        out.append("<tbody>")
        for i, line in enumerate(LINES):
            row = f'<tr class="{line}">'
            if i == 0:
                label = f"<code>{_html(s)}</code><small>{_html(STATISTICS[s])}</small>"
                row += f'<th scope="rowgroup" class="name" rowspan="{len(LINES)}">{label}</th>'
            row += f'<th scope="row" class="line">{line}</th>'
            for c in cells:
                kind = "none" if c is None else shade.get(c.status, "none")
                row += f'<td class="{kind}">{_html(cell_line(c, line))}</td>'
            out.append(row + "</tr>")
        out.append("</tbody>")
    return "\n".join([*out, "</table></div>"])


def to_html(blocks: list[Block]) -> str:
    title = next(b.text for b in blocks if isinstance(b, Heading))
    sections = [b.text for b in blocks if isinstance(b, Heading) and b.level == 2]
    out = []
    for b in blocks:
        match b:
            case Heading(level, text):
                anchor = f' id="s{sections.index(text) + 1}"' if level == 2 else ""
                out.append(f"<h{level}{anchor}>{_html(text)}</h{level}>")
                if level == 1:
                    links = "".join(
                        f'<li><a href="#s{i}">{_html(s)}</a></li>'
                        for i, s in enumerate(sections, 1)
                    )
                    out.append(f"<nav><ul>{links}</ul></nav>")
            case Para(text):
                out.append(f"<p>{_html(text)}</p>")
            case Bullets(items):
                out.append("<ul>" + "".join(f"<li>{_html(i)}</li>" for i in items) + "</ul>")
            case Code(text):
                out.append(f"<pre>{html.escape(text)}</pre>")
            case Svg(svg, caption):
                out.append(
                    f'<figure class="chart">{svg}<figcaption>{html.escape(caption)}</figcaption></figure>'
                )
            case Grid():
                out.append(_html_grid(b))
            case PaperTable():
                out.append(_html_paper(b))
    body = "\n".join(out)
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{html.escape(title)}</title>\n<style>{_CSS}</style>\n</head>\n"
        f"<body>\n{body}\n</body>\n</html>\n"
    )


# -------------------------------------------------------------- command


def write_files(directory: Path, files: dict[str, bytes]) -> None:
    """Write every file, or leave the directory's report files as they were on an error."""
    parts = {directory / name: directory / f".{name}.part" for name in files}
    try:
        directory.mkdir(parents=True, exist_ok=True)
        for target, part in parts.items():
            if target.is_dir():
                raise IsADirectoryError(f"{target} is a directory")
            part.write_bytes(files[target.name])
        for target, part in parts.items():
            os.replace(part, target)
    except OSError as exc:
        raise AxiError(
            "report_not_writable",
            f"cannot write the report to {directory}: {exc.strerror or exc}",
            EXIT_DATA,
            help=["choose a writable directory with --report-dir DIR"],
        ) from exc
    finally:
        for part in parts.values():
            with suppress(OSError):
                part.unlink(missing_ok=True)


def report(directory: str | None = None, refresh: bool = False) -> tuple[str, int]:
    """Write REPORT.md and REPORT.html for the whole paper, and say so in TOON."""
    r = compute(None, refresh)
    blocks = build(r, refresh)
    files = {
        "REPORT.md": to_markdown(blocks).encode("utf-8"),
        "REPORT.html": to_html(blocks).encode("utf-8"),
    }
    where = Path(directory or DEFAULT_DIR)
    write_files(where, files)
    summary = summarize(r.cells)
    items: list[tuple[str, Any]] = [
        ("vintage", int(VINTAGE)),
        ("source", SOURCE),
        ("paper", PAPER),
        ("summary", summary),
        (
            "files",
            ToonTable(
                ["path", "sha256"],
                [[str(where / n), hashlib.sha256(b).hexdigest()] for n, b in files.items()],
            ),
        ),
        (
            "help",
            [
                "open REPORT.html in a browser to compare the paper with the results",
                "run `ff-axi replicate moreira-muir` for the same cells as TOON rows",
            ],
        ),
    ]
    return encode(items), summary["exit"]
