"""The commands voltarget and oos. The formulas are in realtime.py."""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from .data import (
    DailyTable,
    DatasetInfo,
    Table,
    load,
    load_daily,
    month_label,
    monthly_daily_pair,
    resolve_dataset,
)
from .errors import EXIT_USAGE, AxiError
from .frames import check_order, factor_or_error, header, month_arg, pair_inputs
from .frames import rounded as _r
from .mve import max_sharpe
from .paper_volmanage import MIN_HISTORY, PaperManaged, managed_sample, paper_volmanage
from .realtime import (
    MAX_EXPOSURE,
    RISK_AVERSION,
    certainty_equivalent,
    check_months,
    performance,
    real_time,
    timing_variants,
)
from .timing import COSTS_BPS, appraisal_ratio, mean_abs_change, sharpe_ratio
from .toon import Table as ToonTable
from .toon import encode

INITIAL_MONTHS = 120
MIN_INITIAL = 12

_FORMULAS = {
    "realized_variance": "c / RV_(t-1)",
    "realized_vol": "c / sqrt(RV_(t-1))",
    "expected_variance": "c / exp(a + b log RV_(t-1))",
}
_DETAIL = {
    "full": (
        "looks ahead: c and the AR(1) coefficients are estimated once on the whole sample, which "
        "--start and --end set. Not usable in real time"
    ),
    "expanding": (
        "no look-ahead: month t uses c and AR(1) coefficients estimated again from the months "
        f"before t, at least {MIN_HISTORY} of them. Months before --start count as history"
    ),
}


@dataclass(frozen=True)
class _Pair:
    info: DatasetInfo  # the monthly one
    monthly: Table
    daily: DailyTable
    start: int | None
    end: int | None
    items: list[tuple[str, Any]]


def _pair(args: argparse.Namespace) -> _Pair:
    start, end = month_arg("--start", args.start), month_arg("--end", args.end)
    check_order(start, end)
    try:
        minfo, dinfo = monthly_daily_pair(resolve_dataset(args.dataset))
    except AxiError as e:
        if e.code == "no_daily_data":
            e.help = [f"use one of the valid datasets; {args.command} needs daily returns"]
        raise
    monthly = load(minfo, refresh=args.refresh)
    factor_or_error(minfo, monthly, args.factor)
    daily = load_daily(dinfo, refresh=args.refresh)
    items = header(monthly) + [
        ("dataset", minfo.id),
        ("factor", args.factor),
        pair_inputs(minfo, monthly, dinfo, daily),
        ("vintages_match", monthly.vintage == daily.vintage),
    ]
    return _Pair(minfo, monthly, daily, start, end, items)


def _span(months: np.ndarray) -> str:
    return f"{month_label(int(months[0]))}..{month_label(int(months[-1]))}"


def cmd_voltarget(args: argparse.Namespace) -> tuple[str, int]:
    cap = args.max_leverage
    if cap is not None and not (math.isfinite(cap) and cap > 0):
        raise AxiError("bad_value", "--max-leverage must be a positive number", EXIT_USAGE)
    p = _pair(args)
    full = args.c == "full"
    m, keep = managed_sample(args.factor, p.monthly, p.daily, args.c, p.start, p.end)
    months, f = m.months[keep], m.buy_hold[keep]
    check_months(f.size, args.factor)
    weights = timing_variants(
        m.buy_hold,
        m.lagged_rv,
        m.c_reference if full else None,
        None if full else MIN_HISTORY,
        cap,
    )
    rows, uses = [], []
    for name, every in weights.items():
        w = every[keep]
        r = performance(f, w, COSTS_BPS)
        rows.append(
            [
                name,
                *(_r(v, 4) for v in (r.alpha, r.alpha_se, r.sharpe, r.appraisal, r.abs_dw)),
                *(_r(r.net_alpha[b], 4) for b in COSTS_BPS),
                _r(r.breakeven, 2),
            ]
        )
        if name in _FORMULAS:
            formula, capped = _FORMULAS[name], None
        else:
            level = {"no_leverage": 1.0, "leverage_1.5": 1.5}.get(name, cap)
            formula = f"min(c / RV_(t-1), {level:g})"
            capped = int((weights["realized_variance"][keep] > level).sum())
        uses.append([name, formula, _r(float(w.mean()), 3), _r(float(w.max()), 3), capped])
    other = "expanding" if full else "full"
    command = f"ff-axi voltarget {p.info.id} --factor {args.factor}"
    items = p.items + [
        ("c_mode", args.c),
        ("c_detail", _DETAIL[args.c]),
        ("window", _span(months)),
        ("N", int(f.size)),
        ("raw_sharpe", _r(sharpe_ratio(f), 4)),
        (
            "variants",
            ToonTable(
                [
                    *("variant", "alpha", "alpha_se", "sharpe", "appraisal_ratio", "abs_dw"),
                    *(f"alpha_{b}bps" for b in COSTS_BPS),
                    "breakeven_bps",
                ],
                rows,
            ),
        ),
        ("weights", ToonTable(["variant", "weight", "mean", "max", "capped_months"], uses)),
        (
            "conventions",
            (
                "alphas are percent a month x12, against the raw factor; Sharpe and appraisal "
                "ratios x sqrt12; abs_dw is the mean absolute monthly change of the weight; c is "
                "set before a cap is applied and not changed by it; RV is the sample variance of "
                "the previous month's daily returns; se are HC1; the expected variance is an "
                "AR(1) of log RV, while the replication of Tables IV and V uses an AR(3)"
            ),
        ),
        (
            "costs",
            (
                "alpha after b bps is alpha - 12 x b / 100 x abs_dw, as in Table IV; drift of the "
                "position within a month is ignored; breakeven_bps is null without a positive alpha"
            ),
        ),
        ("help", [f"run `{command} --c {other}` to compare the c modes"]),
    ]
    return encode(items), 0


def _in_sample(label: str, res: PaperManaged) -> list[Any]:
    alpha = float(res.fit.coef[0])
    return [
        *(label, _span(res.months), res.fit.n, _r(alpha, 4)),
        _r(float(res.fit.se_hc1[0]), 4),
        _r(appraisal_ratio(alpha, res.fit.rmse()), 4),
        _r(sharpe_ratio(res.raw), 4),
        _r(sharpe_ratio(res.managed), 4),
        _r(max_sharpe(np.column_stack([res.raw, res.managed])), 4),
    ]


def cmd_oos(args: argparse.Namespace) -> tuple[str, int]:
    initial = args.initial_months
    if initial < MIN_INITIAL:
        raise AxiError(
            "bad_value",
            f"--initial-months must be at least {MIN_INITIAL}, got {initial}",
            EXIT_USAGE,
        )
    p = _pair(args)
    m, _ = managed_sample(args.factor, p.monthly, p.daily, "full", p.start, p.end)
    check_months(m.months.size - initial, f"{args.factor} after {initial} initial months")
    rt = real_time(m.buy_hold, m.lagged_rv, initial)
    months, f = m.months[initial:], m.buy_hold[initial:]
    first, last = int(months[0]), int(months[-1])
    rows = []
    for name, w, bounded in (
        ("real_time_combination", rt.combination, rt.bounded["combination"]),
        ("real_time_raw_only", rt.raw_only, rt.bounded["raw_only"]),
        ("raw_factor", np.ones(f.size), None),
        ("expanding_c_managed", rt.managed, None),
    ):
        r = w * f
        rows.append(
            [
                name,
                *(_r(sharpe_ratio(r), 4), _r(certainty_equivalent(r, RISK_AVERSION), 4)),
                *(_r(float(w.mean()), 3), _r(float(w.min()), 3), _r(float(w.max()), 3)),
                *(_r(mean_abs_change(w), 4), bounded),
            ]
        )
    whole = paper_volmanage(args.factor, p.monthly, p.daily, "full", p.start, p.end)
    same = paper_volmanage(args.factor, p.monthly, p.daily, "full", first, last)
    volmanage = f"ff-axi volmanage {p.info.id} --factor {args.factor} --method moreira-muir"
    items = p.items + [
        (
            "method",
            (
                "in the spirit of Cederburg, O'Doherty, Wang and Yan (2020) and Liu, Tang and Zhou "
                "(2019); not a replication of either"
            ),
        ),
        ("history_start", month_label(int(m.months[0]))),
        ("initial_months", initial),
        ("evaluation_window", _span(months)),
        ("N", int(f.size)),
        ("risk_aversion", RISK_AVERSION),
        ("leverage_bound", MAX_EXPOSURE),
        (
            "real_time_detail",
            (
                "no look-ahead: for month t, c, the means and the covariance come from the months "
                "before t. The combination holds x = Sigma^-1 mu / risk aversion of the raw and the "
                "managed factor; its position in the factor, x_raw + x_managed c / RV_(t-1), and that "
                "of raw_only are limited to +-leverage_bound. The managed factor alone is not limited"
            ),
        ),
        (
            "real_time",
            ToonTable(
                [
                    *("strategy", "sharpe", "cer_pct", "mean_position", "min_position"),
                    *("max_position", "abs_dw", "bounded_months"),
                ],
                rows,
            ),
        ),
        (
            "in_sample_detail",
            (
                "looks ahead: one c from all months of the row's window, as in the paper, and "
                "combination_sharpe uses the best fixed weights in hindsight. Not usable in real time"
            ),
        ),
        (
            "in_sample",
            ToonTable(
                [
                    *("sample", "window", "N", "alpha", "alpha_se", "appraisal_ratio"),
                    *("raw_sharpe", "managed_sharpe", "combination_sharpe"),
                ],
                [_in_sample("all_months", whole), _in_sample("evaluation_months", same)],
            ),
        ),
        (
            "conventions",
            (
                "cer_pct is the certainty-equivalent return, 12 x (mean - risk_aversion / 2 x "
                "variance) in percent; alpha is percent a month x12 with HC1 se; Sharpe ratios "
                "are x sqrt12 with the sample sd (n-1), and the variance and covariances are "
                "sample (n-1) too; trading costs are not deducted"
            ),
        ),
        (
            "help",
            [
                f"run `{volmanage} --start {month_label(first)} --end {month_label(last)}` for the in-sample row of the evaluation months",
                f"run `ff-axi voltarget {p.info.id} --factor {args.factor} --c expanding` for trading costs",
            ],
        ),
    ]
    return encode(items), 0
