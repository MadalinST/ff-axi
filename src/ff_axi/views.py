"""The short default of the long tables: few fields, totals first, and --fields or --full.

One rule for every command that prints a series. --series prints the value of every period; a series
of more than 100 rows is cut to its first 10, with its count. --full prints every row, and implies
--series. On a listing, --full prints every field and --fields adds fields to the default ones.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .errors import EXIT_USAGE, AxiError
from .toon import Table

PREVIEW_OVER = 100  # a table with more rows than this is cut to a preview
PREVIEW_ROWS = 10


@dataclass(frozen=True)
class View:
    full: bool = False
    fields: tuple[str, ...] = ()  # columns asked for on top of the default ones


SHORT = View()


def wants_series(series: bool, full: bool) -> bool:
    """--full is every row of the series, so it asks for the series."""
    return series or full


def series_items(name: str, table: Table, full: bool) -> list[tuple[str, Any]]:
    """The series of a command, cut to a preview when it is long and --full was not given."""
    items: list[tuple[str, Any]] = []
    rows = table.rows
    if len(rows) > PREVIEW_OVER and not full:
        items.append((f"{name}_shown", f"{PREVIEW_ROWS} of {len(rows)}; --full prints all"))
        rows = rows[:PREVIEW_ROWS]
    items.append((name, Table(table.columns, rows)))
    return items


def parse_view(full: bool, fields: str | None, columns: list[str]) -> View:
    """Check --full and --fields against the columns of the command, before any data is read."""
    if fields is None:
        return View(full)
    if full:
        raise AxiError("usage", "--full already prints every field; drop --fields", EXIT_USAGE)
    names = tuple(f.strip() for f in fields.split(","))
    unknown = [n for n in names if n not in columns]
    if unknown:
        raise AxiError(
            "usage",
            f"unknown field {', '.join(repr(n) for n in unknown)}",
            EXIT_USAGE,
            help=["pass --fields as a comma separated list of the valid names"],
            valid=columns,
        )
    return View(False, names)


def select(table: Table, default: list[str], view: View) -> Table:
    """The default columns of `table`, then the asked ones that are not among them."""
    names = list(dict.fromkeys([*default, *view.fields]))
    at = [table.columns.index(n) for n in names]
    return Table(names, [[row[i] for i in at] for row in table.rows])
