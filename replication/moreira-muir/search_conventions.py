"""Rank the conventions the paper leaves open against its printed cells.

    uv run python replication/moreira-muir/search_conventions.py           # print
    uv run python replication/moreira-muir/search_conventions.py --write   # update METHOD.md
    uv run python replication/moreira-muir/search_conventions.py --check   # exit 1 if it differs

Table I: one convention is scored for all six factors together on 54 cells.
With that convention held fixed, the further choices of Table II are scored on its
66 cells, the recession dating of Table III on 30, those of Tables IV and V Panel A
on 75 together, the c of Table V Panel B on 6, the risk parity factor of Table VI on
25 and the common volatility of Table VII on 30. Nothing is chosen per cell, per
factor, per portfolio or per strategy. The output is deterministic and uses pinned
files only.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from itertools import product
from pathlib import Path

from ff_axi.common_volatility import (
    COMMON,
    CommonConvention,
    NonPositiveScore,
    average_variance,
    common_series,
    table_seven,
)
from ff_axi.data import month_index, month_label
from ff_axi.errors import AxiError
from ff_axi.moreira_muir import (
    CHOSEN,
    FACTORS,
    RV_KINDS,
    TRAILING_KINDS,
    Convention,
    table_one,
)
from ff_axi.mve import EDGE_SHIFT, MVE, PORTFOLIOS, MveConvention, table_two
from ff_axi.pinned import PINNED
from ff_axi.recession import COLUMNS, RECESSION_START, START_LAG, table_three
from ff_axi.replicate import (
    REVISION_OPPOSITE,
    REVISION_SIZED,
    TABLE_ONE_REVISIONS,
    common_values,
    load_families,
    mve_panels,
    mve_values,
    parity_values,
    read_targets,
    recession_values,
    round_to,
    table_one_pins,
    table_one_values,
    timing_values,
)
from ff_axi.risk_parity import RISK_PARITY, RiskParityConvention, table_six
from ff_axi.timing import (
    FORECAST_MODELS,
    TIMING,
    NonPositiveForecast,
    TimingConvention,
    market_timing,
)

METHOD = Path(__file__).with_name("METHOD.md")
DIMENSIONS = ("vintage", "end_month", "monthly_return", "rv", "c_sample", "se", "rmse_dof")
END_MONTHS = [month_index(2014, 12), *(month_index(2015, m) for m in (3, 4, 5, 6, 9))]


MVE_OPTIONS = {
    "weight_months": ("all_months", "regression"),
    "covariance": ("n-1", "n"),
    "normalization": ("sum_to_one", "market_vol"),
    "subsample_weights": ("full_sample", "subsample"),
    "subsample_c": ("full_sample", "subsample"),
    "subsample_edges": tuple(EDGE_SHIFT),
}
PARITY_OPTIONS = {
    "parity_volatility": ("monthly", "daily"),
    "parity_start": ("expanding", "equal", "drop"),
}
COMMON_OPTIONS = {
    "loadings": ("covariance", "correlation"),
    "score": ("raw", "standardized", "centred"),
    "members": ("longest", "renormalized", "spliced"),
}
TIMING_OPTIONS = {
    "forecast_model": tuple(FORECAST_MODELS),
    "ar_fit": ("regression", "through_end", "whole_file"),
    "forecast": ("exp", "lognormal"),
    "forecast_c": ("own", "baseline"),
    "turnover": ("changes", "from_zero"),
    "percentile": ("linear", "hazen", "weibull", "inverted_cdf", "nearest"),
    "costs": ("unrounded", "printed"),
}


def pins_for(vintage: str):
    if vintage == "201509":
        return table_one_pins()
    return {
        "ff3": (PINNED["ff3_daily_201601"], PINNED["ff3_monthly_201601"]),
        "mom": (PINNED["mom_daily_201601"], PINNED["mom_monthly_201601"]),
        "ff5": (PINNED["ff5_daily_201509"], PINNED["ff5_monthly_201601"]),
    }


def score(results, targets) -> tuple[int, int, dict[str, int]]:
    """(cells matching exactly, total miss in units of the last printed digit, matches by factor)."""
    hits = dict.fromkeys(FACTORS, 0)
    miss = 0
    for t in targets:
        diff = round_to(results[t.column].cells[(t.panel, t.statistic)], t.decimals) - t.published
        hits[t.column] += diff == 0
        miss += int(abs(diff).scaleb(t.decimals))
    return sum(hits.values()), miss, hits


def search(targets):
    rows = []
    for vintage in ("201509", "201601"):
        data = load_families(pins_for(vintage))
        for end, ret, rv, cs, se, dof in product(
            END_MONTHS,
            ("monthly_file", "daily_sum", "daily_compound"),
            (*RV_KINDS, *TRAILING_KINDS),
            ("regression", "all_months"),
            ("HC0", "HC1"),
            (False, True),
        ):
            conv = Convention(rv, ret, cs, se, dof, end)
            rows.append((*score(table_one(data, conv), targets), vintage, conv))
    # Stable sort: ties keep the grid order, so the ranking is reproducible.
    rows.sort(key=lambda r: (-r[0], r[1]))
    return rows


def values(row) -> dict[str, str]:
    return {"vintage": row[3], **row[4].describe()}


def md_table(header: list[str], rows: list[list[object]]) -> list[str]:
    return [
        "| " + " | ".join(header) + " |",
        "|" + "---|" * len(header),
        *("| " + " | ".join(str(c) for c in r) + " |" for r in rows),
    ]


def drift() -> list[list[object]]:
    """Same method and sample, two French vintages: the effect of revisions alone."""
    conv = replace(CHOSEN, end_month=month_index(2014, 6))
    names = ("Mkt", "SMB", "HML", "Mom")
    out = {}
    for vintage in ("201406", "201509"):
        pins = {
            fam: (PINNED[f"{fam}_daily_{vintage}"], PINNED[f"{fam}_monthly_{vintage}"])
            for fam in ("ff3", "mom")
        }
        out[vintage] = table_one(load_families(pins), conv, names)
    rows = []
    for name in names:
        for key in (("A", "alpha"), ("A", "RMSE"), ("B", "alpha")):
            old, new = (out[v][name].cells[key] for v in ("201406", "201509"))
            rows.append([name, *key, f"{old:.2f}", f"{new:.2f}", f"{new - old:+.2f}"])
    return rows


def score_cells(values, targets, by) -> tuple[int, int, dict[str, int]]:
    """Like score(), for values keyed as in ff_axi.replicate; `by` names the groups."""
    hits = dict.fromkeys(dict.fromkeys(by(t) for t in targets), 0)
    miss = 0
    for t in targets:
        got = round_to(values[t.table, t.panel, t.column, t.statistic], t.decimals)
        hits[by(t)] += got == t.published
        miss += int(abs(got - t.published).scaleb(t.decimals))
    return sum(hits.values()), miss, hits


def grid(options, convention):
    for combo in product(*options.values()):
        yield convention(**dict(zip(options, combo, strict=True)))


def option_rows(options, rows, chosen):
    """Best score with each option fixed, and the score when only it is changed."""
    out = []
    for d, values_ in options.items():
        for v in values_:
            top = next(r for r in rows if r[3].describe()[d] == v)
            one = next(r for r in rows if r[3] == replace(chosen, **{d: v}))
            mark = "yes" if chosen.describe()[d] == v else ""
            out.append([d, v, top[0], top[1], one[0], one[1], mark])
    return md_table(
        ["dimension", "option", "match", "miss", "match alone", "miss alone", "chosen"], out
    )


def misses(value: float, t) -> float:
    """Smallest change of the unrounded value that would print as published, with its sign."""
    gap = float(t.published) - value
    return (1 if gap > 0 else -1) * (abs(gap) - 0.5 * 10.0**-t.decimals)


def revision_kind(needed: float, back: float) -> str:
    """Compare the needed change with the one that going back to CRSP 201406 makes."""
    if abs(back) < abs(needed):
        return "smaller"
    return "toward" if back * needed > 0 else "away"


def list_check(kinds: dict, tables: tuple[str, ...]) -> list[str]:
    """Do the CLI's two lists hold the same cells as the measured changes give?"""
    out = []
    for kind, code, listed in (
        ("toward", "revision_sized", REVISION_SIZED),
        ("away", "revision_opposite", REVISION_OPPOSITE),
    ):
        found = {k for k, v in kinds.items() if v == kind}
        same = found == {k for k in listed if k[0] in tables}
        out.append(
            f"The cells marked {kind} are the ones the CLI calls `{code}`: "
            + ("yes." if same else f"NO - CLI DISAGREES: {sorted(found)}")
        )
    return out


def failing_rows(targets, values, revision) -> list[str]:
    """Every failing cell; `revision` maps a cell to its CRSP 201509 to 201406 change, if known."""
    rows = []
    for t in targets:
        key = (t.table, t.panel, t.column, t.statistic)
        got = round_to(values[key], t.decimals)
        if got == t.published:
            continue
        needed = misses(values[key], t)
        moved = revision.get(key)
        rows.append(
            [
                t.panel or "-",
                t.column,
                t.statistic,
                t.published,
                f"{values[key]:.4f}",
                f"{got - t.published:+}",
                f"{needed:+.4f}",
                "no file" if moved is None else f"{moved:+.4f}",
                "-" if moved is None else revision_kind(needed, moved),
            ]
        )
    return md_table(
        [
            "panel",
            "column",
            "statistic",
            "published",
            "unrounded",
            "diff",
            "needed",
            "201509 to 201406",
            "revision",
        ],
        rows,
    )


def revision_changes(compute) -> dict:
    """Change of each value from CRSP 201509 back to 201406 on the sample to 2014-06."""
    conv = replace(CHOSEN, end_month=month_index(2014, 6))
    old_pins = {
        fam: (PINNED[f"{fam}_daily_201406"], PINNED[f"{fam}_monthly_201406"])
        for fam in ("ff3", "mom")
    }
    old = compute(load_families(old_pins), conv)
    new = compute(load_families({f: table_one_pins()[f] for f in old_pins}), conv)
    return {k: v - new[k] for k, v in old.items()}


def table_one_revisions(targets) -> list[str]:
    """Signed needed and measured changes of every failing Table I cell, and the CLI's causes."""
    full = table_one_values(table_one(load_families(table_one_pins())))
    old_columns = ("Mkt", "SMB", "HML", "Mom")
    moved = revision_changes(lambda d, conv: table_one_values(table_one(d, conv, old_columns)))
    found, reversed_small = {}, []
    for t in targets:
        key = (t.table, t.panel, t.column, t.statistic)
        if key not in moved or round_to(full[key], t.decimals) == t.published:
            continue
        needed, back = misses(full[key], t), moved[key]
        kind = revision_kind(needed, back)
        if kind == "smaller" and back * needed <= 0:
            reversed_small.append(key[1:])
        found[key[1:]] = {
            "toward": "revision_sized",
            "away": "revision_opposite",
            "smaller": "vintage_drift",
        }[kind]
    same = found == TABLE_ONE_REVISIONS and not reversed_small
    return [
        "Every failing French-factor cell. `needed` is the smallest change in the unrounded value that",
        "would give the printed one, with its sign. `201509 to 201406` is the change that going back to the",
        "older French files makes on the sample to 2014-06. `revision` compares the two: at least as large as",
        "needed and toward the printed value, at least as large and away from it, or smaller than needed.",
        "",
        *failing_rows(targets, full, moved),
        "",
        "The CLI calls the cells marked toward `revision_sized`, away `revision_opposite`, and smaller",
        "`vintage_drift`; the smaller ones all have the needed sign: "
        + ("yes." if same else f"NO - CLI DISAGREES: {sorted(found.items())}"),
    ]


def render_mve() -> str:
    targets = [t for t in read_targets() if t.table == "II" and t.column in PORTFOLIOS]
    panels = mve_panels(targets)
    data = load_families(table_one_pins())

    def run(mve):
        values_ = mve_values(table_two(data, panels, CHOSEN, mve))
        return (*score_cells(values_, targets, lambda t: t.column), mve)

    rows = [run(mve) for mve in grid(MVE_OPTIONS, MveConvention)]
    rows.sort(key=lambda r: (-r[0], r[1]))
    best = table_two(data, panels)
    diagnostic = run(replace(MVE, weight_months="from_1986"))
    chosen = next(r for r in rows if r[3] == MVE)
    old_columns = ("Mkt", "FF3", "FF3 Mom")
    moved = revision_changes(
        lambda d, conv: mve_values(table_two(d, panels, conv, columns=old_columns))
    )
    return "\n".join(
        [
            f"{len(rows)} sets of choices scored on {len(targets)} cells, with the Table I convention fixed.",
            "Same ranking rule; ties share their score and keep the grid order.",
            "",
            "Top 8:",
            "",
            *md_table(
                ["rank", "match", "miss", *MVE_OPTIONS, *PORTFOLIOS],
                [
                    [i + 1, r[0], r[1], *r[3].describe().values(), *r[2].values()]
                    for i, r in enumerate(rows[:8])
                ],
            ),
            "",
            "Best score reachable with each option held fixed, and the score when only that option",
            "is changed from the set the CLI uses:",
            "",
            *option_rows(MVE_OPTIONS, rows, MVE),
            "",
            "Rank 1 is the set the CLI uses: "
            + ("yes." if rows[0][3] == MVE else "NO - CLI AND SEARCH DISAGREE."),
            "",
            "Diagnostic, not a candidate: weights estimated on 1986-01 to 2015-04 only.",
            "",
            *md_table(
                ["weights from", "match", "miss", *PORTFOLIOS],
                [
                    ["whole sample (CLI)", *chosen[:2], *chosen[2].values()],
                    ["1986-01 to 2015-04", *diagnostic[:2], *diagnostic[2].values()],
                ],
            ),
            "",
            "Highest Sharpe ratio that any static weights reach on the pinned files, over the regression",
            "months behind the published ratio, next to the ratio of the weights the CLI uses:",
            "",
            *md_table(
                ["portfolio", "maximum", "reproduced original Sharpe", "published original Sharpe"],
                [
                    [
                        n,
                        f"{r.max_sharpe:.4f}",
                        f"{r.cells['A', 'original_sharpe']:.4f}",
                        next(
                            t.published
                            for t in targets
                            if (t.column, t.statistic) == (n, "original_sharpe")
                        ),
                    ]
                    for n, r in best.items()
                ],
            ),
            "",
            "Every failing cell. `needed` is the smallest change in the unrounded value that would",
            "give the printed one, with its sign. `201509 to 201406` is the change that going back to the older",
            "French files makes. `revision` compares the two: smaller than needed, or at least as large and",
            "toward the printed value, or at least as large and away from it.",
            "",
            *failing_rows(targets, mve_values(best), moved),
        ]
    )


def render_recession() -> str:
    targets = [t for t in read_targets() if t.table == "III" and t.column in COLUMNS]
    data = load_families(table_one_pins())
    scores = []
    for start in START_LAG:
        values_ = recession_values(table_three(data, CHOSEN, start))
        scores.append((*score_cells(values_, targets, lambda t: t.column), start))
    best = min(scores, key=lambda r: (-r[0], r[1]))
    moved = revision_changes(
        lambda d, conv: recession_values(table_three(d, conv, columns=("Mkt", "HML", "Mom")))
    )
    return "\n".join(
        [
            f"2 datings scored on {len(targets)} cells, with the Table I convention fixed.",
            "",
            *md_table(
                ["recession starts in", "match", "miss", *COLUMNS, "chosen"],
                [
                    [r[3], r[0], r[1], *r[2].values(), "yes" if r[3] == RECESSION_START else ""]
                    for r in scores
                ],
            ),
            "",
            "The better dating is the one the CLI uses: "
            + ("yes." if best[3] == RECESSION_START else "NO - CLI AND SEARCH DISAGREE."),
            "",
            "Every failing cell:",
            "",
            *failing_rows(targets, recession_values(table_three(data)), moved),
        ]
    )


def render_parity() -> str:
    targets = [t for t in read_targets() if t.table == "VI" and t.column in PORTFOLIOS]
    data = load_families(table_one_pins())
    two = table_two(data, {})
    rows = []
    for parity in grid(PARITY_OPTIONS, RiskParityConvention):
        values_ = parity_values(table_six(data, two, CHOSEN, parity))
        rows.append((*score_cells(values_, targets, lambda t: t.column), parity))
    rows.sort(key=lambda r: (-r[0], r[1]))
    source = next(r for r in rows if r[3].parity_volatility == "monthly")
    values_ = parity_values(table_six(data, two))
    other = table_two(data, {}, mve=replace(MVE, weight_months="from_1986"), columns=("FF3",))
    alternative = parity_values(table_six(data, other))
    second = mve_values(two)
    published = {(t.table, t.panel, t.column, t.statistic): t.published for t in read_targets()}
    old_columns = ("Mkt", "FF3", "FF3 Mom")

    def old(d, conv):
        return parity_values(table_six(d, table_two(d, {}, conv, columns=old_columns), conv))

    carried = []
    for t in targets:
        if t.column == "Mkt" or t.statistic == "N":
            continue
        six, key = ("VI", "", t.column, t.statistic), ("II", "A", t.column, t.statistic)
        carried.append(
            [
                t.column,
                t.statistic,
                f"{values_[six] - float(published[six]):+.4f}",
                f"{second[key] - float(published[key]):+.4f}",
                f"{alternative[six]:.4f}" if six in alternative else "",
                t.published,
            ]
        )
    return "\n".join(
        [
            f"{len(rows)} sets of choices scored on {len(targets)} cells, Tables I and II conventions fixed.",
            "Same ranking rule. The portfolio columns count matching cells, out of five.",
            "",
            *md_table(
                ["rank", "match", "miss", *PARITY_OPTIONS, *PORTFOLIOS, "chosen"],
                [
                    [
                        *(i + 1, r[0], r[1], *r[3].describe().values(), *r[2].values()),
                        "yes" if r[3] == RISK_PARITY else "",
                    ]
                    for i, r in enumerate(rows)
                ],
            ),
            "",
            "The CLI uses the first-ranked set with monthly returns, and no set matches more cells: "
            + (
                "yes."
                if source[3] == RISK_PARITY and source[0] == rows[0][0]
                else "NO - CLI AND SEARCH DISAGREE."
            ),
            "",
            "Reproduced minus published in Table VI, next to the same statistic of the same portfolio",
            "in Table II Panel A. The last columns are Table VI with FF3 weights from 1986-01 to 2015-04",
            "(not used) and the printed value.",
            "",
            *md_table(
                [
                    "portfolio",
                    "statistic",
                    "VI miss",
                    "II miss",
                    "VI, 1986 weights",
                    "VI published",
                ],
                carried,
            ),
            "",
            "Every failing cell:",
            "",
            *failing_rows(targets, values_, revision_changes(old)),
        ]
    )


def render_common() -> str:
    targets = [t for t in read_targets() if t.table == "VII" and t.column in FACTORS]
    data = load_families(table_one_pins())
    rows, rejected = [], []
    for common in grid(COMMON_OPTIONS, CommonConvention):
        try:
            values_ = common_values(table_seven(data, CHOSEN, common))
        except NonPositiveScore as err:
            rejected.append([*vars(common).values(), err.args[0]])
            continue
        rows.append((*score_cells(values_, targets, lambda t: t.column), common))
    rows.sort(key=lambda r: (-r[0], r[1]))
    values_ = common_values(table_seven(data))

    def market(d, conv):
        return average_variance(d, conv, ("Mkt",))

    averages = {
        "average of the four variances": average_variance,
        "market variance": market,
    }
    other = {n: common_values(table_seven(data, series=f)) for n, f in averages.items()}
    old_columns = ("Mkt", "SMB", "HML", "Mom")
    moved = revision_changes(
        lambda d, conv: common_values(table_seven(d, conv, columns=old_columns))
    )
    kinds = {
        ("VII", t.column, t.statistic): revision_kind(misses(values_[k], t), moved[k])
        for t in targets
        if (k := (t.table, t.panel, t.column, t.statistic)) in moved
        and round_to(values_[k], t.decimals) != t.published
    }
    series = common_series(data)
    average = other["average of the four variances"]
    return "\n".join(
        [
            f"{len(rows)} sets of choices scored on {len(targets)} cells, with the Table I convention fixed;",
            f"{len(rejected)} more are rejected because the score is zero or negative in some months.",
            "Same ranking rule. The factor columns count matching cells, out of five.",
            "",
            *md_table(
                ["rank", "match", "miss", *COMMON_OPTIONS, *FACTORS, "chosen"],
                [
                    [
                        *(i + 1, r[0], r[1], *vars(r[3]).values(), *r[2].values()),
                        "yes" if r[3] == COMMON else "",
                    ]
                    for i, r in enumerate(rows)
                ],
            ),
            "",
            "Rejected, with the number of non-positive months:",
            "",
            *md_table([*COMMON_OPTIONS, "months"], rejected),
            "",
            "Rank 1 is the set the CLI uses: "
            + ("yes." if rows[0][3] == COMMON else "NO - CLI AND SEARCH DISAGREE."),
            "",
            f"Loadings used (variance share {series.share:.4f}): "
            + ", ".join(
                f"{n} {v:.4f}" for n, v in zip(series.members, series.loadings, strict=True)
            )
            + ".",
            "",
            "Diagnostic, not candidates: footnote 15 (p. 1630) names two alternatives to the component.",
            "",
            *md_table(
                ["scaled by", "match", "miss", *FACTORS],
                [
                    [label, hits, miss, *by.values()]
                    for label, v in {"first component (CLI)": values_, **other}.items()
                    for hits, miss, by in [score_cells(v, targets, lambda t: t.column)]
                ],
            ),
            "",
            "All cells, the component next to the average of the four variances:",
            "",
            *md_table(
                ["factor", "statistic", "published", "component (CLI)", "average"],
                [
                    [
                        *(t.column, t.statistic, t.published),
                        *(f"{v['VII', '', t.column, t.statistic]:.4f}" for v in (values_, average)),
                    ]
                    for t in targets
                    if t.statistic != "N"
                ],
            ),
            "",
            "Every failing cell:",
            "",
            *failing_rows(targets, values_, moved),
            "",
            *list_check(kinds, ("VII",)),
        ]
    )


def render_option_panel() -> str:
    targets = [
        t
        for t in read_targets()
        if t.panel == "B 1986-2012" and t.column in ("buy_and_hold", "vol_timing")
    ]
    data = load_families({"ff3": table_one_pins()["ff3"]})["ff3"]
    rows = []
    for c in ("full_sample", "subsample"):
        values_ = timing_values(market_timing(data, CHOSEN, replace(TIMING, option_panel_c=c)))
        hits, miss, _ = score_cells(values_, targets, lambda t: t.table)
        numbers = [f"{values_[t.table, t.panel, t.column, t.statistic]:.4f}" for t in targets]
        rows.append([c, hits, miss, *numbers, "yes" if c == TIMING.option_panel_c else ""])
    best = min(rows, key=lambda r: (-r[1], r[2]))[0]
    names = [f"{t.column} {t.statistic}" for t in targets]
    return "\n".join(
        [
            f"{len(targets)} cells, sample 1986-04 to 2012-01, Table I convention fixed.",
            "",
            *md_table(
                ["c from", "match", "miss", *names, "chosen"],
                [["published", "", "", *(t.published for t in targets), ""], *rows],
            ),
            "",
            "The better c is the one the CLI uses: "
            + ("yes." if best == TIMING.option_panel_c else "NO - CLI AND SEARCH DISAGREE."),
        ]
    )


def render_forecast() -> str:
    """The five forecast models, every other choice as the CLI has it."""
    targets = timing_targets()
    data = load_families({"ff3": table_one_pins()["ff3"]})["ff3"]
    rows = []
    for model in FORECAST_MODELS:
        mark = "yes" if model == TIMING.forecast_model else ""
        try:
            got = market_timing(data, CHOSEN, replace(TIMING, forecast_model=model))
        except NonPositiveForecast as err:
            rows.append([model, "rejected", "", "", "", "", "", err.count, mark])
            continue
        values_ = timing_values(got)
        hits, miss, by = score_cells(values_, targets, lambda t: (t.table, t.column))
        four, five = (by[t, "expected_variance"] for t in ("IV", "V"))
        alpha = values_["V", "A", "expected_variance", "alpha"]
        se = values_["V", "A", "expected_variance", "alpha_se"]
        rows.append([model, hits, miss, four, five, f"{alpha:.4f}", f"{se:.4f}", 0, mark])
    return "\n".join(
        [
            f"Score on all {len(targets)} cells of Tables IV and V Panel A; `IV` and `V` count the matching",
            "expected-variance cells only, out of 7 and 8.",
            "",
            *md_table(
                [
                    "forecast model",
                    "match",
                    "miss",
                    "IV",
                    "V",
                    "alpha",
                    "alpha s.e.",
                    "non-positive forecasts",
                    "chosen",
                ],
                rows,
            ),
        ]
    )


def timing_targets():
    return [t for t in read_targets() if t.table == "IV" or (t.table, t.panel) == ("V", "A")]


def timing_search(targets, data):
    """Rank the choices specific to Tables IV and V; Table I's convention is fixed."""
    rows, rejected = [], 0
    for tc in grid(TIMING_OPTIONS, TimingConvention):
        try:
            values_ = timing_values(market_timing(data, CHOSEN, tc))
        except NonPositiveForecast:
            rejected += 1
            continue
        rows.append((*score_cells(values_, targets, lambda t: t.table), tc))
    rows.sort(key=lambda r: (-r[0], r[1]))
    return rows, rejected


def render_timing() -> str:
    targets = timing_targets()
    data = {v: load_families({"ff3": pins_for(v)["ff3"]})["ff3"] for v in ("201509", "201601")}
    rows, rejected = timing_search(targets, data["201509"])
    dims = list(TIMING_OPTIONS)
    chosen = next((i, r) for i, r in enumerate(rows) if r[3] == TIMING)
    lines = [
        f"{len(rows)} sets of choices scored on {len(targets)} cells, with the Table I convention fixed.",
        f"{rejected} further sets were rejected for non-positive variance forecasts.",
        "Same ranking rule; ties share their score and keep the grid order.",
        "",
        "Top 10, and the set the CLI uses:",
        "",
        *md_table(
            ["rank", "match", "miss", *dims, "IV", "V"],
            [
                [i + 1, r[0], r[1], *(r[3].describe()[d] for d in dims), *r[2].values()]
                for i, r in [*enumerate(rows[:10]), *([chosen] if chosen[0] >= 10 else [])]
            ],
        ),
        "",
        "Best score reachable with each option held fixed, and the score when only that option",
        "is changed from the set the CLI uses:",
        "",
    ]
    unrounded = next(r for r in rows if r[3].costs == "unrounded")
    lines += option_rows(TIMING_OPTIONS, rows, TIMING)
    lines += [
        "",
        "The CLI uses the first-ranked set that computes costs from unrounded values: "
        + ("yes." if unrounded[3] == TIMING else "NO - CLI AND SEARCH DISAGREE."),
    ]

    conv = replace(CHOSEN, end_month=month_index(2014, 6))
    old = load_families({"ff3": (PINNED["ff3_daily_201406"], PINNED["ff3_monthly_201406"])})["ff3"]
    a, b = market_timing(old, conv).cells, market_timing(data["201509"], conv).cells
    full, later = (market_timing(data[v]).cells for v in ("201509", "201601"))
    lines += [
        "",
        "Every failing cell, and how far French revisions alone move it: CRSP 201509 back to 201406",
        f"on the sample to {month_label(conv.end_month)}, and 201509 to 201601 on the paper's sample. `needed` is the",
        "smallest change in the unrounded value that would give the printed one, with its sign.",
        "`revision` compares it with the change back to 201406: smaller, or at least as large and",
        "toward the printed value, or at least as large and away from it.",
        "",
    ]
    fails, kinds = [], {}
    for t in targets:
        key = (t.table, t.column, t.statistic)
        got = round_to(full[key], t.decimals)
        if got != t.published:
            needed = misses(full[key], t)
            kinds[key] = revision_kind(needed, a[key] - b[key])
            fails.append(
                [
                    *key,
                    t.published,
                    f"{full[key]:.4f}",
                    f"{got - t.published:+}",
                    f"{needed:+.4f}",
                    f"{a[key] - b[key]:+.4f}",
                    f"{later[key] - full[key]:+.4f}",
                    kinds[key],
                ]
            )
    lines += md_table(
        [
            "table",
            "strategy",
            "statistic",
            "published",
            "unrounded",
            "diff",
            "needed",
            "201509 to 201406",
            "201509 to 201601",
            "revision",
        ],
        fails,
    )
    lines += [
        "",
        *list_check(kinds, ("IV", "V")),
    ]
    return "\n".join(lines)


def render() -> str:
    targets = [t for t in read_targets() if t.table == "I" and t.column in FACTORS]
    rows = search(targets)
    best = rows[0]
    lines = [
        f"{len(rows)} conventions scored on {len(targets)} cells. Rank: most cells equal at the printed",
        "decimals, then smallest total miss (in units of the last printed digit).",
        "",
        "Top 15:",
        "",
        *md_table(
            ["rank", "match", "miss", *DIMENSIONS, *FACTORS],
            [
                [i + 1, r[0], r[1], *(values(r)[d] for d in DIMENSIONS), *r[2].values()]
                for i, r in enumerate(rows[:15])
            ],
        ),
        "",
        "Best score reachable with each option held fixed (everything else free):",
        "",
    ]
    options = []
    for d in DIMENSIONS:
        for v in dict.fromkeys(sorted(values(r)[d] for r in rows)):
            top = next(r for r in rows if values(r)[d] == v)
            chosen = "yes" if v == {"vintage": "201509", **CHOSEN.describe()}[d] else ""
            options.append([d, v, top[0], top[1], chosen])
    lines += md_table(["dimension", "option", "match", "miss", "chosen"], options)
    lines += [
        "",
        "Rank 1 is the convention the CLI uses: "
        + (
            "yes." if best[4] == CHOSEN and best[3] == "201509" else "NO - CLI AND SEARCH DISAGREE."
        ),
        "",
        f"Effect of French revisions alone (chosen convention, sample to {month_label(month_index(2014, 6))}):",
        "",
        *md_table(
            ["factor", "panel", "statistic", "CRSP 201406", "CRSP 201509", "change"], drift()
        ),
        "",
        *table_one_revisions(targets),
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="update the block in METHOD.md")
    mode.add_argument("--check", action="store_true", help="exit 1 if METHOD.md differs")
    args = ap.parse_args()
    try:
        blocks = {
            "search": render(),
            "mve": render_mve(),
            "recession": render_recession(),
            "forecast": render_forecast(),
            "timing": render_timing(),
            "option_panel": render_option_panel(),
            "parity": render_parity(),
            "common": render_common(),
        }
    except AxiError as err:
        print(f"error: {err.message} ({err.code})", file=sys.stderr)
        return err.exit_code
    if not (args.write or args.check):
        print("\n\n".join(blocks.values()))
        return 0
    current = updated = METHOD.read_text(encoding="utf-8")
    for name, text in blocks.items():
        begin, end = f"<!-- {name}:begin -->", f"<!-- {name}:end -->"
        before, rest = updated.split(begin)
        updated = f"{before}{begin}\n{text}\n{end}{rest.split(end)[1]}"
    if args.write:
        METHOD.write_text(updated, encoding="utf-8")
        print(f"updated {METHOD}")
        return 0
    same = updated == current
    print("METHOD.md matches the search" if same else "METHOD.md differs from the search")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
