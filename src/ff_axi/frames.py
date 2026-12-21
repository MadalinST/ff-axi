"""What the commands share: month arguments, windows on a dataset, and the header rows."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

import numpy as np

from .data import (
    RATE_COLUMNS,
    DailyTable,
    DatasetInfo,
    Table,
    day_label,
    load,
    load_daily,
    month_index,
    month_label,
)
from .errors import EXIT_NOT_FOUND, EXIT_USAGE, AxiError
from .stats import DAYS_PER_YEAR, PERIODS_PER_YEAR
from .toon import Table as ToonTable

_MONTH_ARG = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


def month_arg(flag: str, text: str | None) -> int | None:
    if text is None:
        return None
    m = _MONTH_ARG.match(text)
    if m is None:
        raise AxiError("bad_value", f"{flag} must be YYYY-MM, got {text!r}", EXIT_USAGE)
    return month_index(int(m.group(1)), int(m.group(2)))


def rounded(x: float | None, nd: int = 2) -> float | None:
    if x is None or np.isnan(x):
        return None
    return round(float(x), nd)


def check_order(start: int | None, end: int | None) -> None:
    if start is not None and end is not None and start > end:
        raise AxiError(
            "bad_window",
            f"--start {month_label(start)} is after --end {month_label(end)}",
            EXIT_USAGE,
        )


def _clip(table: Table, start: int | None, end: int | None) -> tuple[np.ndarray, int]:
    """Return (values in window, first month index of the window)."""
    lo = table.first_month if start is None else max(start, table.first_month)
    hi = table.last_month if end is None else min(end, table.last_month)
    check_order(start, end)
    if lo > hi:
        return table.values[:0], lo
    return table.values[lo - table.first_month : hi - table.first_month + 1], lo


def vintage_of(table: Table | DailyTable) -> int | str:
    return int(table.vintage) if table.vintage.isdigit() else table.vintage


def header(table: Table | DailyTable) -> list[tuple[str, Any]]:
    return [("vintage", vintage_of(table)), ("source", table.source)]


def coverage(table: Table) -> str:
    return f"{month_label(table.first_month)}..{month_label(table.last_month)}"


@dataclass(frozen=True)
class Frame:
    """The part of a dataset inside a window, with the words that describe it."""

    table: Table | DailyTable
    values: np.ndarray
    dates: np.ndarray  # of every row: a month index, or YYYYMMDD for daily data
    coverage: str
    unit: str  # "months" or "days"
    periods: int  # a year

    def label(self, row: int) -> str:
        return (day_label if self.unit == "days" else month_label)(int(self.dates[row]))

    @property
    def window(self) -> str:
        return f"{self.label(0)}..{self.label(-1)}" if self.dates.size else ""


def load_frame(info: DatasetInfo, start: str | None, end: str | None, refresh: bool) -> Frame:
    lo, hi = month_arg("--start", start), month_arg("--end", end)
    if not info.is_daily:
        table = load(info, refresh=refresh)
        values, first = _clip(table, lo, hi)
        months = first + np.arange(values.shape[0])
        return Frame(table, values, months, coverage(table), "months", PERIODS_PER_YEAR)
    daily = load_daily(info, refresh=refresh)
    check_order(lo, hi)
    keep = np.ones(daily.dates.size, dtype=bool)
    if lo is not None:
        keep &= daily.months >= lo
    if hi is not None:
        keep &= daily.months <= hi
    span = f"{day_label(int(daily.dates[0]))}..{day_label(int(daily.dates[-1]))}"
    return Frame(daily, daily.values[keep], daily.dates[keep], span, "days", DAYS_PER_YEAR)


def factor_or_error(info: DatasetInfo, table: Table | DailyTable, factor: str) -> None:
    valid = [f for f in table.factors if f not in RATE_COLUMNS]
    if factor not in valid:
        raise AxiError(
            "unknown_factor",
            f"dataset {info.id} has no factor {factor!r}",
            EXIT_NOT_FOUND,
            help=[f"run `ff-axi summary {info.id}` to see factors"],
            valid=valid,
        )


def pair_inputs(
    minfo: DatasetInfo, monthly: Table, dinfo: DatasetInfo, daily: DailyTable
) -> tuple[str, ToonTable]:
    """The `inputs` table of a command that reads a monthly and a daily file."""
    return (
        "inputs",
        ToonTable(
            ["dataset", "frequency", "vintage", "source", "start", "end"],
            [
                [
                    *(minfo.id, "monthly", vintage_of(monthly), monthly.source),
                    *(month_label(monthly.first_month), month_label(monthly.last_month)),
                ],
                [
                    *(dinfo.id, "daily", vintage_of(daily), daily.source),
                    *(day_label(int(daily.dates[0])), day_label(int(daily.dates[-1]))),
                ],
            ],
        ),
    )
