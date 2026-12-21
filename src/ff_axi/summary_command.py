"""The summary command: statistics of a window, and optionally its values and calendar years."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Any

import numpy as np

from .data import RATE_COLUMNS, resolve_dataset
from .frames import Frame, header, load_frame
from .frames import rounded as _r
from .stats import correlation, describe
from .toon import Table as ToonTable
from .toon import encode
from .views import series_items, wants_series

Items = list[tuple[str, Any]]
MONTHS_IN_YEAR = 12


def conventions(frame: Frame, series: bool, years: bool) -> str:
    """One line with what the numbers are: annualization, standard deviation, drawdown start."""
    p, unit = frame.periods, frame.unit
    text = (
        f"{'daily returns, ' if frame.unit == 'days' else ''}percent annualized (mean x{p} and "
        f"vol x sqrt{p}); vol is the sample sd (n-1); Sharpe is mean / vol, and RF is not "
        "subtracted because factors are excess returns; max drawdown is the worst fall from a "
        f"peak of wealth that starts at 1; corr is Pearson over the {unit}"
    )
    if series:
        text += f"; series values are percent per {unit[:-1]}, not annualized"
    if years:
        text += (
            "; years are compounded from the returns of the calendar year inside the window, "
            "prod(1 + r/100) - 1 in percent; n counts them, and a year with fewer than 12 "
            "months is partial and left out of extremes"
        )
    return text


def _kind(frame: Frame) -> str:
    return "day" if frame.unit == "days" else "month"


def series_table(frame: Frame, full: bool) -> Items:
    """The values of every row of the window, as the file has them, cut when long."""
    names = list(frame.table.factors)
    rows = [
        [frame.label(i), *(_r(float(v)) for v in frame.values[i])] for i in range(frame.dates.size)
    ]
    return series_items("series", ToonTable([_kind(frame), *names], rows), full)


@dataclass(frozen=True)
class Year:
    year: int
    n: int  # returns in the year inside the window
    months: int
    returns: np.ndarray  # compounded, percent, one per factor; NaN if a return is missing


def calendar_years(frame: Frame) -> list[Year]:
    """Compounded returns per calendar year of the window, oldest first."""
    daily = frame.unit == "days"
    dates = frame.dates.astype(int)
    years = dates // 10000 if daily else dates // 12
    months = dates // 100 if daily else dates
    out = []
    for y in np.unique(years):
        rows = years == y
        compounded = (np.prod(1 + frame.values[rows] / 100, axis=0) - 1) * 100
        out.append(Year(int(y), int(rows.sum()), int(np.unique(months[rows]).size), compounded))
    return out


def years_tables(frame: Frame, years: list[Year]) -> Items:
    names = list(frame.table.factors)
    rows = [[y.year, y.n, *(_r(float(v)) for v in y.returns)] for y in years]
    items: Items = [("years", ToonTable(["year", "n", *names], rows))]
    whole = [y for y in years if y.months == MONTHS_IN_YEAR]
    extremes = []
    for j, name in enumerate(names):
        have = [y for y in whole if not np.isnan(y.returns[j])]
        if name in RATE_COLUMNS or not have:
            continue
        best = max(have, key=lambda y: y.returns[j])
        worst = min(have, key=lambda y: y.returns[j])
        extremes.append(
            [name, best.year, _r(float(best.returns[j])), worst.year, _r(float(worst.returns[j]))]
        )
    if extremes:
        columns = ["factor", "best_year", "best_pct", "worst_year", "worst_pct"]
        items.append(("extremes", ToonTable(columns, extremes)))
    return items


def cmd_summary(args: argparse.Namespace) -> tuple[str, int]:
    info = resolve_dataset(args.dataset)
    frame = load_frame(info, args.start, args.end, args.refresh)
    table, values, periods = frame.table, frame.values, frame.periods
    items = header(table) + [("dataset", info.id), ("coverage", frame.coverage)]

    if values.shape[0] == 0:
        label = f"{args.start or 'start'}..{args.end or 'end'}"
        items += [
            ("window", label),
            ("status", "empty"),
            ("message", f"no {frame.unit} in {label}; dataset covers {frame.coverage}"),
            ("stats", ToonTable(["factor", "n", "mean_pct", "vol_pct", "sharpe", "maxdd_pct"], [])),
            (
                "help",
                [
                    f"run `ff-axi summary {info.id}` without a window",
                    "run `ff-axi list` to see date ranges",
                ],
            ),
        ]
        return encode(items), 0

    single = values.shape[0] == 1  # one row has no deviation, so the values are the answer
    items += [("window", frame.window), (frame.unit, values.shape[0])]
    keep = [j for j, f in enumerate(table.factors) if f not in RATE_COLUMNS]
    names = [table.factors[j] for j in keep]
    if single:
        items += [
            (
                "conventions",
                (
                    f"one {_kind(frame)}, so no statistics: the values are percent per "
                    f"{_kind(frame)}, as in the file, not annualized"
                ),
            ),
            *series_table(frame, args.full),
        ]
        if args.by_year:
            items += years_tables(frame, calendar_years(frame))
        command = f"ff-axi summary {info.id} --start YYYY-MM --end YYYY-MM"
        items.append(("help", [f"run `{command}` for a range, with statistics"]))
        return encode(items), 0

    rows = []
    for j, name in enumerate(table.factors):
        s = describe(values[:, j], with_sharpe=name not in RATE_COLUMNS, periods=periods)
        is_rate = name in RATE_COLUMNS
        rows.append(
            [name, s.n, _r(s.mean), _r(s.vol), _r(s.sharpe), None if is_rate else _r(s.maxdd)]
        )
    corr = correlation(values[:, keep])
    crows = [[names[i], *[_r(corr[i, j]) for j in range(len(names))]] for i in range(len(names))]
    method = " --method moreira-muir" if info.is_daily else ""
    series = wants_series(args.series, args.full)
    items += [
        ("conventions", conventions(frame, series, args.by_year)),
        ("stats", ToonTable(["factor", "n", "mean_pct", "vol_pct", "sharpe", "maxdd_pct"], rows)),
        ("corr", ToonTable(["factor", *names], crows)),
    ]
    if series:
        items += series_table(frame, args.full)
    if args.by_year:
        items += years_tables(frame, calendar_years(frame))
    more = (
        f"--series for every {_kind(frame)}'s values (--full when there are more than 100), "
        "--by-year for calendar-year returns"
    )
    items.append(
        (
            "help",
            [
                f"run `ff-axi volmanage {info.id} --factor {names[0]}{method}` for volatility-managed returns",
                f"run `ff-axi summary {info.id} --start YYYY-MM --end YYYY-MM` to change the window; add {more}",
            ],
        )
    )
    return encode(items), 0
