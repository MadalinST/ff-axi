"""Table I Panel A next to the public replication ballast, for the report only.

ballast (https://github.com/mal0ware/ballast, MIT) is a comparison and never a target.
Its values come from the committed file ballast_table1.json. Its conventions are run on
the pinned French files, so that their effect is measured and not guessed. Nothing here
changes a reproduced value or a status.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from decimal import Decimal
from importlib import resources
from pathlib import Path
from typing import Any

from .data import month_label
from .errors import EXIT_DATA, AxiError
from .moreira_muir import CHOSEN, FACTORS, FactorResult, table_one
from .pinned import PinnedFile
from .replicate import Replication, load_families, round_to, table_one_pins

# Read from ballast's src/ballast/managed.py, regress.py and PAPER.md.
CONVENTION = replace(CHOSEN, rv="sum_demeaned", c_sample="regression", se="HC0")
LATER = "202406"  # the newest pinned release with all files

DATA = "data release"
CONVENTIONS = "conventions"
BOTH = "conventions and data release"
UNKNOWN = "unknown"
CAUSES = (DATA, CONVENTIONS, BOTH, UNKNOWN)


@dataclass(frozen=True)
class BallastCell:
    """One cell; the values are unrounded (ballast prints six decimals)."""

    column: str
    statistic: str
    decimals: int
    paper: Decimal  # from targets.csv
    ours: float  # ff-axi on 201509
    ballast: float
    rerun: float  # ballast's conventions on 201509
    later: float  # ballast's conventions on 202406
    ballast_paper: Decimal  # the paper value as ballast copied it, to be checked only
    ballast_differs: bool  # ballast's own flag, to be checked only

    def rounded(self, value: float) -> Decimal:
        return round_to(value, self.decimals)

    def matches(self, value: float) -> bool:
        return self.rounded(value) == self.paper

    @property
    def convention_part(self) -> float:
        return self.rerun - self.ours

    @property
    def remaining_part(self) -> float:
        return self.ballast - self.rerun

    @property
    def remaining_is_larger(self) -> bool:
        return abs(self.remaining_part) > abs(self.convention_part)

    @property
    def cause(self) -> str | None:
        """None when ballast equals the paper. The rule is the same for every cell."""
        if self.matches(self.ballast):
            return None
        if self.matches(self.rerun):
            return DATA
        if self.matches(self.ours):
            moved = self.rounded(self.rerun) != self.rounded(self.ballast)
            return BOTH if moved else CONVENTIONS
        return UNKNOWN


@dataclass(frozen=True)
class Comparison:
    source: dict[str, Any]  # the committed file
    cells: list[BallastCell]
    samples: list[list[str]]  # column, ballast's months, months used here
    later_files: list[PinnedFile]


def ballast_path() -> Path:
    """The repository copy, or the copy shipped inside an installed wheel."""
    name = "ballast_table1.json"
    repo = Path(__file__).resolve().parents[2] / "replication" / "moreira-muir" / name
    if repo.is_file():
        return repo
    return Path(str(resources.files("ff_axi") / name))


def read_ballast() -> dict[str, Any]:
    path = ballast_path()
    try:
        source = json.loads(path.read_text("utf-8"))
        for cell in source["cells"]:
            float(cell["value"]), cell["column"], cell["statistic"], cell["paper"], cell["differs"]
        return source
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise AxiError("ballast_unreadable", f"cannot read {path}: {exc}", EXIT_DATA) from exc


def _months(r: FactorResult) -> str:
    return f"{month_label(r.start)} to {month_label(r.end)}"


def compare_ballast(r: Replication, refresh: bool = False) -> Comparison:
    """The 42 French-factor cells of Panel A; r must hold Table I on the pinned baseline."""
    source = read_ballast()
    theirs = {(c["column"], c["statistic"]): c for c in source["cells"]}
    pins = table_one_pins(LATER)
    rerun = table_one(r.data, CONVENTION)
    later = table_one(load_families(pins, refresh), CONVENTION)
    cells = []
    for t in r.targets:
        if (t.table, t.panel) != ("I", "A") or t.column not in FACTORS:
            continue
        own = theirs.get((t.column, t.statistic))
        if own is None:
            raise AxiError(
                "ballast_unreadable",
                f"{ballast_path()} has no value for {t.column} {t.statistic}",
                EXIT_DATA,
            )
        key = ("A", t.statistic)
        cells.append(
            BallastCell(
                t.column,
                t.statistic,
                t.decimals,
                t.published,
                r.run.values["I", "A", t.column, t.statistic],
                float(own["value"]),
                rerun[t.column].cells[key],
                later[t.column].cells[key],
                Decimal(str(own["paper"])),
                own["differs"],
            )
        )
    samples = [
        [n, f"{source['samples'][n]['start']} to {source['samples'][n]['end']}", _months(rerun[n])]
        for n in FACTORS
    ]
    return Comparison(source, cells, samples, [p for pair in pins.values() for p in pair])


def golden_ballast() -> dict[str, Any]:
    """ballast's conventions on both pinned releases with input hashes, for the golden file."""
    out: dict[str, Any] = {"convention": CONVENTION.describe()}
    for release in ("201509", LATER):
        pins = table_one_pins(release)
        results = table_one(load_families(pins), CONVENTION)
        out[release] = {
            "inputs": {p.id: p.sha256 for pair in pins.values() for p in pair},
            "cells": {
                f"{n}/{s}": round(v, 6)
                for n, f in results.items()
                for (panel, s), v in f.cells.items()
                if panel == "A"
            },
        }
    return out
