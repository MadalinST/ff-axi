"""`ff-axi replicate moreira-muir --vintage current`: two data vintages side by side.

The same tables, convention and sample months are computed twice, from the pinned
archive files and from today's French files. Only the pinned values decide PASS, FAIL
and the exit code; the current ones show what later revisions do to each cell.
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal
from typing import Any

import numpy as np

from .data import DATASETS, CurrentFile, load_identified, month_label
from .errors import EXIT_DATA, AxiError
from .moreira_muir import CHOSEN, FamilyData
from .replicate import (
    LOOK_AHEAD,
    PAPER,
    PASS,
    SOURCE,
    VINTAGE,
    Cell,
    Replication,
    Run,
    compare,
    compute,
    method_items,
    number,
    preview,
    reason_table,
    run_tables,
    short_table,
    summarize,
)
from .toon import Table as ToonTable
from .toon import encode
from .views import SHORT, View

CURRENT_SOURCE = "CRSP via Kenneth R. French data library, current files in the user cache"
MIXED = (
    "the cached current files come from different CRSP releases, see inputs; --refresh downloads "
    "all of them again"
)
COMPARISON = (
    "comparison only, not the acceptance gate: pinned_status alone decides PASS, FAIL and the "
    "exit code"
)
DIFFERENCES = (
    "pinned_diff and current_diff are against the published value; change is current less pinned. "
    "All values are rounded to the printed decimals first, so a smaller revision shows as 0. "
    "reason explains pinned_status"
)
ROW_COLUMNS = [
    *("table", "panel", "page", "column", "statistic", "published"),
    *("pinned", "pinned_diff", "pinned_status", "current", "current_diff", "change", "reason"),
]


def load_current(
    families: list[str], refresh: bool = False
) -> tuple[dict[str, FamilyData], list[CurrentFile]]:
    """Today's daily and monthly French files of each family, in that order."""
    data, files = {}, []
    for family in families:
        daily, daily_file = load_identified(DATASETS[f"{family}-daily"], refresh)
        monthly, monthly_file = load_identified(DATASETS[family], refresh)
        data[family] = FamilyData(daily, monthly)
        files += [daily_file, monthly_file]
    return data, files


def clip_to(current: FamilyData, pinned: FamilyData, name: str, end: int) -> FamilyData:
    """The current series on the months of the paper: the pinned first month to `end`."""
    daily, monthly = current.daily, current.monthly
    starts = (
        ("daily", int(daily.months[0]), int(pinned.daily.months[0])),
        ("monthly", monthly.first_month, pinned.monthly.first_month),
    )
    for kind, have, need in starts:
        if have > need:
            raise AxiError(
                "insufficient_data",
                f"{name} {kind} file starts in {month_label(have)}, the paper's sample needs "
                f"{month_label(need)}",
                EXIT_DATA,
            )
    first = pinned.monthly.first_month
    days = (daily.months >= pinned.daily.months[0]) & (daily.months <= end)
    skip = first - monthly.first_month
    return FamilyData(
        replace(daily, dates=daily.dates[days], values=daily.values[days]),
        replace(
            monthly, first_month=first, values=monthly.values[skip : end + 1 - monthly.first_month]
        ),
    )


def current_run(r: Replication, refresh: bool = False) -> tuple[Run, list[CurrentFile]]:
    """The tables of r again on today's French files. Never falls back to pinned values."""
    try:
        data, files = load_current(list(r.data), refresh)
        clipped = {f: clip_to(data[f], r.data[f], f, CHOSEN.end_month) for f in r.data}
        return run_tables(r.tables, clipped, r.targets), files
    except AxiError as err:
        raise AxiError(
            err.code, f"current vintage: {err.message}", err.exit_code, err.help, err.valid
        ) from err
    except (ValueError, np.linalg.LinAlgError) as err:
        raise AxiError(
            "not_computable",
            f"current vintage: the tables cannot be computed on these files: {err}",
            EXIT_DATA,
            help=["run again with --refresh to download the current files"],
        ) from err


def _change(pinned: Cell, current: Cell) -> Decimal | None:
    if pinned.reproduced is None or current.reproduced is None:
        return None
    return current.reproduced - pinned.reproduced


def _row(p: Cell, c: Cell) -> list[Any]:
    t = p.target
    return [
        *(t.table, t.panel, t.page, t.column, t.statistic, number(t.published)),
        *(number(p.reproduced), number(p.diff), p.status),
        *(number(c.reproduced), number(c.diff), number(_change(p, c)), p.reason),
    ]


def _counts(pairs: list[tuple[Cell, Cell]]) -> list[int]:
    """Computed cells, pinned and current values equal to print, and cells that changed."""
    done = [(p, c) for p, c in pairs if p.reproduced is not None]
    return [
        len(done),
        sum(p.status == PASS for p, _ in done),
        sum(c.status == PASS for _, c in done),
        sum(bool(_change(p, c)) for p, c in done),
    ]


def _comparison(tables: tuple[str, ...], pairs: list[tuple[Cell, Cell]]) -> list[tuple[str, Any]]:
    names = ("computed", "pinned_equal_published", "current_equal_published", "changed")
    groups = [(t, [x for x in pairs if x[0].target.table == t]) for t in tables]
    groups += [("all", pairs)]
    return [
        ("current_comparison_note", COMPARISON),
        (
            "current_comparison",
            ToonTable(["cells_of", *names], [[name, *_counts(own)] for name, own in groups]),
        ),
    ]


def _sections(pinned: Run, current: Run) -> list[tuple[str, Any]]:
    """Samples and constants of both vintages; the notes, which are the same, only once."""
    out = []
    for (key, a), (_, b) in zip(pinned.sections, current.sections, strict=True):
        out += [(key, a)] if isinstance(a, str) else [(f"pinned_{key}", a), (f"current_{key}", b)]
    return out


def _release(vintage: str) -> int | str:
    return int(vintage) if vintage.isdigit() else vintage


SHORT_ROWS = ["id", "published", "pinned", "current", "pinned_status"]
ROW_FIELDS = ["id", *ROW_COLUMNS]


def compare_vintages(
    table: str | None, refresh: bool = False, view: View = SHORT
) -> tuple[str, int]:
    """Render both vintages. The exit code is the one of the pinned run alone."""
    r = compute(table, refresh)
    run, files = current_run(r, refresh)
    current = compare(r.targets, run.values)
    pairs = list(zip(r.cells, current, strict=True))
    summary = summarize(r.cells)
    releases = list(dict.fromkeys(f.vintage for f in files))
    head: list[tuple[str, Any]] = [
        ("vintage", int(VINTAGE)),
        ("source", SOURCE),
        ("current_vintage", _release(releases[0]) if len(releases) == 1 else ",".join(releases)),
        *([("current_vintage_note", MIXED)] if len(releases) > 1 else []),
        ("current_source", CURRENT_SOURCE),
        ("paper", PAPER),
        ("tables", ",".join(r.tables)),
    ]
    if not view.full:
        shown, note = preview(r.cells)
        by_cell = dict(zip((c.target for c in r.cells), pairs, strict=True))
        rows = [_row(*by_cell[c.target]) for c in shown]
        again = "ff-axi replicate moreira-muir --vintage current"
        again += f" --table {table}" if table else ""
        items = [
            *head,
            ("summary", {"decided_by": "pinned", **summary}),
            *_comparison(r.tables, pairs),
            *note,
            ("cells", short_table(shown, ROW_COLUMNS, rows, SHORT_ROWS, view)),
            ("look_ahead", LOOK_AHEAD),
            (
                "help",
                [
                    f"run `{again} --full` for every cell and field, with the input checksums",
                    f"run `{again} --fields current_diff,change` to add fields",
                    "run `ff-axi verify <id> --vintage current` for one cell",
                ],
            ),
        ]
        return encode(items), summary["exit"]
    inputs = [
        [p.id, "pinned", int(p.vintage), p.url, p.sha256] for pair in r.pins.values() for p in pair
    ] + [[f.id, "current", _release(f.vintage), f.url, f.sha256] for f in files]
    items: list[tuple[str, Any]] = [
        *head,
        ("cells", ToonTable(ROW_COLUMNS, [_row(p, c) for p, c in pairs])),
        ("differences", DIFFERENCES),
        *_sections(r.run, run),
        ("summary", {"decided_by": "pinned", **summary}),
        *_comparison(r.tables, pairs),
        ("reasons", reason_table(r.cells)),
        *method_items(r.tables, r.run.convention),
        ("inputs", ToonTable(["id", "used_by", "vintage", "url", "sha256"], inputs)),
        (
            "help",
            [
                "run the same command with --refresh to download the current files again",
                "run `ff-axi replicate moreira-muir` for the pinned vintage alone",
            ],
        ),
    ]
    return encode(items), summary["exit"]
