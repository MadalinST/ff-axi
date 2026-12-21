"""`ff-axi replicate moreira-muir`: published versus reproduced, cell by cell."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from decimal import Decimal
from importlib import resources
from pathlib import Path
from typing import Any

import numpy as np

from .common_volatility import COMMON, CommonResult, table_seven
from .data import month_label
from .errors import EXIT_DATA, EXIT_MISMATCH, AxiError
from .moreira_muir import CHOSEN, FACTORS, FactorResult, FamilyData, table_one
from .mve import MVE, MveResult, table_two
from .pinned import PINNED, PinnedFile, load_daily, load_monthly
from .recession import NBER_URL, RECESSION_START, RecessionResult, table_three
from .risk_parity import RISK_PARITY, WINDOW_MONTHS, RiskParityResult, table_six
from .timing import CAPS, FORECAST_MODELS, STRATEGIES, TIMING, TimingResult, market_timing
from .toon import Table as ToonTable
from .toon import encode
from .views import PREVIEW_OVER, PREVIEW_ROWS, SHORT, View, select

PAPERS = ("moreira-muir",)
TABLES = ("I", "II", "III", "IV", "V", "VI", "VII")
VINTAGE = "201509"
PAPER = "Moreira and Muir (2017), J. Finance 72(4) 1611-1644, doi:10.1111/jofi.12513"

PASS, FAIL = "PASS", "FAIL"
NOT_REPLICABLE, NOT_IMPLEMENTED = "NOT_REPLICABLE", "NOT_IMPLEMENTED"

# Unrounded reproduced values by (table, panel, column, statistic).
Values = dict[tuple[str, str, str, str], float]

PARITY_STATISTICS = ("alpha", "alpha_se", "N", "R2", "RMSE")

# Columns that are not computed, in any table: (status, reason code).
BAB_REASON = "bab_not_from_french_library"
NOT_COMPUTED = {
    "FX": (NOT_REPLICABLE, "fx_daily_data_not_public"),
    "ROE": (NOT_REPLICABLE, "hxz_2015_vintage_not_archived"),
    "IA": (NOT_REPLICABLE, "hxz_2015_vintage_not_archived"),
    "BAB": (NOT_REPLICABLE, BAB_REASON),
    "HXZ": (NOT_REPLICABLE, "hxz_2015_vintage_not_archived"),
    "HXZ Mom": (NOT_REPLICABLE, "hxz_2015_vintage_not_archived"),
    "calls": (NOT_REPLICABLE, "option_data_proprietary"),
    "calls_puts": (NOT_REPLICABLE, "option_data_proprietary"),
}
FAIL_REASON = {
    "RMW": "vintage_drift_inferred",
    "CMA": "vintage_drift_inferred",
}
# The same comparison for the failing SMB, HML and Mom cells of Table I, by panel. Going
# back to the 201406 files moves a vintage_drift cell toward the printed value, but by
# less than the gap. search_conventions.py checks this list too.
TABLE_ONE_REVISIONS = {
    ("A", "SMB", "beta"): "revision_sized",
    ("A", "SMB", "alpha"): "revision_sized",
    ("A", "SMB", "R2"): "revision_sized",
    ("A", "SMB", "RMSE"): "vintage_drift",
    ("B", "SMB", "alpha"): "revision_sized",
    ("B", "SMB", "alpha_se"): "vintage_drift",
    ("A", "HML", "alpha"): "revision_opposite",
    ("A", "HML", "RMSE"): "revision_opposite",
    ("B", "HML", "alpha"): "revision_opposite",
    ("A", "Mom", "alpha"): "revision_opposite",
    ("A", "Mom", "RMSE"): "revision_sized",
    ("B", "Mom", "alpha"): "revision_opposite",
}
# Failing cells of Tables IV, V and VII whose gap to the printed value is no larger
# than the change one French revision makes. They are split by direction: does going
# back from the CRSP 201509 files to the older 201406 files move the cell toward the
# printed value (REVISION_SIZED) or away from it (REVISION_OPPOSITE)?
# search_conventions.py checks both lists.
REVISION_SIZED = {
    ("IV", "realized_variance", "alpha_1bps"),
    ("V", "realized_vol", "alpha"),
    ("VII", "Mkt", "alpha"),
    ("VII", "HML", "alpha"),
    ("VII", "HML", "RMSE"),
}
REVISION_OPPOSITE = {
    ("IV", "realized_variance", "breakeven_bps"),
    ("V", "realized_variance", "w_p50"),
    ("V", "no_leverage", "w_p50"),
    ("V", "leverage_1.5", "w_p50"),
    ("VII", "Mkt", "RMSE"),
    ("VII", "Mom", "RMSE"),
}
# Table IV cells built on the two alphas that Tables IV and V print the other way round.
SWAPPED = {
    ("IV", column, statistic)
    for column in ("realized_vol", "expected_variance")
    for statistic in ("alpha_pct", "alpha_1bps", "alpha_10bps", "alpha_14bps", "breakeven_bps")
}
REPEATED_TURNOVER = {
    ("IV", "leverage_1.5", statistic)
    for statistic in ("abs_dw", "alpha_1bps", "alpha_10bps", "alpha_14bps", "breakeven_bps")
}
# Single cells whose cause follows from other numbers that the paper prints (evidence.py).
PAPER_CAUSES = {
    ("V", "realized_variance", "appraisal_ratio"): "paper_appraisal_inconsistent",
    ("V", "realized_variance", "sharpe"): "paper_sharpe_inconsistent",
    ("IV", "realized_variance", "mean_return_pct"): "paper_mean_return_inconsistent",
    ("IV", "no_leverage", "breakeven_bps"): "paper_rounded_breakeven",
}
REASONS = {
    "mve_weights_from_last_subsample": (
        "likely: weights estimated on 1986-2015 only, instead of on the whole sample, bring all 14 "
        "FF3 cells of Table II close to the printed values, and the failing FF3 cells of Table VI "
        "too: alpha 5.02, s.e. 1.00, R2 0.22 and RMSE 34.46. Proven is only that the printed column "
        "does not come from full-sample weights on these files: its RMSE and R2 imply a portfolio "
        "volatility of 11.24 to 11.31 percent a year, and the full-sample weights give 10.36. Every "
        "version of the paper describes full-sample weights and none names other months, so nothing "
        "is changed; see METHOD.md"
    ),
    "mve_weights_differ": (
        "unknown: the printed RMSE and R2 of this portfolio in Table II imply a volatility of 6.73 to "
        "6.78 percent a year, and the full-sample weights on these files give 6.55 (6.55 on the 2014 "
        "files too). So it is proven that the authors' weights differ from these, but not why. "
        "Weights from 1986-2015, which help FF3, give 7.60 here and do not explain it"
    ),
    "paper_mean_return_inconsistent": (
        "the printed values do not agree with each other: with alpha 4.86 and beta 0.61 (Table I), a mean "
        "return of 9.47 needs a market mean of 7.48 to 7.64 percent. Over the volatility that the "
        "printed RMSE and R2 imply, that is a market Sharpe ratio of 0.40 to 0.41, and Table II "
        "prints 0.42. The 9.47 is in print since the draft of 2015-11-23, where the "
        "expected-variance row has the same number"
    ),
    "paper_sharpe_inconsistent": (
        "the printed values do not agree with each other: Table II (p. 1622, Panel A, Mkt) prints 0.51 "
        "as the Sharpe ratio of this same strategy, which is the value reproduced here, and Table V "
        "prints 0.52"
    ),
    "paper_rounded_breakeven": (
        "likely: the printed 110 is what the printed, rounded numbers give, 2.12 / (12 x 0.16). With "
        "the unrounded turnover of 0.164 even the printed alpha gives 107 or 108"
    ),
    "capped_rows_unexplained": (
        "unknown: the alphas of the two capped strategies are 0.02 to 0.03 low and the mean returns "
        "0.03 to 0.04, and the costs follow from the alpha. These rows are not in the drafts of "
        "2015-11-23 and 2016-04-06 and first appear in the NBER version of April 2016, so they were "
        "computed later than the rest of the table. Whether on other files is not known"
    ),
    "five_factor_inputs_differ": (
        "proven that the inputs differ: no static weights reach the printed Sharpe ratio on the "
        "pinned files, where the maximum over the regression months is 1.1598 (FF5) and 1.3048 "
        "(FF5 Mom). That the "
        "difference is a French revision of the five-factor files is likely"
    ),
    "five_factor_inputs_inferred": (
        "likely: the printed Sharpe ratio of this portfolio cannot be reached on the pinned files, "
        "so the authors' five-factor inputs differed; the size of the effect on this cell is not "
        "measured"
    ),
    "option_panel_unexplained": (
        "unknown: the other five option-free cells of this panel match. An open possibility, not a "
        "fact: the authors may have used the index return of the option data set instead of the "
        "French market factor"
    ),
    "paper_alpha_swap": (
        "proven: Tables IV and V print these two alphas in opposite order. Table IV prints 3.85 "
        "(realized vol) and 3.30 (expected variance), Table V prints 3.30 and 3.85. The authors' 2015 "
        "draft agrees with Table V: its appendix table on expected variance (2015-11-23, Table 8, "
        "p. 56) has 3.85 with s.e. 1.36, as does the value here. Still inferred: that the 3.30 "
        "belongs to realized vol, and that the two were exchanged. The costs and break-even in "
        "Table IV follow from the printed alphas"
    ),
    "paper_turnover_repeated": (
        "likely: the printed |dw| of 0.16 repeats the no-leverage row, and the printed costs and "
        "break-even follow from it. A cap at 1.5 cannot trade less than a cap at 1 on the same "
        "weight, and trades more whenever the weight moves between 1 and 1.5. The small difference "
        "in the alpha itself carries over and is unexplained"
    ),
    "paper_appraisal_inconsistent": (
        "the paper's Table II (p. 1622, Panel A, Mkt) prints an appraisal ratio of 0.33 for this "
        "same strategy, and its Table I (p. 1619) implies it: alpha 4.86 and RMSE 51.39 give "
        "sqrt(12) x 4.86 / 51.39 = 0.33. Table V prints 0.34"
    ),
    "revision_sized": (
        "likely cause, not proven: going back from the archived CRSP 201509 files to the older "
        "201406 files moves this cell toward the printed value, and by at least the gap; "
        "see METHOD.md"
    ),
    "revision_opposite": (
        "unknown: going back from the archived CRSP 201509 files to the older 201406 files moves "
        "this cell away from the printed value, so the measured French revision does not explain "
        "the gap, although it is larger than the gap; see METHOD.md"
    ),
    "common_component_unproven": (
        "unknown: the gap is larger than what French revisions alone do to this cell. The "
        "authors' component also holds factors that are not available here (FX, ROE, IA), which "
        "would change its loadings; the plain average of the four variances, with slightly different "
        "weights, moves the SMB alpha from 0.31 to 0.27 and the Mom alpha from 10.92 to the "
        "printed 11.00. The effect of the missing factors is not measured; see METHOD.md"
    ),
    "option_data_proprietary": (
        "needs the S&P 500 option portfolio returns of Constantinides, Jackwerth and Savov (2013), "
        "April 1986 to January 2012 (p. 1626); they rest on proprietary option data"
    ),
    "vintage_drift": (
        "likely cause, not proven: going back from the archived CRSP 201509 files to the older "
        "201406 files moves this cell toward the printed value, but by less than the gap. The "
        "authors' mid-2015 French files are not archived; see METHOD.md"
    ),
    "vintage_drift_inferred": (
        "likely cause, not measured: the authors' mid-2015 French files are not archived, and "
        "no earlier five-factor daily file is archived to measure the size of revisions; "
        "see METHOD.md"
    ),
    "unexplained": "unknown: no cause established",
    "fx_daily_data_not_public": (
        "the authors' volatility uses daily exchange-rate changes of the high and low carry "
        "portfolios supplied by Adrien Verdelhan (p. 1616); no public daily series is known"
    ),
    "hxz_2015_vintage_not_archived": (
        "no public 2015 copy of the Hou-Xue-Zhang daily and monthly factors was found; today's "
        "global-q.org files are a later reconstruction"
    ),
    BAB_REASON: (
        "not covered: BAB is built from AQR and Frazzini-Pedersen data, not from Kenneth French's "
        "library, which is the only factor source of ff-axi"
    ),
}


@dataclass(frozen=True)
class Target:
    table: str
    panel: str
    page: int
    column: str
    statistic: str
    published: Decimal
    decimals: int


@dataclass(frozen=True)
class Cell:
    target: Target
    reproduced: Decimal | None
    status: str
    reason: str | None

    @property
    def diff(self) -> Decimal | None:
        return None if self.reproduced is None else self.reproduced - self.target.published


def targets_path() -> Path:
    """The repository copy, or the copy shipped inside an installed wheel."""
    repo = Path(__file__).resolve().parents[2] / "replication" / "moreira-muir" / "targets.csv"
    if repo.is_file():
        return repo
    return Path(str(resources.files("ff_axi") / "moreira_muir_targets.csv"))


def read_targets(path: Path | None = None) -> list[Target]:
    path = path or targets_path()
    try:
        with path.open(newline="", encoding="utf-8") as fh:
            return [
                Target(
                    r["table"],
                    r["panel"],
                    int(r["page"]),
                    r["column"],
                    r["statistic"],
                    Decimal(r["published"]),
                    int(r["decimals"]),
                )
                for r in csv.DictReader(fh)
            ]
    except OSError as exc:
        raise AxiError("targets_missing", f"cannot read {path}: {exc}", EXIT_DATA) from exc


def round_to(value: float, decimals: int) -> Decimal:
    """Round to the printed decimals. Formatting rounds the exact binary value."""
    return Decimal(f"{value:.{decimals}f}")


def not_computed(t: Target) -> tuple[str, str] | None:
    """(status, reason code) of a cell that has no reproduced value."""
    return NOT_COMPUTED.get(t.column)


def fail_reason(t: Target) -> str:
    if t.table in ("I", "III"):
        measured = TABLE_ONE_REVISIONS.get((t.panel, t.column, t.statistic))
        if t.table == "I" and measured:
            return measured
        return FAIL_REASON.get(t.column, "unexplained")
    if t.table == "VII" and t.column in ("RMW", "CMA"):
        return "vintage_drift_inferred"
    if t.table in ("II", "VI"):
        if t.column == "FF3":
            return "mve_weights_from_last_subsample"
        if t.column.startswith("FF5"):
            evidenced = t.statistic == "original_sharpe"
            return "five_factor_inputs_differ" if evidenced else "five_factor_inputs_inferred"
        return "mve_weights_differ"
    if t.table == "V" and t.panel != "A":
        return "option_panel_unexplained"
    key = (t.table, t.column, t.statistic)
    if key in SWAPPED:
        return "paper_alpha_swap"
    if key in REPEATED_TURNOVER:
        return "paper_turnover_repeated"
    if key in PAPER_CAUSES:
        return PAPER_CAUSES[key]
    if t.column in CAPS and key not in REVISION_OPPOSITE:
        return "capped_rows_unexplained"
    if key in REVISION_SIZED:
        return "revision_sized"
    if key in REVISION_OPPOSITE:
        return "revision_opposite"
    return "common_component_unproven" if t.table == "VII" else "unexplained"


def table_one_values(results: dict[str, FactorResult]) -> Values:
    return {("I", p, n, s): v for n, r in results.items() for (p, s), v in r.cells.items()}


def mve_values(results: dict[str, MveResult]) -> Values:
    return {("II", p, n, s): v for n, r in results.items() for (p, s), v in r.cells.items()}


def mve_panels(targets: list[Target]) -> dict[str, tuple[str, ...]]:
    """The Panel B rows that the paper prints for each portfolio."""
    out: dict[str, tuple[str, ...]] = {}
    for t in targets:
        if t.table == "II" and t.panel != "A" and t.panel not in out.get(t.column, ()):
            out[t.column] = (*out.get(t.column, ()), t.panel)
    return out


def recession_values(results: dict[str, RecessionResult]) -> Values:
    return {("III", "", n, s): v for n, r in results.items() for s, v in r.cells.items()}


def parity_values(results: dict[str, RiskParityResult]) -> Values:
    return {("VI", "", n, s): v for n, r in results.items() for s, v in r.cells.items()}


def common_values(result: CommonResult) -> Values:
    return {("VII", "", n, s): v for n, f in result.factors.items() for s, v in f.cells.items()}


def timing_values(result: TimingResult) -> Values:
    panel = {"IV": "", "V": "A"}
    values = {(t, panel[t], column, s): v for (t, column, s), v in result.cells.items()}
    return values | {
        ("V", "B 1986-2012", column, s): v for (column, s), v in result.panel_b.cells.items()
    }


def compare(targets: list[Target], values: Values) -> list[Cell]:
    """PASS is exact equality at the printed decimals; there is no tolerance."""
    cells = []
    for t in targets:
        skipped = not_computed(t)
        if skipped:
            cells.append(Cell(t, None, *skipped))
            continue
        got = round_to(values[t.table, t.panel, t.column, t.statistic], t.decimals)
        ok = got == t.published
        cells.append(Cell(t, got, PASS if ok else FAIL, None if ok else fail_reason(t)))
    return cells


def pins_for_tables(tables: tuple[str, ...]) -> dict[str, tuple[PinnedFile, PinnedFile]]:
    """(daily, monthly) pins by family.

    Tables IV and V use the market factor only.
    """
    pins = table_one_pins()
    if not set(tables) - {"IV", "V"}:
        return {"ff3": pins["ff3"]}
    return pins


def table_one_pins(vintage: str = VINTAGE) -> dict[str, tuple[PinnedFile, PinnedFile]]:
    return {
        fam: (PINNED[f"{fam}_daily_{vintage}"], PINNED[f"{fam}_monthly_{vintage}"])
        for fam in ("ff3", "mom", "ff5")
    }


def archived_pins(vintage: str) -> dict[str, dict[str, PinnedFile]]:
    """The pinned files that exist for one French release, by family and frequency."""
    return {
        fam: {f: PINNED[k] for f in ("daily", "monthly") if (k := f"{fam}_{f}_{vintage}") in PINNED}
        for fam in ("ff3", "mom", "ff5")
    }


def load_families(
    pins: dict[str, tuple[PinnedFile, PinnedFile]], refresh: bool = False
) -> dict[str, FamilyData]:
    return {
        fam: FamilyData(
            load_daily(daily, refresh),
            load_monthly(monthly, refresh),
        )
        for fam, (daily, monthly) in pins.items()
    }


@dataclass(frozen=True)
class Run:
    values: Values
    sections: list[tuple[str, Any]]  # rendered details, in output order
    convention: dict[str, str]


def run_tables(tables: tuple[str, ...], data: dict[str, FamilyData], targets: list[Target]) -> Run:
    """Compute the requested implemented tables, each under the one global convention."""
    values: Values = {}
    sections: list[tuple[str, Any]] = []
    convention = CHOSEN.describe()
    if "I" in tables:
        one = table_one(data, CHOSEN)
        values |= table_one_values(one)
        sections.append(("samples", _samples(one)))
    if "II" in tables or "VI" in tables:
        two = table_two(data, mve_panels(targets))
        convention |= MVE.describe()
    if "II" in tables:
        values |= mve_values(two)
        sections += _mve_sections(two)
    if "III" in tables:
        three = table_three(data)
        values |= recession_values(three)
        sections += _recession_sections(three)
        convention |= {"recession_start": RECESSION_START}
    if "IV" in tables or "V" in tables:
        timing = market_timing(data["ff3"])
        values |= timing_values(timing)
        sections += _timing_sections(timing)
        convention |= TIMING.describe()
    if "VI" in tables:
        six = table_six(data, two)
        values |= parity_values(six)
        sections += _parity_sections(six)
        convention |= RISK_PARITY.describe()
    if "VII" in tables:
        seven = table_seven(data)
        values |= common_values(seven)
        sections += _common_sections(seven)
        convention |= COMMON.describe()
    return Run(values, sections, convention)


GOLDEN_GROUPS = ("I", "II", "III", "IV_V", "VI", "VII")


def golden_record(group: str = "I") -> dict[str, Any]:
    """Reproduced values and input hashes, for the committed golden files.

    Each group is one table, except "IV_V": those two tables share one run.
    """
    tables = tuple(group.split("_"))
    pins = pins_for_tables(tables)
    targets = [t for t in read_targets() if t.table in tables]
    run = run_tables(tables, load_families(pins), targets)
    values, convention = run.values, run.convention
    cells = compare(targets, values)

    def key(t: Target) -> str:
        head = t.table if group == "IV_V" else t.panel
        return f"{head}/{t.column}/{t.statistic}".removeprefix("/")

    return {
        "convention": convention,
        "inputs": {p.id: p.sha256 for pair in pins.values() for p in pair},
        "cells": {
            key(c.target): {
                "value": round(
                    values[c.target.table, c.target.panel, c.target.column, c.target.statistic], 6
                ),
                "reproduced": str(c.reproduced),
                "status": c.status,
            }
            for c in cells
            if c.reproduced is not None
        },
    }


# --------------------------------------------------------------- rendering


def number(x: Decimal | None) -> float | int | None:
    if x is None:
        return None
    return int(x) if x.as_tuple().exponent == 0 else float(x)


CLAIM_PREFIX = "mm2017"


def claim_id(t: Target) -> str:
    """The id of a published cell, as `verify` takes it."""
    parts = [CLAIM_PREFIX, t.table, t.panel, t.column, t.statistic]
    return "-".join(p.replace(" ", "_") for p in parts if p)


def _cell_row(c: Cell) -> list[Any]:
    t = c.target
    return [
        t.table,
        t.panel,
        t.page,
        t.column,
        t.statistic,
        number(t.published),
        number(c.reproduced),
        number(c.diff),
        c.status,
        c.reason,
    ]


_CELL_COLUMNS = [
    "table",
    "panel",
    "page",
    "column",
    "statistic",
    "published",
    "reproduced",
    "diff",
    "status",
    "reason",
]


TIMING_METHOD = [
    (
        "method_tables_IV_V",
        (
            "market factor only; |dw| is the mean absolute monthly change in weight; alpha after "
            "costs = alpha - 12 x cost x |dw|; break-even = alpha / (12 x |dw|); Sharpe and "
            "appraisal ratio (alpha / RMSE) are monthly x sqrt(12)"
        ),
    ),
    (
        "look_ahead_tables_IV_V",
        (
            "c of each strategy and the autoregression (AR) coefficients are full-sample estimates "
            "and look ahead; given them, the weight of month t uses only data to month t-1"
        ),
    ),
]


MVE_METHOD = [
    (
        "method_table_II",
        (
            "b = Sigma^-1 mu of the monthly factor returns, scaled to sum to one, applied to daily "
            "and monthly returns; the portfolio is managed with its own RV_(t-1) (eq. 5, p. 1621)"
        ),
    ),
    (
        "look_ahead_table_II",
        (
            "the MVE weights b and c are full-sample estimates and look ahead, in Panel B too: the "
            "subsample rows split the full-sample series and do not re-estimate b or c"
        ),
    ),
    (
        "subsample_edges_table_II",
        (
            "Panel B breaks fall after 1954-12 and 1984-12, one year before the printed labels: all "
            "six Mkt cells match there and only one with the labelled years; see METHOD.md"
        ),
    ),
]
RECESSION_METHOD = [
    (
        "method_table_III",
        (
            "f_managed_t = a0 + a1 rec_t + beta0 f_t + beta1_rec rec_t f_t + e_t; rec_t is 1 from the "
            "month after an NBER peak through the trough month, 0 otherwise"
        ),
    ),
    ("recession_source", f"NBER monthly chronology, {NBER_URL}"),
]


PARITY_METHOD = [
    (
        "method_table_VI",
        (
            "managed Table II portfolio on the static portfolio and RP_t = sum_i b_i f_i,t, "
            "b_i = (1/sigma_i) / sum_j (1/sigma_j); sigma_i is the standard deviation of the "
            f"{WINDOW_MONTHS} monthly returns to month t-1 (p. 1630; Asness, Frazzini and Pedersen "
            "2012, p. 48). With one factor (Mkt) RP is the portfolio itself, so the control is "
            "left out and the regression is that of Table II"
        ),
    ),
    (
        "window_table_VI",
        (
            f"the printed N leaves no room for a {WINDOW_MONTHS}-month start-up: the first "
            "months use the past months that exist, and equal weights while fewer than two exist"
        ),
    ),
    (
        "look_ahead_table_VI",
        (
            "the risk parity weights use past months only; the MVE weights b and c are the "
            "full-sample estimates of Table II and look ahead"
        ),
    ),
]
COMMON_METHOD = [
    (
        "method_table_VII",
        (
            "f_managed_t = c / PC_(t-1) * f_t with one PC for all factors: the first principal "
            "component of the realized variances of Mkt, SMB, HML and Mom (1926-11 to 2015-03), as "
            "correlation-matrix loadings times the variances themselves, not centred, so it is "
            "positive (p. 1631). RMW and CMA are scaled by it but are not in it"
        ),
    ),
    (
        "departure_table_VII",
        (
            "the paper's component covers all its factors (p. 1630); FX, ROE and IA are missing "
            "here because their data is not public, and RMW and CMA are left out because the "
            "printed cells fit better without them"
        ),
    ),
    (
        "look_ahead_table_VII",
        (
            "the loadings of the component and c are full-sample estimates and look ahead; given "
            "them, the weight of month t uses realized variances of month t-1 only"
        ),
    ),
]


def _mve_sections(results: dict[str, MveResult]) -> list[tuple[str, Any]]:
    return [
        (
            "portfolios",
            ToonTable(
                ["column", "start", "end", "N", "c", "max_sharpe"],
                [
                    [
                        n,
                        month_label(int(r.managed.months[0])),
                        month_label(int(r.managed.months[-1])),
                        r.managed.months.size,
                        round(r.managed.c, 6),
                        round(r.max_sharpe, 4),
                    ]
                    for n, r in results.items()
                ],
            ),
        ),
        (
            "mve_weights",
            ToonTable(
                ["column", "factor", "weight"],
                [
                    [n, factor, round(float(b), 6)]
                    for n, r in results.items()
                    for factor, b in zip(r.members, r.weights, strict=True)
                ],
            ),
        ),
        (
            "subsamples",
            ToonTable(
                ["column", "panel", "start", "end", "N", "c"],
                [
                    [n, panel, month_label(p.start), month_label(p.end), p.n, round(p.c, 6)]
                    for n, r in results.items()
                    for panel, p in r.panel_b.items()
                ],
            ),
        ),
    ]


def _parity_sections(results: dict[str, RiskParityResult]) -> list[tuple[str, Any]]:
    return [
        (
            "risk_parity_samples",
            ToonTable(
                ["column", "start", "end", "N", "short_window_months", "parity_beta"],
                [
                    [
                        n,
                        month_label(r.start),
                        month_label(r.end),
                        r.cells["N"],
                        r.short_window_months if len(r.members) > 1 else 0,
                        None if r.parity_beta is None else round(r.parity_beta, 6),
                    ]
                    for n, r in results.items()
                ],
            ),
        ),
        (
            "risk_parity_mean_weights",
            ToonTable(
                ["column", "factor", "weight"],
                [
                    [n, factor, round(float(b), 6)]
                    for n, r in results.items()
                    for factor, b in zip(r.members, r.mean_weights, strict=True)
                ],
            ),
        ),
    ]


def _common_sections(r: CommonResult) -> list[tuple[str, Any]]:
    return [
        (
            "common_component",
            ToonTable(
                ["factor", "loading", "weight"],
                [
                    [n, round(float(v), 6), round(float(w), 6)]
                    for n, v, w in zip(
                        r.series.members, r.series.loadings, r.series.weights, strict=True
                    )
                ],
            ),
        ),
        ("common_component_variance_share", round(r.series.share, 4)),
        (
            "common_samples",
            ToonTable(
                ["column", "start", "end", "N", "c"],
                [
                    [n, month_label(f.start), month_label(f.end), f.cells["N"], round(f.c, 6)]
                    for n, f in r.factors.items()
                ],
            ),
        ),
    ]


def _recession_sections(results: dict[str, RecessionResult]) -> list[tuple[str, Any]]:
    return [
        (
            "recession_samples",
            ToonTable(
                ["column", "start", "end", "N", "recession_months", "c"],
                [
                    [
                        n,
                        month_label(r.start),
                        month_label(r.end),
                        r.cells["N"],
                        r.recession_months,
                        round(r.c, 6),
                    ]
                    for n, r in results.items()
                ],
            ),
        )
    ]


def _samples(results: dict[str, FactorResult]) -> ToonTable:
    return ToonTable(
        ["column", "start", "end", "N", "c"],
        [
            [
                n,
                month_label(results[n].start),
                month_label(results[n].end),
                int(results[n].cells[("A", "N")]),
                round(results[n].c, 6),
            ]
            for n in FACTORS
        ],
    )


def _timing_sections(r: TimingResult) -> list[tuple[str, Any]]:
    k = r.constants

    def sample(name: str) -> list[Any]:
        months = r.months[~np.isnan(r.weights[name])]
        return [month_label(int(months[0])), month_label(int(months[-1])), months.size]

    return [
        (
            "strategies",
            ToonTable(
                ["column", "weight", "start", "end", "N", "c"],
                [
                    [n, rule, *sample(n), round(k.c.get(n, k.c["realized_variance"]), 6)]
                    for n, rule in STRATEGIES.items()
                ],
            ),
        ),
        (
            "variance_forecast",
            {
                "model": k.ar.model,
                "lags": FORECAST_MODELS[k.ar.model].lags,
                "a": round(k.ar.a, 6),
                **{f"phi{i}": round(p, 6) for i, p in enumerate(k.ar.phi, 1)},
                "s2": round(k.ar.s2, 6),
                "note": (
                    "the authors' drafts use 3 lags of realized log variance for this strategy "
                    "(2015-11-23, p. 9; 2016-04-06, p. 55), with the alpha, standard error and N of "
                    "this column. The published notes to Tables IV and V say 'an AR(1) for log "
                    "variance', which matches no cell of this strategy"
                ),
            },
        ),
        (
            "table_V_panel_B_sample",
            {
                "columns": "buy_and_hold,vol_timing",
                "start": month_label(r.panel_b.start),
                "end": month_label(r.panel_b.end),
                "N": r.panel_b.n,
                "c": round(r.panel_b.c, 6),
            },
        ),
        (
            "paper_inconsistency",
            (
                "Table IV prints alpha 3.85 for realized vol and 3.30 for expected variance; "
                "Table V prints 3.30 and 3.85. Each strategy is computed once, and the same value "
                "is compared with both tables"
            ),
        ),
    ]


LOOK_AHEAD = (
    "c is a full-sample constant as in the paper (p. 1616, footnote 6); it looks "
    "ahead in the level of exposure only and cannot be used in real time"
)
SOURCE = "CRSP via Kenneth R. French data library, Wayback Machine captures"
STATUSES = (PASS, FAIL, NOT_REPLICABLE, NOT_IMPLEMENTED)


@dataclass(frozen=True)
class Replication:
    """Everything the command output and the report are rendered from."""

    tables: tuple[str, ...]
    targets: list[Target]
    cells: list[Cell]  # one per target, in the order of targets.csv
    pins: dict[str, tuple[PinnedFile, PinnedFile]]
    data: dict[str, FamilyData]
    run: Run

    @property
    def inputs(self) -> list[PinnedFile]:
        return [p for pair in self.pins.values() for p in pair]


def compute(table: str | None, refresh: bool = False) -> Replication:
    """Compare the requested tables (all by default) with the published cells."""
    wanted = TABLES if table is None else (table,)
    targets = [t for t in read_targets() if t.table in wanted]
    pins = pins_for_tables(wanted)
    data = load_families(pins, refresh)
    run = run_tables(wanted, data, targets)
    return Replication(wanted, targets, compare(targets, run.values), pins, data, run)


def count_statuses(cells: list[Cell]) -> dict[str, int]:
    return {s: sum(c.status == s for c in cells) for s in STATUSES}


def summarize(cells: list[Cell]) -> dict[str, Any]:
    """Counts of the cell rows. The exit code is 0 only when every cell passes."""
    count = count_statuses(cells)
    ok = bool(cells) and count[PASS] == len(cells)
    return {
        "cells": len(cells),
        "computed": count[PASS] + count[FAIL],
        "passed": count[PASS],
        "failed": count[FAIL],
        "not_replicable": count[NOT_REPLICABLE],
        "not_implemented": count[NOT_IMPLEMENTED],
        "result": "all requested cells match" if ok else "not all requested cells match",
        "exit": 0 if ok else EXIT_MISMATCH,
    }


def reason_table(cells: list[Cell]) -> ToonTable:
    used = dict.fromkeys(c.reason for c in cells if c.reason)
    return ToonTable(["code", "detail"], [[code, REASONS[code]] for code in used])


def method_items(wanted: tuple[str, ...], convention: dict[str, str]) -> list[tuple[str, Any]]:
    """The convention, method and look-ahead labels of the requested tables."""
    return [
        ("convention", convention),
        (
            "method",
            (
                "f_managed_t = c / RV_(t-1) * f_t; RV_(t-1) from the daily returns of the "
                "previous calendar month; alpha, alpha_se and RMSE are monthly x 12"
                + ("; Table VII has PC_(t-1) in place of RV_(t-1)" if "VII" in wanted else "")
            ),
        ),
        *(MVE_METHOD if "II" in wanted else []),
        *(RECESSION_METHOD if "III" in wanted else []),
        *(TIMING_METHOD if {"IV", "V"} & set(wanted) else []),
        *(PARITY_METHOD if "VI" in wanted else []),
        *(COMMON_METHOD if "VII" in wanted else []),
        ("look_ahead", LOOK_AHEAD),
    ]


SHORT_CELLS = ["id", "published", "reproduced", "status"]
CELL_FIELDS = ["id", *_CELL_COLUMNS]


def preview(cells: list[Cell]) -> tuple[list[Cell], list[tuple[str, Any]]]:
    """The cells to print without --full, and the line that says so when some are left out."""
    if len(cells) <= PREVIEW_OVER:
        return cells, []
    shown = [c for c in cells if c.status != PASS][:PREVIEW_ROWS]
    kind = "that do not pass" if shown else "of all"
    shown = shown or cells[:PREVIEW_ROWS]
    return shown, [("cells_shown", f"{len(shown)} of {len(cells)}; the first {kind}")]


def short_table(
    cells: list[Cell], columns: list[str], rows: list[list[Any]], default: list[str], view: View
) -> ToonTable:
    """`rows` (one per cell, under `columns`) with the claim id, cut to the fields of `view`."""
    table = ToonTable(
        ["id", *columns], [[claim_id(c.target), *row] for c, row in zip(cells, rows, strict=True)]
    )
    return select(table, default, view)


def reason_counts(cells: list[Cell]) -> ToonTable:
    used = dict.fromkeys(c.reason for c in cells if c.reason)
    return ToonTable(
        ["code", "cells"], [[code, sum(c.reason == code for c in cells)] for code in used]
    )


def _short_replication(
    head: list[tuple[str, Any]], cells: list[Cell], table: str | None, view: View
) -> str:
    """Totals, a few fields a cell, and the way to the rest."""
    summary = summarize(cells)
    items = [*head, ("summary", summary)]
    if not table:
        counts = [[t, [c for c in cells if c.target.table == t]] for t in TABLES]
        items.append(
            (
                "by_table",
                ToonTable(
                    ["table", "cells", "pass", "fail", "not_replicable"],
                    [
                        [
                            t,
                            len(own),
                            *(count_statuses(own)[s] for s in (PASS, FAIL, NOT_REPLICABLE)),
                        ]
                        for t, own in counts
                    ],
                ),
            )
        )
    shown, note = preview(cells)
    again = "ff-axi replicate moreira-muir" + (f" --table {table}" if table else "")
    hints = [
        "run `ff-axi verify <id>` for one cell, with its reason and inputs",
        f"run `{again} --full` for every cell and field, with the method and the input checksums",
        f"run `{again} --fields reason` to add fields",
    ]
    if not table:
        hints.append("run `ff-axi replicate moreira-muir --table I` for one table, I to VII")
    hints.append("run `ff-axi replicate moreira-muir --report` to write the side-by-side report")
    items += [
        *note,
        (
            "cells",
            short_table(shown, _CELL_COLUMNS, [_cell_row(c) for c in shown], SHORT_CELLS, view),
        ),
        ("reasons", reason_counts(cells)),
        ("look_ahead", LOOK_AHEAD),
        ("help", hints),
    ]
    return encode(items)


def replicate(table: str | None, refresh: bool = False, view: View = SHORT) -> tuple[str, int]:
    """Render the replication. Exit 0 only when every requested cell passes."""
    r = compute(table, refresh)
    wanted, cells, run = r.tables, r.cells, r.run

    head: list[tuple[str, Any]] = [
        ("vintage", int(VINTAGE)),
        ("source", SOURCE),
        ("paper", PAPER),
        ("tables", ",".join(wanted)),
    ]
    summary = summarize(cells)
    if not view.full:
        return _short_replication(head, cells, table, view), summary["exit"]
    body: list[tuple[str, Any]] = [
        ("cells", ToonTable(_CELL_COLUMNS, [_cell_row(c) for c in cells])),
        *run.sections,
        ("summary", summary),
    ]
    body += [
        ("reasons", reason_table(cells)),
        *method_items(wanted, run.convention),
        (
            "inputs",
            ToonTable(
                ["id", "vintage", "url", "sha256"],
                [[p.id, int(p.vintage), p.url, p.sha256] for p in r.inputs],
            ),
        ),
    ]
    if table:
        hints = ["read replication/moreira-muir/METHOD.md for the convention search and evidence"]
    else:
        hints = [f"run `ff-axi replicate moreira-muir --table {t}` for one table" for t in TABLES]
    hints.append("run `ff-axi replicate moreira-muir --report` to write the side-by-side report")
    body.append(("help", hints))
    return encode(head + body), summary["exit"]
