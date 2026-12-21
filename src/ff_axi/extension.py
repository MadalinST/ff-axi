"""`ff-axi replicate moreira-muir --extend`: the paper's method on data up to today.

This is an extension, not a replication, and it has no pass or fail. The construction is the one of
the Table I replication (METHOD.md) on the current French files, over two periods:

paper        the paper's own months, to 2015-04, on the latest release of the files
full         every month from the paper's first month to the latest one

The full period contains every month of the paper, so it is not an independent test of it. The
option `--after-paper` adds a third period, `after_paper`: the months after 2015-04 on their own.

and three ways to set the constant c of `managed_t = c / RV_(t-1) * f_t`:

full_sample_c      c from every month of the period itself, as the paper does. It looks ahead.
fixed_c_paper_end  c from the paper's sample alone, held fixed afterwards. Nothing later is used.
expanding_c        c of month t from the months before t. Nothing later is used.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from .data import CurrentFile, month_label
from .errors import EXIT_DATA, AxiError
from .extension_timing import (
    LOOK_AHEAD as TIMING_LOOK_AHEAD,
)
from .extension_timing import (
    TimingExtension,
    costs_table,
    extend_timing,
    performance_table,
    timing_findings,
    utility_curves,
    utility_table,
)
from .moreira_muir import CHOSEN, FACTORS, Fit, managed_return, ols
from .paper_volmanage import MIN_HISTORY, PaperManaged, managed_sample, paper_volmanage
from .replicate import BAB_REASON, PAPER, Cell, Replication, compute, summarize
from .timing import sharpe_ratio
from .toon import Table as ToonTable
from .toon import encode
from .vintages import MIXED, clip_to, load_current

PAPER_END = CHOSEN.end_month  # 2015-04
AFTER_START = PAPER_END + 1
SHORT_MONTHS = 240  # a sample under 20 years is called short
CRITICAL_T = 1.96  # |t| at or above this is distinguishable from zero at the 5 percent level

SOURCE = (
    "CRSP via Kenneth R. French data library, current files in the user cache; the replication "
    "counts and the paper's first months come from the pinned Wayback Machine captures"
)
LABEL = (
    "EXTENSION, NOT A REPLICATION. The method of Moreira and Muir (2017) on the latest data, from "
    "the start of the paper's sample to the latest month. It has no pass or fail"
)
CAVEAT = (
    "The full period contains all the months of the paper, so it is not an independent test of "
    "the paper. All results are before trading costs"
)
PERIODS = {
    "paper": "the paper's own months, first month to 2015-04, on the latest data release",
    "full": "the first month of the paper to the latest month; it contains the paper's months",
}
AFTER_PERIODS = {
    "after_paper": "the months after 2015-04 to the latest month, on their own (--after-paper)"
}
SCALINGS = {
    "full_sample_c": "c from every month of the period itself, as in the paper; looks ahead",
    "expanding_c": f"c of month t from the months before t, {MIN_HISTORY} needed; no look ahead",
}
AFTER_SCALINGS = {
    "fixed_c_paper_end": "c from the paper's sample (to 2015-04) held fixed; no look ahead",
}
AFTER_HELP = (
    "run `ff-axi replicate moreira-muir --extend --after-paper` to add the months after the "
    "paper's sample on their own"
)
LOOK_AHEAD = {"full_sample_c": True, "fixed_c_paper_end": False, "expanding_c": False}
INVESTABLE = (
    "expanding_c is a version a real investor could have run: the weight of month t uses only "
    "returns and variances of earlier months. full_sample_c is the paper's own construction, "
    "whose c uses every month of the period, and so looks ahead in the level of exposure"
)
AFTER_INVESTABLE = (
    "fixed_c_paper_end is also a version a real investor could have run: c is set from the "
    "paper's sample and held"
)
READING_RULE = (
    f"alpha is called present or absent only when |t| >= {CRITICAL_T} (5 percent, "
    "heteroskedasticity-robust HC1); otherwise it is not distinguishable from zero, which is not "
    f"the same as zero. A sample under {SHORT_MONTHS} months (20 years) is called short: its "
    "standard errors are wide. With full_sample_c the managed and the original factor have the "
    "same volatility in a period, so the alphas of the paper's months and of the full period are "
    "on one scale and their difference is the change. It is a change in a point estimate, not a "
    "test, because the two periods share the paper's months. Sharpe ratios are point estimates "
    "and are not tested"
)
AFTER_READING_RULE = (
    "alpha_vs_paper_t tests the after-paper alpha against the alpha of the paper's own months, "
    "treating the two samples as independent. It is computed on the full_sample_c rows only; for "
    "a constant c the t-statistic of an alpha does not depend on c"
)
NOT_EXTENDED = {
    "BAB": "not covered: its data is not from the French library",
    "FX": "the daily exchange-rate series of the paper is not public",
    "ROE": "ff-axi has no source for it: the q-factors of the paper's time are not archived",
    "IA": "ff-axi has no source for it: the q-factors of the paper's time are not archived",
}

# (period, scaling, start, end) of each result row; fixed_c_paper_end needs the paper's c
CUTS = (
    ("paper", "full_sample_c", None, PAPER_END),
    ("full", "full_sample_c", None, None),
    ("full", "expanding_c", None, None),
)
AFTER_CUTS = (
    ("after_paper", "full_sample_c", AFTER_START, None),
    ("after_paper", "fixed_c_paper_end", AFTER_START, None),
    ("after_paper", "expanding_c", AFTER_START, None),
)


@dataclass(frozen=True)
class Result:
    factor: str
    period: str
    scaling: str
    run: PaperManaged

    @property
    def look_ahead(self) -> bool:
        return LOOK_AHEAD[self.scaling]

    @property
    def n(self) -> int:
        return int(self.run.months.size)

    @property
    def first(self) -> int:
        return int(self.run.months[0])

    @property
    def last(self) -> int:
        return int(self.run.months[-1])

    @property
    def fit(self) -> Fit:
        return self.run.fit

    @property
    def alpha(self) -> float:
        return float(self.fit.coef[0])

    @property
    def alpha_se(self) -> float:
        return float(self.fit.se_hc1[0])

    @property
    def alpha_t(self) -> float:
        return self.alpha / self.alpha_se

    @property
    def beta(self) -> float:
        return float(self.fit.coef[1])

    @property
    def beta_se(self) -> float:
        return float(self.fit.se_hc1[1])

    @property
    def c(self) -> float:
        """The constant, or the last one when it changes every month."""
        return float(self.run.c[-1])

    @property
    def sharpe_raw(self) -> float:
        return sharpe_ratio(self.run.raw)

    @property
    def sharpe_managed(self) -> float:
        return sharpe_ratio(self.run.managed)

    @property
    def short(self) -> bool:
        return self.n < SHORT_MONTHS


def reading(alpha: float, se: float) -> str:
    """What the alpha can be said to be, from its t-statistic alone."""
    t = alpha / se
    if abs(t) < CRITICAL_T:
        return "not distinguishable from zero"
    return "positive, distinguishable from zero" if t > 0 else "negative, distinguishable from zero"


def difference_t(later: Result, paper: Result) -> float:
    """t-statistic of the later alpha less the paper's, for two independent samples."""
    return (later.alpha - paper.alpha) / float(np.hypot(later.alpha_se, paper.alpha_se))


def fixed_c(factor: str, monthly: Any, daily: Any, c: float, start: int) -> PaperManaged:
    """Months from `start` managed with a constant c given in advance."""
    m, keep = managed_sample(factor, monthly, daily, "full", start, None)
    raw, lagged = m.buy_hold[keep], m.lagged_rv[keep]
    managed = managed_return(raw, lagged, c)
    return PaperManaged(
        m.months[keep], raw, np.full(raw.size, c), c / lagged, managed, ols(12 * managed, 12 * raw)
    )


def factor_results(name: str, monthly: Any, daily: Any, after_paper: bool = False) -> list[Result]:
    """The three rows of one factor, and with after_paper the three of the later months."""
    column = FACTORS[name][1]
    out: list[Result] = []
    paper_c = float("nan")
    for period, scaling, start, end in CUTS + (AFTER_CUTS if after_paper else ()):
        if scaling == "fixed_c_paper_end":
            run = fixed_c(column, monthly, daily, paper_c, AFTER_START)
        else:
            c_mode = "expanding" if scaling == "expanding_c" else "full"
            run = paper_volmanage(column, monthly, daily, c_mode, start, end)
        if period == "paper":
            paper_c = float(run.c[0])
        out.append(Result(name, period, scaling, run))
    return out


@dataclass(frozen=True)
class Extension:
    releases: list[str]
    files: list[CurrentFile]
    results: list[Result]
    not_extended: list[list[Any]]
    replication: dict[str, Any]
    published: ToonTable
    pinned_files: list[Any]
    timing: TimingExtension
    after_paper: bool = False

    def get(self, factor: str, period: str, scaling: str) -> Result:
        return next(
            r for r in self.results if (r.factor, r.period, r.scaling) == (factor, period, scaling)
        )

    @property
    def factors(self) -> list[str]:
        return list(dict.fromkeys(r.factor for r in self.results))

    @property
    def latest(self) -> int:
        return max(r.last for r in self.results)

    @property
    def release(self) -> str:
        return ",".join(self.releases)


# --------------------------------------------------- published values next to the extension

PANEL_A = ("beta", "beta_se", "alpha", "alpha_se", "N", "R2", "RMSE")


def paper_period_values(r: Result) -> dict[str, float]:
    """The Table I Panel A statistics of the paper-period row, as in the replication."""
    f = r.fit
    return {
        "beta": r.beta,
        "beta_se": r.beta_se,
        "alpha": r.alpha,
        "alpha_se": r.alpha_se,
        "N": f.n,
        "R2": f.r2,
        "RMSE": f.rmse(CHOSEN.rmse_dof),
    }


def _cell_lookup(cells: list[Cell]) -> dict[tuple[str, str], Cell]:
    return {
        (c.target.column, c.target.statistic): c
        for c in cells
        if c.target.table == "I" and c.target.panel == "A"
    }


def published_table(results: list[Result], cells: list[Cell]) -> ToonTable:
    """Per statistic: published value, replication on the pinned files and its status, this run."""
    lookup = _cell_lookup(cells)
    rows = []
    for res in (x for x in results if x.period == "paper"):
        for stat, value in paper_period_values(res).items():
            cell = lookup[res.factor, stat]
            t = cell.target
            rows.append(
                [
                    res.factor,
                    stat,
                    float(t.published),
                    None if cell.reproduced is None else float(cell.reproduced),
                    cell.status,
                    round(value, t.decimals),
                ]
            )
    return ToonTable(
        ["factor", "statistic", "published", "replication_201509", "replication_status", "latest"],
        rows,
    )


# ---------------------------------------------------------------------------------- run


def not_extended() -> list[list[Any]]:
    """Factors that stay out, each with its reason."""
    return [[name, reason] for name, reason in NOT_EXTENDED.items()]


def compute_extension(
    r: Replication, refresh: bool = False, after_paper: bool = False
) -> Extension:
    """The extension on today's French files, built on the replication r (all tables)."""
    data, files = load_current(list(r.data), refresh)
    cut = {f: clip_to(data[f], r.data[f], f, data[f].monthly.last_month) for f in r.data}
    results = [
        res
        for name, (family, _) in FACTORS.items()
        for res in factor_results(name, cut[family].monthly, cut[family].daily, after_paper)
    ]
    count = summarize(r.cells)
    covered = sum(c.reason == BAB_REASON for c in r.cells)
    replication = {
        "cells": count["cells"],
        "computable": count["computed"],
        "match": count["passed"],
        "differ": count["failed"],
        "not_replicable": count["not_replicable"],
        "note": (
            f"The replication matches the paper in {count['passed']} of {count['computed']} "
            f"computable cells; {count['failed']} differ and {count['not_replicable']} are not "
            f"replicable ({count['not_replicable'] - covered} need non-public data and {covered} "
            "are BAB, which is not covered). Read the extension as the same method on new data, "
            "not as a confirmation of the paper"
        ),
    }
    releases = list(dict.fromkeys(f.vintage for f in files))
    return Extension(
        releases,
        files,
        results,
        not_extended(),
        replication,
        published_table(results, r.cells),
        r.inputs,
        extend_timing(cut["ff3"]),
        after_paper,
    )


# ------------------------------------------------------------------------------ findings


def _num(x: float, digits: int = 2) -> str:
    return f"{x:.{digits}f}"


def _alpha_text(res: Result) -> str:
    return (
        f"alpha {_num(res.alpha)} percent a year (s.e. {_num(res.alpha_se)}, t {_num(res.alpha_t)}), "
        f"{reading(res.alpha, res.alpha_se)}"
    )


def _signed(x: float, digits: int = 2) -> str:
    return f"{x:+.{digits}f}"


def factor_finding(ext: Extension, factor: str) -> str:
    """One factor over the full period, with the change from the paper's months; plain words."""
    paper = ext.get(factor, "paper", "full_sample_c")
    full = ext.get(factor, "full", "full_sample_c")
    expanding = ext.get(factor, "full", "expanding_c")
    return " ".join(
        [
            (
                f"{factor}: over the full period ({month_label(full.first)} to "
                f"{month_label(full.last)}, N {full.n}) with the paper's method, c from the whole "
                f"period, {_alpha_text(full)}. Sharpe ratio, original against managed: "
                f"{_num(full.sharpe_raw)} against {_num(full.sharpe_managed)}."
            ),
            (
                f"In the paper's own months ({month_label(paper.first)} to "
                f"{month_label(paper.last)}, N {paper.n}) on the latest data: {_alpha_text(paper)}; "
                f"Sharpe ratio {_num(paper.sharpe_raw)} against {_num(paper.sharpe_managed)}."
            ),
            (
                f"Change from the paper's period to the full period: alpha "
                f"{_signed(full.alpha - paper.alpha)} percent a year, Sharpe ratio of the original "
                f"{_signed(full.sharpe_raw - paper.sharpe_raw)}, of the managed "
                f"{_signed(full.sharpe_managed - paper.sharpe_managed)}."
            ),
            (
                f"With c from earlier months only, which a real investor could have run "
                f"({month_label(expanding.first)} to {month_label(expanding.last)}, N "
                f"{expanding.n}): {_alpha_text(expanding)}; Sharpe ratio {_num(expanding.sharpe_raw)} "
                f"against {_num(expanding.sharpe_managed)}."
            ),
        ]
    )


def overall_finding(ext: Extension) -> str:
    """The full period over all factors, from the rows."""
    full = {f: ext.get(f, "full", "full_sample_c") for f in ext.factors}
    paper = {f: ext.get(f, "paper", "full_sample_c") for f in ext.factors}
    clear = [f for f, r in full.items() if abs(r.alpha_t) >= CRITICAL_T]
    unclear = [f for f in full if f not in clear]
    higher = [f for f in full if full[f].sharpe_managed > full[f].sharpe_raw]
    lower_alpha = [f for f in full if full[f].alpha < paper[f].alpha]
    text = (
        f"Full period, from the start of the paper's sample to {month_label(ext.latest)}: the "
        f"alpha of the managed factor is distinguishable from zero for "
        f"{', '.join(clear) if clear else 'no factor'}"
        f"{'; it is not distinguishable from zero for ' + ', '.join(unclear) if unclear else ''}. "
        f"The managed Sharpe ratio is above the original one for "
        f"{', '.join(higher) if higher else 'no factor'} (point estimates, not tested). "
        f"The alpha is lower than in the paper's months for "
        f"{', '.join(lower_alpha) if lower_alpha else 'no factor'}. "
    )
    return text + CAVEAT + "."


def after_paper_factor_finding(ext: Extension, factor: str) -> str:
    """One factor in plain words, from its own numbers; nothing is stated that the t says no to."""
    paper = ext.get(factor, "paper", "full_sample_c")
    fixed = ext.get(factor, "after_paper", "fixed_c_paper_end")
    expanding = ext.get(factor, "after_paper", "expanding_c")
    own = ext.get(factor, "after_paper", "full_sample_c")
    short = " This is a short sample." if fixed.short else ""
    parts = [
        (
            f"{factor}: in the paper's own months ({month_label(paper.first)} to "
            f"{month_label(paper.last)}, {paper.n} months) the latest data give {_alpha_text(paper)}."
        ),
        (
            f"After the paper ({month_label(fixed.first)} to {month_label(fixed.last)}, {fixed.n} "
            f"months) a real investor with c fixed at the paper's end gets {_alpha_text(fixed)}; "
            f"with c from earlier months, {_alpha_text(expanding)}.{short}"
        ),
    ]
    t = difference_t(own, paper)
    if abs(t) < CRITICAL_T:
        parts.append(
            f"Against the paper's alpha, on the same volatility scale, the difference is not "
            f"distinguishable from zero (t {_num(t)}): the data do not show a change."
        )
    else:
        parts.append(
            f"Against the paper's alpha, on the same volatility scale, the after-paper alpha is "
            f"distinguishably {'higher' if t > 0 else 'lower'} (t {_num(t)})."
        )
    parts.append(
        f"Sharpe ratio, original against managed: {_num(fixed.sharpe_raw)} against "
        f"{_num(fixed.sharpe_managed)} (fixed c) and {_num(expanding.sharpe_managed)} "
        f"(expanding c); with the paper's own c over these months, which looks ahead: "
        f"{_num(own.sharpe_managed)}."
    )
    return " ".join(parts)


def after_paper_overall_finding(ext: Extension) -> str:
    """The after-paper picture over all factors, counted from the rows."""
    after = [(f, ext.get(f, "after_paper", "fixed_c_paper_end")) for f in ext.factors]
    exp = {f: ext.get(f, "after_paper", "expanding_c") for f in ext.factors}
    clear = [f for f, r in after if max(abs(r.alpha_t), abs(exp[f].alpha_t)) >= CRITICAL_T]
    changed = {
        f: difference_t(
            ext.get(f, "after_paper", "full_sample_c"), ext.get(f, "paper", "full_sample_c")
        )
        for f in ext.factors
    }
    changed = {f: t for f, t in changed.items() if abs(t) >= CRITICAL_T}
    below = [
        f
        for f, r in after
        if r.sharpe_managed < r.sharpe_raw and exp[f].sharpe_managed < r.sharpe_raw
    ]
    n = len(after)
    text = (
        f"After the paper, {len(clear)} of {n} factors have an alpha, for a real investor, that is "
        f"distinguishable from zero{' (' + ', '.join(clear) + ')' if clear else ''}; for the other "
        f"{n - len(clear)} the data cannot say whether volatility timing worked. "
    )
    text += (
        "The after-paper alpha is distinguishably different from the paper's alpha for "
        + ", ".join(f"{f} ({'higher' if t > 0 else 'lower'})" for f, t in changed.items())
        + ". "
        if changed
        else "For no factor is the after-paper alpha distinguishable from the paper's alpha. "
    )
    text += (
        f"The managed Sharpe ratio is below the original one in {len(below)} of {n} factors in "
        "both investable versions (point estimates, not tested)."
    )
    if after[0][1].short:
        text += (
            f" The after-paper sample is short ({after[0][1].n} months): only a large alpha "
            "could stand out against its standard error."
        )
    return text


# ------------------------------------------------------------------------------- chart


def chart_series(ext: Extension, factor: str = "Mkt") -> dict[str, Any]:
    """Growth of 1 in the original and the managed factor, on the months of the expanding c."""
    expanding = ext.get(factor, "full", "expanding_c").run
    full = ext.get(factor, "full", "full_sample_c").run
    keep = np.isin(full.months, expanding.months)
    growth = {
        "original": expanding.raw,
        "managed_full_c": full.managed[keep],
        "managed_expanding_c": expanding.managed,
    }
    out = {name: np.cumprod(1 + x / 100) for name, x in growth.items()}
    if any((1 + x / 100 <= 0).any() for x in growth.values()):
        raise ValueError(f"{factor}: a month loses more than 100 percent, growth is undefined")
    return {"months": expanding.months, **out}


_COLORS = {"original": "#444444", "managed_full_c": "#1f5fbf", "managed_expanding_c": "#d9730d"}
_NAMES = {
    "original": "original market (Mkt-RF)",
    "managed_full_c": "managed, c from the full sample (looks ahead)",
    "managed_expanding_c": "managed, c from earlier months only (investable)",
}


def chart_svg(series: dict[str, Any]) -> str:
    """Growth of 1 on a log scale as inline SVG, the end of the paper's sample marked."""
    w, h, left, right, top, bottom = 940, 460, 70, 20, 20, 50
    months = series["months"]
    names = [k for k in _COLORS if k in series]
    logs = {k: np.log10(series[k]) for k in names}
    lo = np.floor(min(v.min() for v in logs.values()))
    hi = np.ceil(max(v.max() for v in logs.values()))
    x0, x1 = float(months[0]), float(months[-1])

    def px(m: float) -> float:
        return left + (m - x0) / (x1 - x0) * (w - left - right)

    def py(v: float) -> float:
        return top + (hi - v) / (hi - lo) * (h - top - bottom)

    out = [
        (
            f'<svg viewBox="0 0 {w} {h}" role="img" '
            'aria-labelledby="chart-title" font-family="system-ui, sans-serif" font-size="12">'
        ),
        (
            '<title id="chart-title">Growth of 1 in the original and the volatility-managed market '
            "factor, log scale, with the end of the paper's sample marked</title>"
        ),
    ]
    for p in range(int(lo), int(hi) + 1):
        y = py(p)
        label = f"{10**p:,.0f}" if p >= 0 else f"{10.0**p:g}"
        out += [
            f'<line x1="{left}" x2="{w - right}" y1="{y:.1f}" y2="{y:.1f}" stroke="#ddd"/>',
            f'<text x="{left - 8}" y="{y + 4:.1f}" text-anchor="end">{label}</text>',
        ]
    first_year = int(months[0]) // 12 + 1
    for year in range(first_year - first_year % 10 + 10, int(months[-1]) // 12 + 1, 10):
        x = px(year * 12)
        out += [
            f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{h - bottom}" stroke="#eee"/>',
            f'<text x="{x:.1f}" y="{h - bottom + 18}" text-anchor="middle">{year}</text>',
        ]
    for k in names:
        pts = " ".join(f"{px(m):.1f},{py(v):.1f}" for m, v in zip(months, logs[k], strict=True))
        out.append(
            f'<polyline points="{pts}" fill="none" stroke="{_COLORS[k]}" stroke-width="1.6"/>'
        )
    xe = px(PAPER_END)
    out += [
        (
            f'<line x1="{xe:.1f}" x2="{xe:.1f}" y1="{top}" y2="{h - bottom}" stroke="#b00020" '
            'stroke-width="1.5" stroke-dasharray="5 4"/>'
        ),
        (
            f'<text x="{xe - 6:.1f}" y="{top + 14}" text-anchor="end" fill="#b00020">'
            "end of the paper's sample, 2015-04</text>"
        ),
        (
            f'<text x="{(left + w - right) / 2:.0f}" y="{h - 6}" text-anchor="middle" fill="#555">'
            "growth of 1 invested at the start, log scale, months "
            f"{month_label(int(months[0]))} to {month_label(int(months[-1]))}</text>"
        ),
    ]
    for i, k in enumerate(names):
        y = top + 14 + 18 * i
        out += [
            (
                f'<line x1="{left + 12}" x2="{left + 38}" y1="{y - 4}" y2="{y - 4}" '
                f'stroke="{_COLORS[k]}" stroke-width="2.5"/>'
            ),
            f'<text x="{left + 46}" y="{y}">{_NAMES[k]}</text>',
        ]
    out.append("</svg>")
    return "\n".join(out)


def chart_table(series: dict[str, Any]) -> ToonTable:
    """The chart's numbers at the start of each decade, the paper's end and the last month."""
    months = series["months"]
    marks = [int(months[0])]
    marks += [
        y * 12 for y in range(int(months[0]) // 12 + 1, int(months[-1]) // 12 + 1) if y % 10 == 0
    ]
    marks += [PAPER_END, int(months[-1])]
    rows = []
    for m in sorted(set(marks)):
        i = int(np.searchsorted(months, m))
        rows.append(
            [month_label(int(months[i]))] + [round(float(series[k][i]), 2) for k in _COLORS]
        )
    return ToonTable(["month", *_COLORS], rows)


# ------------------------------------------------------------------------------- output

RESULT_COLUMNS = [
    *("factor", "period", "scaling", "look_ahead", "first", "last", "N", "short_sample", "c"),
    *("alpha", "alpha_se", "alpha_t", "alpha_reading", "alpha_vs_paper_t", "beta", "beta_se", "R2"),
    *("sharpe_original", "sharpe_managed"),
]


def result_columns(ext: Extension) -> list[str]:
    """The columns of the results; alpha_vs_paper_t exists only for the after-paper months."""
    return [c for c in RESULT_COLUMNS if ext.after_paper or c != "alpha_vs_paper_t"]


def result_row(ext: Extension, res: Result) -> dict[str, Any]:
    """One result as column -> value, for the columns of result_columns."""
    row = {
        "factor": res.factor,
        "period": res.period,
        "scaling": res.scaling,
        "look_ahead": res.look_ahead,
        "first": month_label(res.first),
        "last": month_label(res.last),
        "N": res.n,
        "short_sample": res.short,
        "c": round(res.c, 4),
        "alpha": round(res.alpha, 2),
        "alpha_se": round(res.alpha_se, 2),
        "alpha_t": round(res.alpha_t, 2),
        "alpha_reading": reading(res.alpha, res.alpha_se),
        "beta": round(res.beta, 3),
        "beta_se": round(res.beta_se, 3),
        "R2": round(res.fit.r2, 3),
        "sharpe_original": round(res.sharpe_raw, 3),
        "sharpe_managed": round(res.sharpe_managed, 3),
    }
    if ext.after_paper:
        both = (res.period, res.scaling) == ("after_paper", "full_sample_c")
        row["alpha_vs_paper_t"] = (
            round(difference_t(res, ext.get(res.factor, "paper", "full_sample_c")), 2)
            if both
            else None
        )
    return row


def result_table(ext: Extension) -> ToonTable:
    cols = result_columns(ext)
    return ToonTable(cols, [[result_row(ext, r)[c] for c in cols] for r in ext.results])


def with_pinned(ext: Extension) -> list[list[Any]]:
    """Every input file: the current ones that carry the numbers, the pinned ones that decide the
    replication counts and the paper's first months."""
    rows = [[f.id, "current", int(f.vintage), f.url, f.sha256] for f in ext.files]
    rows += [[p.id, "pinned", int(p.vintage), p.url, p.sha256] for p in ext.pinned_files]
    return rows


def build(r: Replication, refresh: bool = False, after_paper: bool = False) -> Extension:
    """compute_extension with the errors of the current files named as such, never a fallback."""
    try:
        return compute_extension(r, refresh, after_paper)
    except AxiError as err:
        raise AxiError(
            err.code, f"extension: {err.message}", err.exit_code, err.help, err.valid
        ) from err
    except (ValueError, np.linalg.LinAlgError) as err:
        raise AxiError(
            "not_computable",
            f"extension: cannot be computed on these files: {err}",
            EXIT_DATA,
            help=["run again with --refresh to download the current files"],
        ) from err


def findings(ext: Extension) -> list[str]:
    out = [overall_finding(ext), *(factor_finding(ext, f) for f in ext.factors)]
    if ext.after_paper:
        out += [after_paper_overall_finding(ext)]
        out += [after_paper_factor_finding(ext, f) for f in ext.factors]
    return out


def periods(ext: Extension) -> dict[str, str]:
    return PERIODS | (AFTER_PERIODS if ext.after_paper else {})


def scalings(ext: Extension) -> dict[str, str]:
    return SCALINGS | (AFTER_SCALINGS if ext.after_paper else {})


def investable(ext: Extension) -> str:
    return " ".join([INVESTABLE, *([AFTER_INVESTABLE] if ext.after_paper else [])])


def reading_rule(ext: Extension) -> str:
    return " ".join([READING_RULE, *([AFTER_READING_RULE] if ext.after_paper else [])])


def extend(refresh: bool = False, after_paper: bool = False) -> tuple[str, int]:
    """Render the extension in TOON. It has no pass or fail: exit 0 unless the data fail."""
    r = compute(None, refresh)
    ext = build(r, refresh, after_paper)
    items: list[tuple[str, Any]] = [
        ("extension", LABEL),
        ("replication", ext.replication),
        ("vintage", int(ext.release) if len(ext.releases) == 1 else ext.release),
        ("source", SOURCE),
        ("paper", PAPER),
        ("paper_sample_end", month_label(PAPER_END)),
        ("latest_month", month_label(ext.latest)),
        ("caveat", CAVEAT),
        ("periods", periods(ext)),
        ("scalings", scalings(ext)),
        ("results", result_table(ext)),
        ("paper_period_vs_published", ext.published),
        ("not_extended", ToonTable(["factor", "reason"], ext.not_extended)),
        ("look_ahead", investable(ext)),
        ("reading_rule", reading_rule(ext)),
        ("findings", findings(ext)),
        ("table_IV_extended", costs_table(ext.timing)),
        ("table_V_panel_A_extended", performance_table(ext.timing)),
        ("figure_4_extended", utility_table(ext.timing)),
        ("figure_4_gain_pct", utility_curves(ext.timing)),
        ("timing_look_ahead", TIMING_LOOK_AHEAD),
        ("timing_findings", timing_findings(ext.timing)),
        ("inputs", ToonTable(["id", "role", "vintage", "url", "sha256"], with_pinned(ext))),
        (
            "help",
            [
                "run `ff-axi replicate moreira-muir --report` to write the findings and the chart",
                (
                    "run `ff-axi volmanage ff3 --factor Mkt-RF --method moreira-muir --c expanding` "
                    "for one factor, month by month"
                ),
                "run `ff-axi replicate moreira-muir` for the replication cells this builds on",
                *([] if ext.after_paper else [AFTER_HELP]),
            ],
        ),
    ]
    if len(ext.releases) > 1:
        items.insert(3, ("vintage_note", MIXED))
    return encode(items), 0
