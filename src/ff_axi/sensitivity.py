"""`ff-axi replicate moreira-muir --table I --vintages <list>`: Panel A per French release.

The same estimator, convention and sample months on several releases of the French files.
201509 is the pinned baseline: it is computed by `replicate` itself and alone decides the
status and the exit code. `current` is the run of `--vintage current`. The other releases
are pinned archive files. A release that lacks a file gives nulls with a reason for the
columns that need it; no file is ever borrowed from another release.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from .data import CurrentFile, month_label
from .errors import EXIT_USAGE, AxiError
from .moreira_muir import CHOSEN, FACTORS, FactorResult, FamilyData, table_one
from .pinned import PinnedFile
from .replicate import (
    FAIL,
    PAPER,
    PASS,
    SOURCE,
    VINTAGE,
    Cell,
    Replication,
    Values,
    archived_pins,
    compute,
    load_families,
    method_items,
    number,
    reason_table,
    round_to,
    summarize,
    table_one_values,
)
from .toon import Table as ToonTable
from .toon import encode
from .vintages import CURRENT_SOURCE, MIXED, clip_to, current_run

CURRENT = "current"
VINTAGES = (VINTAGE, "201406", "201601", "202406", CURRENT)
MINIMUM = 3
EQUAL, DIFFERS = "equal", "differs"
MISSING_FILE = {
    "201406": (
        "the Wayback index has no capture of any five-factor file from before November 2015, and the "
        "files of another release are not put in their place"
    ),
    "201601": (
        "no capture of the daily five-factor file of this release exists. The monthly file alone "
        "is not used, and the daily file of another release is not put in its place"
    ),
}
NOTE = (
    "comparison only: the 201509 values alone decide status and exit code. In each *_vs_paper column, "
    "equal means the value rounded to the printed decimals is the published one, differs that it is "
    "not, and any other word is the code of not_computed that says why there is no value. In "
    "vintage_summary, gained and lost count the cells that equal the paper here and not on 201509, "
    "and the other way round"
)
SHORT = (
    "short: the files end before the paper's sample does, so these values mix the effect of other "
    "files with that of missing months and N cannot match; do not read them as a pure revision"
)
READING = (
    "a cell that differs between full-sample vintages shows that French revisions move it; it does "
    "not show that a revision caused the miss, because the authors' mid-2015 files are not archived. "
    "A cell that equals the paper on one later release may do so by chance. See METHOD.md"
)


def vintages_error(message: str) -> AxiError:
    return AxiError(
        "usage",
        message,
        EXIT_USAGE,
        valid=list(VINTAGES),
        help=[f"run `ff-axi replicate moreira-muir --table I --vintages {','.join(VINTAGES)}`"],
    )


def parse_vintages(text: str) -> tuple[str, ...]:
    """The requested releases in the given order, after the baseline that is always there."""
    names = [n.strip() for n in text.split(",")]
    unknown = [n for n in names if n not in VINTAGES]
    if unknown:
        raise vintages_error(f"--vintages: unknown vintage {', '.join(map(repr, unknown))}")
    if len(set(names)) != len(names):
        twice = dict.fromkeys(n for n in names if names.count(n) > 1)
        raise vintages_error(f"--vintages: {', '.join(twice)} is listed more than once")
    if len(names) < MINIMUM:
        raise vintages_error(f"--vintages needs at least {MINIMUM} vintages, got {len(names)}")
    return (VINTAGE, *(n for n in names if n != VINTAGE))


@dataclass(frozen=True)
class Column:
    """Panel A on one release. A factor without a result has a reason code in `missing`."""

    name: str
    values: Values
    samples: list[list[Any]]  # column, start, end, N, c
    end: int
    files: list[PinnedFile] | list[CurrentFile]
    missing: dict[str, str]  # paper column -> reason code

    @property
    def release(self) -> str:
        return ",".join(dict.fromkeys(f.vintage for f in self.files))

    @property
    def short(self) -> bool:
        return self.end < CHOSEN.end_month


def _sample(name: str, r: FactorResult) -> list[Any]:
    return [name, month_label(r.start), month_label(r.end), int(r.cells["A", "N"]), round(r.c, 6)]


def archived_column(name: str, baseline: dict[str, FamilyData], refresh: bool = False) -> Column:
    """Panel A on one archived release, cut to the paper's months or to its own earlier end."""
    pins = archived_pins(name)
    complete = {f: (p["daily"], p["monthly"]) for f, p in pins.items() if len(p) == 2}
    codes = {
        fam: f"no_{fam}_{'_or_'.join(f for f in ('daily', 'monthly') if f not in p)}_file"
        for fam, p in pins.items()
        if len(p) < 2
    }
    try:
        data = load_families(complete, refresh)
        end = min(
            CHOSEN.end_month,
            *(min(int(d.daily.months[-1]), d.monthly.last_month) for d in data.values()),
        )
        data = {f: clip_to(d, baseline[f], f, end) for f, d in data.items()}
        done = tuple(n for n, (fam, _) in FACTORS.items() if fam in data)
        results = table_one(data, replace(CHOSEN, end_month=end), done)
    except AxiError as err:
        raise AxiError(
            err.code, f"vintage {name}: {err.message}", err.exit_code, err.help, err.valid
        ) from err
    return Column(
        name,
        table_one_values(results),
        [_sample(n, r) for n, r in results.items()],
        end,
        [p for pair in complete.values() for p in pair],
        {n: codes[fam] for n, (fam, _) in FACTORS.items() if fam not in data},
    )


def _samples(sections: list[tuple[str, Any]]) -> list[list[Any]]:
    return dict(sections)["samples"].rows


def _column(name: str, r: Replication, refresh: bool) -> Column:
    if name == VINTAGE:
        files = [p for pair in r.pins.values() for p in pair]
        return Column(name, r.run.values, _samples(r.run.sections), CHOSEN.end_month, files, {})
    if name == CURRENT:
        run, files = current_run(r, refresh)
        return Column(name, run.values, _samples(run.sections), CHOSEN.end_month, files, {})
    return archived_column(name, r.data, refresh)


def _value(cell: Cell, column: Column, baseline: Column) -> tuple[Any, str]:
    """The rounded value (a Decimal or None) and equal, differs or the reason code."""
    t = cell.target
    if cell.reproduced is None:
        return None, str(cell.reason)
    if t.column in column.missing:
        return None, column.missing[t.column]
    got = round_to(column.values["I", "A", t.column, t.statistic], t.decimals)
    return got, EQUAL if got == t.published else DIFFERS


def _summary(cells: list[Cell], columns: list[Column], shown: list[list[tuple[Any, str]]]):
    """Counts per vintage; every count after the first three covers French factors only."""
    rows = []
    french = [i for i, c in enumerate(cells) if c.target.column in FACTORS]
    for k, column in enumerate(columns):
        own = [row[k] for row in shown]
        done = [i for i in french if own[i][0] is not None]
        rows.append(
            [
                column.name,
                column.release,
                sum(v is not None for v, _ in own),
                sum(s == EQUAL for _, s in own),
                sum(v is None for v, _ in own),
                len(done),
                sum(own[i][1] == EQUAL for i in done),
                sum(own[i][0] != shown[i][0][0] for i in done),
                sum(own[i][1] == EQUAL and shown[i][0][1] == DIFFERS for i in done),
                sum(own[i][1] == DIFFERS and shown[i][0][1] == EQUAL for i in done),
                month_label(column.end),
                "short" if column.short else "full",
            ]
        )
    names = [
        *("vintage", "release", "computed", "equal_paper", "not_computed"),
        *("french_computed", "french_equal_paper", "french_changed_from_201509"),
        *("french_gained_vs_201509", "french_lost_vs_201509", "sample_end", "sample"),
    ]
    return ToonTable(names, rows)


def _failing(
    cells: list[Cell], columns: list[Column], shown: list[list[tuple[Any, str]]]
) -> dict[str, int]:
    """French cells that FAIL on 201509, by whether a full-sample release gives the paper value."""
    full = [k for k, c in enumerate(columns) if k and not c.short]
    failing = [
        row
        for cell, row in zip(cells, shown, strict=True)
        if cell.status == FAIL and cell.target.column in FACTORS
    ]
    hit = sum(any(row[k][1] == EQUAL for k in full) for row in failing)
    return {
        "failed_on_201509": len(failing),
        "equal_paper_on_another_full_sample_vintage": hit,
        "equal_paper_on_no_full_sample_vintage": len(failing) - hit,
    }


def _not_computed(cells: list[Cell], columns: list[Column]) -> ToonTable:
    per_factor = {
        n: sum(c.target.column == n for c in cells)
        for n in dict.fromkeys(c.target.column for c in cells)
    }
    rows: list[list[Any]] = []
    for column in columns:
        for code in dict.fromkeys(column.missing.values()):
            names = [n for n, c in column.missing.items() if c == code]
            detail = MISSING_FILE.get(column.name, "a file of this release is not pinned")
            rows.append([column.name, " ".join(names), sum(per_factor[n] for n in names), code])
            rows[-1].append(detail)
    skipped = [c for c in cells if c.reproduced is None]
    details = dict(reason_table(skipped).rows)
    for code, detail in details.items():
        own = [c for c in skipped if c.reason == code]
        names = dict.fromkeys(c.target.column for c in own)
        rows.append(["all", " ".join(names), len(own), code, detail])
    header = ["vintage", "columns", "cells", "reason", "detail"]
    return ToonTable(header, [_ints(row) for row in rows])


def _inputs(r: Replication, columns: list[Column]) -> ToonTable:
    rows = [[f.id, c.name, f.vintage, f.url, f.sha256] for c in columns for f in c.files]
    return ToonTable(["id", "used_by", "release", "url", "sha256"], [_ints(row) for row in rows])


def _ints(row: list[Any]) -> list[Any]:
    """Releases and vintage names as plain numbers, like `vintage: 201509` elsewhere."""
    return [int(x) if isinstance(x, str) and len(x) == 6 and x.isdigit() else x for x in row]


def golden_vintages() -> dict[str, Any]:
    """Panel A on the archived releases with input hashes, for the committed golden file."""
    r = compute("I")
    out = {}
    for name in VINTAGES:
        if name in (VINTAGE, CURRENT):
            continue  # the baseline has its own golden file; current files are not pinned
        column = archived_column(name, r.data)
        out[name] = {
            "inputs": {f.id: f.sha256 for f in column.files},
            "sample_end": month_label(column.end),
            "cells": {
                f"{t.column}/{t.statistic}": str(
                    round_to(column.values["I", "A", t.column, t.statistic], t.decimals)
                )
                for t in r.targets
                if t.panel == "A" and ("I", "A", t.column, t.statistic) in column.values
            },
        }
    return out


def table_one_sensitivity(names: tuple[str, ...], refresh: bool = False) -> tuple[str, int]:
    """Render Panel A per vintage. The exit code is that of the 201509 cells alone."""
    r = compute("I", refresh)
    cells = [c for c in r.cells if c.target.panel == "A"]
    columns = [_column(n, r, refresh) for n in names]
    baseline = columns[0]
    shown = [[_value(c, column, baseline) for column in columns] for c in cells]
    summary = summarize(cells)
    labels = [n if n == CURRENT else f"v{n}" for n in names]
    rows = []
    for cell, values in zip(cells, shown, strict=True):
        t = cell.target
        varies = "yes" if t.column in FACTORS else "no" if cell.reproduced is not None else None
        rows.append(
            [
                *(t.table, t.panel, t.page, t.column, t.statistic, number(t.published)),
                *(x for got, state in values for x in (number(got), state)),
                *(cell.status, cell.reason, varies),
            ]
        )
    header = [
        *("table", "panel", "page", "column", "statistic", "published"),
        *(x for label in labels for x in (label, f"{label}_vs_paper")),
        *("status", "reason", "varies_with_french_vintage"),
    ]
    samples = [[c.name, *row, "short" if c.short else "full"] for c in columns for row in c.samples]
    current = next((c for c in columns if c.name == CURRENT), None)
    summary_table = _summary(cells, columns, shown)
    items: list[tuple[str, Any]] = [
        ("vintage", int(VINTAGE)),
        ("source", SOURCE),
        ("vintages", ",".join(names)),
        *([("current_source", CURRENT_SOURCE)] if current else []),
        *([("current_vintage_note", MIXED)] if current and "," in current.release else []),
        ("paper", PAPER),
        ("tables", "I"),
        ("panel", "A"),
        ("cells", ToonTable(header, rows)),
        ("comparison_note", NOTE),
        (
            "vintage_summary",
            ToonTable(summary_table.columns, [_ints(x) for x in summary_table.rows]),
        ),
        ("french_failing_cells", _failing(cells, columns, shown)),
        ("reading", READING),
        *([("short_sample_note", SHORT)] if any(c.short for c in columns) else []),
        (
            "samples",
            ToonTable(
                ["vintage", "column", "start", "end", "N", "c", "sample"],
                [_ints(x) for x in samples],
            ),
        ),
        ("not_computed", _not_computed(cells, columns)),
        ("summary", {"decided_by": int(VINTAGE), **summary}),
        ("reasons", reason_table([c for c in cells if c.status in (PASS, FAIL)])),
        *method_items(("I",), r.run.convention),
        ("inputs", _inputs(r, columns)),
        (
            "help",
            [
                "run `ff-axi replicate moreira-muir --table I` for both panels on 201509 alone",
                "read 'Table I on several French releases' in replication/moreira-muir/METHOD.md",
            ],
        ),
    ]
    return encode(items), summary["exit"]
