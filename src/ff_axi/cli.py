"""Command line interface. Output is compact TOON on stdout."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from typing import Any

import numpy as np

from . import __version__
from .claims import LIST_COLUMNS, SHORT_CLAIMS, list_claims, verify
from .data import (
    DATASETS,
    DatasetInfo,
    day_label,
    load,
    load_daily,
    month_label,
    monthly_daily_pair,
    resolve_dataset,
    using_cache_dir,
)
from .errors import EXIT_RUNTIME, EXIT_USAGE, AxiError
from .extension import extend
from .figure_report import FIGURES, replicate_figure
from .frames import (
    check_order,
    coverage,
    factor_or_error,
    header,
    month_arg,
    pair_inputs,
    vintage_of,
)
from .frames import rounded as _r
from .frontier_commands import cmd_grs, cmd_regress, cmd_rolling_beta, cmd_spanning
from .guide import USAGE, guide
from .moreira_muir import CHOSEN
from .paper_volmanage import MIN_HISTORY, PaperManaged, paper_volmanage, sample_bounds
from .replicate import CELL_FIELDS, PAPERS, SHORT_CELLS, TABLES, replicate
from .report import DEFAULT_DIR, report
from .sensitivity import VINTAGES, parse_vintages, table_one_sensitivity, vintages_error
from .stats import describe
from .summary_command import cmd_summary
from .timing import appraisal_ratio, sharpe_ratio
from .timing_commands import INITIAL_MONTHS, cmd_oos, cmd_voltarget
from .toon import Table as ToonTable
from .toon import encode
from .views import View, parse_view, select, series_items, wants_series
from .vintages import ROW_FIELDS, compare_vintages
from .volmanage import volmanage

DESCRIPTION = "Analyze Fama-French factors and check a published paper's numbers cell by cell"
_LIST_COLUMNS = [
    *("id", "region", "factors", "start", "end", "months", "vintage", "status"),
    *("frequency", "days", "source"),
]
LIST_FIELDS = [*_LIST_COLUMNS, "range"]
SHORT_LIST = ["id", "factors", "range", "vintage"]


class _Formatter(argparse.HelpFormatter):
    """The default help layout, with the line breaks of the examples kept."""

    def _fill_text(self, text: str, width: int, indent: str) -> str:
        if text.startswith("examples:"):
            return "".join(indent + line for line in text.splitlines(keepends=True))
        return super()._fill_text(text, width, indent)


class _Parser(argparse.ArgumentParser):
    """argparse that raises structured errors instead of printing usage text."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, formatter_class=_Formatter, **kwargs)

    def error(self, message: str) -> Any:
        raise usage_error(self, message)

    def examples(self, *lines: str) -> None:
        self.epilog = "\n".join(["examples:", *(f"  {line}" for line in lines)])


class _Root(_Parser):
    """The parser of `ff-axi` itself: its help is the home view."""

    def format_help(self) -> str:
        return home_text() + "\n"


def usage_error(parser: argparse.ArgumentParser, message: str) -> AxiError:
    """A usage error that names the flags of the command, so one more call can fix it."""
    flags = [s for a in parser._actions for s in a.option_strings if s.startswith("--")]
    return AxiError(
        "usage",
        message,
        EXIT_USAGE,
        help=[
            f"valid flags for `{parser.prog}`: {', '.join(flags)}",
            f"run `{parser.prog} --help` for usage",
        ],
    )


# The three flags that shape what a command prints, and why one does not apply to a command. Where a
# command has the flag is read from its parser, so the text cannot say anything else than the code.
_OUTPUT_FLAGS = {
    "--series": "it prints no series of months or days",
    "--full": "it prints no list that is cut short",
    "--fields": "it has no listing with optional fields",
}
_ONLY_WITH = {
    ("--series", "replicate"): "--figure 2 or 3",
    ("--full", "verify"): "--list",
    ("--fields", "verify"): "--list",
}
_SUMMARY_FIELDS = (
    "its stats table already has n, mean_pct, vol_pct, sharpe and maxdd_pct for every factor"
)


def unrecognized(root: Any, name: str | None, unknown: list[str]) -> AxiError:
    """The usage error of an argument that the command does not have. For --series, --full and
    --fields it says where the flag works, since an agent that tried it on one command will try it
    on another."""
    command = root.commands.get(name, root) if name else root
    flag = next((u.split("=")[0] for u in unknown if u.startswith("--")), None)
    if name is None or flag not in _OUTPUT_FLAGS:
        return usage_error(command, f"unrecognized arguments: {' '.join(unknown)}")
    reason = _SUMMARY_FIELDS if (flag, name) == ("--fields", "summary") else _OUTPUT_FLAGS[flag]
    where = [
        f"{n} {_ONLY_WITH[flag, n]}" if (flag, n) in _ONLY_WITH else n
        for n, c in root.commands.items()
        if any(flag in a.option_strings for a in c._actions)
    ]
    err = usage_error(command, f"{flag} does not apply to `{command.prog}`: {reason}")
    err.help.insert(0, f"{flag} works on: {', '.join(where)}")
    return err


_SERIES = "also print {unit}; more than 100 rows show the first 10"
_FULL_SERIES = "implies --series: every row, not the first 10 of more than 100"


def build_parser() -> _Parser:
    p = _Root(prog="ff-axi", description=DESCRIPTION, allow_abbrev=False)
    p.add_argument("-v", "-V", "--version", action="version", version=__version__)
    p.examples(
        "ff-axi",
        "ff-axi summary ff5 --start 2020-01 --end 2025-12",
        "ff-axi verify mm2017-I-A-Mkt-alpha",
    )
    sub = p.add_subparsers(dest="command", parser_class=_Parser)
    p.commands = sub.choices

    def common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument(
            "--refresh", action="store_true", help="re-download from the Ken French site"
        )

    def window(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--start", metavar="YYYY-MM", help="first month (inclusive)")
        sp.add_argument("--end", metavar="YYYY-MM", help="last month (inclusive)")

    def fields(sp: argparse.ArgumentParser, columns: list[str]) -> None:
        sp.add_argument(
            "--fields",
            metavar="A,B,...",
            help=f"fields to add to the default ones, from {', '.join(columns)}",
        )

    sp = sub.add_parser("list", help="datasets with factors and date range", allow_abbrev=False)
    sp.add_argument(
        "--full", action="store_true", help=f"every field (default {', '.join(SHORT_LIST)})"
    )
    fields(sp, LIST_FIELDS)
    sp.examples("ff-axi list", "ff-axi list --fields months,source", "ff-axi list --full")
    common(sp)

    sp = sub.add_parser(
        "summary",
        help="annualized mean, vol, Sharpe, max drawdown and correlations",
        allow_abbrev=False,
    )
    sp.add_argument("dataset", help="a dataset id of `ff-axi list`, monthly or daily")
    window(sp)
    sp.add_argument(
        "--series",
        action="store_true",
        help=_SERIES.format(unit="the value of every month (day) of the window"),
    )
    sp.add_argument(
        "--by-year",
        action="store_true",
        help="also print the compounded return of every calendar year of the window",
    )
    sp.add_argument(
        "--full",
        action="store_true",
        help=_FULL_SERIES,
    )
    common(sp)
    sp.examples(
        "ff-axi summary ff5 --start 2020-01 --end 2025-12",
        "ff-axi summary ff3 --start 2008-10 --end 2008-10",
        "ff-axi summary ff3 --start 1990-01 --end 2024-12 --by-year",
        "ff-axi summary ff3-daily --start 2020-02 --end 2020-03 --series",
    )

    sp = sub.add_parser(
        "volmanage",
        help="raw vs volatility-managed factor, by rolling variance or the paper's method",
        description=(
            "rolling (default): weight from the variance of trailing monthly returns; not the "
            "paper's method. moreira-muir: c / RV_(t-1) * f_t with the variance of the previous "
            "month's daily returns, and the regression on the raw factor. An option of the other "
            "method is a usage error."
        ),
        allow_abbrev=False,
    )
    sp.add_argument("dataset")
    sp.add_argument("--factor", required=True, help="factor column, e.g. Mkt-RF")
    sp.add_argument(
        "--method",
        choices=("rolling", "moreira-muir"),
        default="rolling",
        help="rolling (default) or moreira-muir, the construction of the 2017 paper",
    )
    sp.add_argument(
        "--c",
        choices=("full", "expanding"),
        default=None,
        help=(
            "moreira-muir only. full (default): one c from the whole sample, as in the paper, "
            "looks ahead; expanding: c from months before t only, after "
            f"{MIN_HISTORY} months of history"
        ),
    )
    sp.add_argument(
        "--window",
        type=int,
        default=None,
        metavar="N",
        help="rolling only: trailing months for realized variance (default 12)",
    )
    sp.add_argument(
        "--scaling",
        choices=("expanding", "full"),
        default=None,
        help="rolling only, scaling constant: expanding (default, no look-ahead) or full-sample",
    )
    sp.add_argument(
        "--max-leverage",
        type=float,
        default=None,
        metavar="L",
        help="rolling only: cap the weight at L (default no cap)",
    )
    sp.add_argument(
        "--min-months",
        type=int,
        default=None,
        metavar="N",
        help="rolling only: months needed before the expanding constant is trusted (default 36)",
    )
    sp.add_argument(
        "--series",
        action="store_true",
        help=_SERIES.format(unit="the managed return of every month"),
    )
    sp.add_argument("--full", action="store_true", help=_FULL_SERIES)
    window(sp)
    common(sp)
    sp.examples(
        "ff-axi volmanage ff5 --factor Mkt-RF",
        "ff-axi volmanage ff3 --factor Mkt-RF --method moreira-muir",
        "ff-axi volmanage ff3 --factor HML --method moreira-muir --c expanding",
    )

    def assets(sp: argparse.ArgumentParser) -> None:
        sp.add_argument(
            "dataset",
            nargs="?",
            help=(
                "any dataset id of `ff-axi list`; a factor that it lacks is taken from the one "
                "other dataset of its region and frequency that has it, or named dataset:factor"
            ),
        )

    sp = sub.add_parser(
        "regress",
        help="factor regression with White and Newey-West t-statistics",
        description=(
            "OLS of one factor on others: annualized alpha, betas, White and Newey-West errors, "
            "R2, residual volatility and appraisal ratio."
        ),
        allow_abbrev=False,
    )
    assets(sp)
    sp.add_argument("--y", required=True, metavar="F", help="factor to explain, or dataset:factor")
    sp.add_argument(
        "--x",
        required=True,
        metavar="A,B,...",
        help="explanatory factors, each also as dataset:factor",
    )
    sp.add_argument(
        "--nw-lags",
        type=int,
        default=None,
        metavar="L",
        help="Newey-West lags (default floor(4 (N / 100)^(2/9)); 0 gives the White errors)",
    )
    window(sp)
    common(sp)
    sp.examples(
        "ff-axi regress ff5 --y HML --x Mkt-RF,SMB,RMW,CMA",
        "ff-axi regress ff3 --y HML --x Mkt-RF --nw-lags 6 --start 1990-01",
    )

    sp = sub.add_parser(
        "rolling-beta",
        help="alpha and betas over a trailing window",
        description="The regression of `regress` on every trailing window, labelled by its end.",
        allow_abbrev=False,
    )
    assets(sp)
    sp.add_argument("--y", required=True, metavar="F", help="factor to explain, or dataset:factor")
    sp.add_argument(
        "--x",
        required=True,
        metavar="A,B,...",
        help="explanatory factors, each also as dataset:factor",
    )
    sp.add_argument(
        "--window",
        type=int,
        default=None,
        metavar="N",
        help="months, or days for a daily dataset (default 60 months or 252 days)",
    )
    sp.add_argument(
        "--series",
        action="store_true",
        help=_SERIES.format(unit="the coefficients of every window"),
    )
    sp.add_argument("--full", action="store_true", help=_FULL_SERIES)
    window(sp)
    common(sp)
    sp.examples(
        "ff-axi rolling-beta ff5 --y HML --x Mkt-RF,CMA",
        "ff-axi rolling-beta ff3 --y SMB --x Mkt-RF --window 120 --series",
    )

    for name, text in (
        ("grs", "Gibbons-Ross-Shanken test that all alphas are jointly zero"),
        ("spanning", "Huberman-Kandel and Kan-Zhou tests that the factors span the frontier"),
    ):
        sp = sub.add_parser(name, help=text, description=text + ".", allow_abbrev=False)
        assets(sp)
        sp.add_argument("--test", required=True, metavar="A,B,...", help="factors to be tested")
        sp.add_argument(
            "--factors", required=True, metavar="X,Y,...", help="factors that should explain them"
        )
        window(sp)
        common(sp)
        sp.examples(
            f"ff-axi {name} ff5 --test HML,RMW,CMA --factors Mkt-RF,SMB",
            f"ff-axi {name} ff3 --test HML --factors Mkt-RF,SMB --start 1990-01",
        )

    sp = sub.add_parser(
        "voltarget",
        help="volatility-timing variants of a factor, with turnover and trading costs",
        description=(
            "The weights of Moreira and Muir's Tables IV and V for any factor: realized variance, "
            "realized volatility, expected variance (AR(1) of log RV) and leverage caps, with "
            "alpha after trading costs and the break-even cost."
        ),
        allow_abbrev=False,
    )
    sp.add_argument("dataset", help="ff3, ff5 or mom")
    sp.add_argument("--factor", required=True, help="factor column, e.g. Mkt-RF")
    sp.add_argument(
        "--c",
        choices=("full", "expanding"),
        default="full",
        help=(
            "full (default): c and the AR(1) from the whole sample, looks ahead; "
            "expanding: both from months before t only"
        ),
    )
    sp.add_argument(
        "--max-leverage",
        type=float,
        default=None,
        metavar="L",
        help="one more variant, with the weight capped at L (caps 1 and 1.5 are always there)",
    )
    window(sp)
    common(sp)
    sp.examples(
        "ff-axi voltarget ff3 --factor Mkt-RF",
        "ff-axi voltarget ff3 --factor Mkt-RF --c expanding --max-leverage 2",
    )

    sp = sub.add_parser(
        "oos",
        help="real-time evaluation of volatility management next to the in-sample result",
        description=(
            "A mean-variance investor combines the raw and the managed factor using only earlier "
            "months. In the spirit of Cederburg et al. (2020) and Liu, Tang and Zhou (2019), not a "
            "replication of them. --start is the first month of the history."
        ),
        allow_abbrev=False,
    )
    sp.add_argument("dataset", help="ff3, ff5 or mom")
    sp.add_argument("--factor", required=True, help="factor column, e.g. Mkt-RF")
    sp.add_argument(
        "--initial-months",
        type=int,
        default=INITIAL_MONTHS,
        metavar="N",
        help=f"months of history before the first evaluated one (default {INITIAL_MONTHS})",
    )
    window(sp)
    common(sp)
    sp.examples(
        "ff-axi oos ff3 --factor Mkt-RF",
        "ff-axi oos ff5 --factor HML --initial-months 240",
    )

    sp = sub.add_parser(
        "replicate",
        help="compare a published paper's tables with reproduced values, cell by cell",
        description=(
            "Rebuild published tables from pinned archive files. "
            "Exit 0 only when every requested cell matches at the printed decimals, "
            "5 when any cell fails or is not computed, 4 on a data or checksum error. With "
            "--vintage current or --vintages the status and the exit code still come from the "
            "pinned files. "
            "--extend runs the same method on the latest data: an extension, not a replication, "
            "with no pass or fail (exit 0)."
        ),
        allow_abbrev=False,
    )
    sp.add_argument("paper", choices=PAPERS)
    sp.add_argument(
        "--table",
        choices=TABLES,
        metavar="T",
        help=f"one of {', '.join(TABLES)} (default all)",
    )
    sp.add_argument(
        "--figure",
        choices=FIGURES,
        metavar="N",
        help=(
            "one figure of the paper, 1 to 7, as numbers, with the numbers the text prints as "
            "PASS or FAIL; plotted lines are compared by eye only. Figure 7 only says what it "
            "would take. Combines with --svg, --series, --refresh and --cache-dir"
        ),
    )
    sp.add_argument("--svg", metavar="FILE", help="with --figure: write the drawing to FILE")
    sp.add_argument(
        "--series", action="store_true", help="with --figure 2 or 3: also print every month"
    )
    sp.add_argument(
        "--refresh",
        action="store_true",
        help="re-download every input file (checksums of the pinned files still apply)",
    )
    sp.add_argument(
        "--vintage",
        choices=("pinned", "current"),
        default=None,
        help=(
            "pinned (default): the archived files of the paper's time; current: the same cells "
            "also on today's French files, side by side, same samples (not with --report)"
        ),
    )
    sp.add_argument(
        "--vintages",
        metavar="LIST",
        help=(
            "with --table I only: Panel A on at least three French releases side by side, comma "
            f"separated, from {', '.join(VINTAGES)}; {VINTAGES[0]} is always included, comes first "
            "and alone decides the status and the exit code (not with --vintage, --report, --extend)"
        ),
    )
    sp.add_argument(
        "--report",
        action="store_true",
        help="write REPORT.md and REPORT.html for the whole paper (not with --table)",
    )
    sp.add_argument(
        "--report-dir",
        metavar="DIR",
        help=f"directory for the report files (default {DEFAULT_DIR}); needs --report",
    )
    sp.add_argument(
        "--extend",
        action="store_true",
        help=(
            "extension, not a replication: the method on today's French files, for the paper's "
            "months and for the full period from the start of the paper's sample to the latest "
            "month; it has no pass or fail. It prints how many cells of the replication match, "
            "differ or are not replicable, taken from the real result. Not with --table, "
            "--vintage, --report or --report-dir"
        ),
    )
    sp.add_argument(
        "--after-paper",
        action="store_true",
        help="with --extend: also the months after the paper's sample (2015-05 on) on their own",
    )
    sp.add_argument(
        "--full",
        action="store_true",
        help=(
            "every cell and field, with the method and the input checksums (default: totals and "
            f"{', '.join(SHORT_CELLS)}; all cells of one table, a preview of the whole paper)"
        ),
    )
    fields(sp, list(dict.fromkeys([*CELL_FIELDS, *ROW_FIELDS])))
    cache_option(sp)
    sp.examples(
        "ff-axi replicate moreira-muir",
        "ff-axi replicate moreira-muir --table I --fields diff,reason",
        "ff-axi replicate moreira-muir --full",
    )

    sp = sub.add_parser(
        "verify",
        help="check one published number of the replicated paper, by claim id",
        description=(
            "Check one claim of Moreira and Muir (2017) on the files it requires. Outcomes: pass "
            "(exit 0); fail (5); not replicable, the data is not public or not from the French "
            "library (5); vintage differs, "
            "computed on other files than the claim requires, so neither pass nor fail (6). "
            "An unknown id is exit 3, a data or checksum error 4."
        ),
        allow_abbrev=False,
    )
    sp.add_argument("claim", nargs="?", metavar="claim-id", help="e.g. mm2017-I-A-Mkt-alpha")
    sp.add_argument("--list", action="store_true", help="list all claims; needs no data")
    sp.add_argument(
        "--full",
        action="store_true",
        help=f"with --list: every claim and field (default {', '.join(SHORT_CLAIMS)})",
    )
    fields(sp, LIST_COLUMNS)
    sp.add_argument(
        "--table", choices=TABLES, metavar="T", help=f"with --list: one of {', '.join(TABLES)}"
    )
    sp.add_argument(
        "--vintage",
        choices=("pinned", "current"),
        default=None,
        help="pinned (default): the files the claim requires; current: today's French files",
    )
    sp.add_argument(
        "--refresh",
        action="store_true",
        help="re-download the input files (checksums of the pinned files still apply)",
    )
    cache_option(sp)
    sp.examples(
        "ff-axi verify mm2017-I-A-Mkt-alpha",
        "ff-axi verify --list --table IV",
        "ff-axi verify mm2017-I-A-Mkt-alpha --vintage current",
    )
    return p


def cache_option(sp: argparse.ArgumentParser) -> None:
    sp.add_argument(
        "--cache-dir",
        metavar="DIR",
        help=(
            "read and store the data files in DIR for this call, in place of $FF_AXI_CACHE_DIR "
            "or the default cache; same layout, same checksum checks"
        ),
    )


# ---------------------------------------------------------------- rendering


def render_error(err: AxiError) -> str:
    items: list[tuple[str, Any]] = [
        ("error", err.message),
        ("code", err.code),
        ("exit", err.exit_code),
    ]
    if err.valid is not None:
        items.append(("valid", err.valid))
    if err.help:
        items.append(("help", err.help))
    return encode(items)


# ----------------------------------------------------------------- commands


def _list_row(info: DatasetInfo, refresh: bool) -> list[Any]:
    if info.is_daily:
        d = load_daily(info, refresh=refresh)
        months = int(np.unique(d.months).size)
        span = [day_label(int(d.dates[0])), day_label(int(d.dates[-1])), months]
        table, days = d, int(d.dates.size)
    else:
        table = load(info, refresh=refresh)
        span = [month_label(table.first_month), month_label(table.last_month), table.n_months]
        days = None
    factors = "/".join(table.factors)
    tail = [vintage_of(table), "ok", info.frequency, days, table.source]
    return [info.id, info.region, factors, *span, *tail]


def cmd_list(args: argparse.Namespace) -> tuple[str, int]:
    view = parse_view(args.full, args.fields, LIST_FIELDS)
    rows, errors = [], []
    for info in DATASETS.values():
        try:
            rows.append(_list_row(info, args.refresh))
        except AxiError as e:
            names = "/".join(info.factors)
            rows.append(
                [
                    info.id,
                    info.region,
                    names,
                    *[None] * 4,
                    "unavailable",
                    info.frequency,
                    None,
                    None,
                ]
            )
            errors.append([info.id, e.code, e.message])
    table = ToonTable(
        [*_LIST_COLUMNS, "range"],
        [[*r, f"{r[3]}..{r[4]}" if r[3] else None] for r in rows],
    )
    shown = ToonTable(_LIST_COLUMNS, rows) if view.full else select(table, SHORT_LIST, view)
    items: list[tuple[str, Any]] = [("datasets", shown)]
    code = 0
    if errors:
        items.append(("errors", ToonTable(["id", "code", "message"], errors)))
        items.append(("help", ["run `ff-axi list --refresh` to retry the download"]))
        code = 4
    else:
        items.append(
            (
                "help",
                [
                    "run `ff-axi summary ff5 --start 2020-01 --end 2025-12` for performance stats",
                    "run `ff-axi volmanage ff5 --factor Mkt-RF` for volatility-managed returns",
                    "run `ff-axi volmanage ff3 --factor Mkt-RF --method moreira-muir` for the paper's method",
                ],
            )
        )
    return encode(items), code


_ROLLING_DEFAULTS = {"window": 12, "scaling": "expanding", "max_leverage": None, "min_months": 36}


def cmd_volmanage(args: argparse.Namespace) -> tuple[str, int]:
    """Reject the options of the other method, then run the chosen one."""
    paper = args.method == "moreira-muir"
    foreign = [k for k in (_ROLLING_DEFAULTS if paper else ("c",)) if getattr(args, k) is not None]
    if foreign:
        flags = ", ".join("--" + k.replace("_", "-") for k in foreign)
        other = "rolling" if paper else "moreira-muir"
        raise AxiError(
            "usage",
            f"{flags} belongs to --method {other}, not to --method {args.method}",
            EXIT_USAGE,
            help=[f"drop {flags}, or use --method {other}"],
        )
    if paper:
        return _volmanage_paper(args)
    for key, value in _ROLLING_DEFAULTS.items():
        if getattr(args, key) is None:
            setattr(args, key, value)
    return _volmanage_rolling(args)


_C_DETAIL = {
    "full": (
        "looks ahead: one c from every return of the sample, as in the paper (p. 1616, "
        "footnote 6). --start and --end set that sample. Not usable in real time"
    ),
    "expanding": (
        "no look-ahead: c at month t uses only months before t, at least "
        f"{MIN_HISTORY} with a return and a prior-month variance. Months before --start count as "
        "history; --start and --end only choose the months reported and regressed"
    ),
}


def _volmanage_paper(args: argparse.Namespace) -> tuple[str, int]:
    start, end = month_arg("--start", args.start), month_arg("--end", args.end)
    check_order(start, end)
    c_mode = args.c or "full"
    minfo, dinfo = monthly_daily_pair(resolve_dataset(args.dataset))
    monthly = load(minfo, refresh=args.refresh)
    factor_or_error(minfo, monthly, args.factor)
    daily = load_daily(dinfo, refresh=args.refresh)
    command = f"ff-axi volmanage {minfo.id} --factor {args.factor} --method moreira-muir"
    same = monthly.vintage == daily.vintage
    items = header(monthly) + [
        ("dataset", minfo.id),
        ("factor", args.factor),
        ("method", "moreira-muir: managed_t = c / RV_(t-1) x raw_t (eq. 1, p. 1616)"),
        pair_inputs(minfo, monthly, dinfo, daily),
        ("vintages_match", same),
        ("c_mode", c_mode),
        ("c_detail", _C_DETAIL[c_mode]),
    ]
    hints = [] if same else [f"run `{command} --refresh` to bring both files to one vintage"]
    lo, hi = sample_bounds(monthly, daily, start, end, c_mode)
    if lo > hi:
        first, last = sample_bounds(monthly, daily, None, None, c_mode)
        items += [
            ("status", "empty"),
            (
                "message",
                (
                    "no managed months in the window; with this c mode they run from "
                    f"{month_label(first)} to {month_label(last)}"
                ),
            ),
            ("regression", ToonTable(["term", "estimate", "se", "t"], [])),
            ("help", [*hints, f"run `{command} --c {c_mode}` without a window"]),
        ]
        return encode(items), 0
    res = paper_volmanage(args.factor, monthly, daily, c_mode, start, end)
    items += _paper_result(res, c_mode, wants_series(args.series, args.full), args.full)
    other = "expanding" if c_mode == "full" else "full"
    items.append(
        ("help", [*hints, f"run `{command} --c {other}` to compare the c modes"]),
    )
    return encode(items), 0


def _paper_result(
    res: PaperManaged, c_mode: str, series: bool, full: bool
) -> list[tuple[str, Any]]:
    fit = res.fit
    alpha, beta = (float(v) for v in fit.coef)
    alpha_se, beta_se = (float(v) for v in fit.robust_se(CHOSEN.se))
    rmse = fit.rmse(CHOSEN.rmse_dof)
    labels = [month_label(int(m)) for m in res.months]
    items: list[tuple[str, Any]] = [
        ("window", f"{labels[0]}..{labels[-1]}"),
        ("N", fit.n),
        (
            "conventions",
            (
                "alpha, its se and RMSE are percent a month x12; Sharpe and appraisal ratio "
                "(alpha / RMSE) are monthly x sqrt12; returns are excess returns; RV is the "
                "sample variance (days - 1) of the previous calendar month's daily returns; se "
                "are heteroskedasticity-robust (HC1); t is estimate / se; RMSE divides by N - 2"
            ),
        ),
        (
            "regression",
            ToonTable(
                ["term", "estimate", "se", "t"],
                [
                    ["alpha", _r(alpha, 4), _r(alpha_se, 4), _r(alpha / alpha_se)],
                    ["beta", _r(beta, 4), _r(beta_se, 4), _r(beta / beta_se)],
                ],
            ),
        ),
        ("R2", _r(fit.r2, 4)),
        ("RMSE", _r(rmse, 4)),
        ("appraisal_ratio", _r(appraisal_ratio(alpha, rmse), 4)),
        ("raw_sharpe", _r(sharpe_ratio(res.raw), 4)),
        ("managed_sharpe", _r(sharpe_ratio(res.managed), 4)),
        ("c", _r(float(res.c[-1]), 6)),
    ]
    if c_mode == "expanding":
        items.append(("c_month", f"{labels[-1]} (c changes every month; the last one is shown)"))
    w = res.weight
    items.append(
        (
            "weights",
            {
                "mean": _r(float(w.mean()), 3),
                "min": _r(float(w.min()), 3),
                "max": _r(float(w.max()), 3),
            },
        )
    )
    if series:
        rows = [
            [label, _r(f), _r(float(c), 6), _r(float(v), 4), _r(m, 4)]
            for label, f, c, v, m in zip(labels, res.raw, res.c, w, res.managed, strict=True)
        ]
        table = ToonTable(["month", "raw_pct", "c", "weight", "managed_pct"], rows)
        items += series_items("series", table, full)
    return items


def _volmanage_rolling(args: argparse.Namespace) -> tuple[str, int]:
    start = month_arg("--start", args.start)
    end = month_arg("--end", args.end)
    if args.window < 2:
        raise AxiError("bad_value", "--window must be at least 2 months", EXIT_USAGE)
    if args.min_months < 2:
        raise AxiError("bad_value", "--min-months must be at least 2", EXIT_USAGE)
    if args.max_leverage is not None and args.max_leverage <= 0:
        raise AxiError("bad_value", "--max-leverage must be positive", EXIT_USAGE)
    info = resolve_dataset(args.dataset)
    if info.is_daily:
        base = info.id.removesuffix("-daily")
        raise AxiError(
            "usage",
            f"--method rolling works on monthly returns; {info.id} is daily",
            EXIT_USAGE,
            help=[f"use {base}, or --method moreira-muir"],
        )
    table = load(info, refresh=args.refresh)
    factor_or_error(info, table, args.factor)
    col = table.factors.index(args.factor)
    res = volmanage(
        table.values[:, col],
        window=args.window,
        scaling=args.scaling,
        max_leverage=args.max_leverage,
        min_months=args.min_months,
    )

    ev = res.evaluated  # boolean mask of months with a managed return
    idx = np.arange(table.n_months) + table.first_month
    mask = ev.copy()
    if start is not None:
        mask &= idx >= start
    if end is not None:
        mask &= idx <= end
    scaling_note = (
        "constant c at month t uses only months before t"
        if args.scaling == "expanding"
        else "constant c uses all months so it looks ahead; for comparison only"
    )
    items = header(table) + [
        ("dataset", info.id),
        ("factor", args.factor),
        ("coverage", coverage(table)),
        ("method", f"w_t = c / var(months t-{args.window}..t-1); managed_t = w_t x raw_t"),
        ("scaling", args.scaling),
        ("scaling_detail", scaling_note),
        ("leverage_cap", args.max_leverage if args.max_leverage is not None else "none"),
    ]
    if not mask.any():
        first_ok = idx[ev][0] if ev.any() else None
        why = (
            f"first managed month is {month_label(int(first_ok))}"
            if first_ok is not None
            else f"needs {args.window} months of history plus {args.min_months} months of calibration"
        )
        items += [
            ("status", "empty"),
            ("message", f"no managed months in the window; {why}"),
            (
                "compare",
                ToonTable(["series", "n", "mean_pct", "vol_pct", "sharpe", "maxdd_pct"], []),
            ),
            ("help", [f"run `ff-axi volmanage {info.id} --factor {args.factor}` without a window"]),
        ]
        return encode(items), 0

    raw = table.values[mask, col]
    managed = res.managed[mask]
    w = res.weight[mask]
    sr, sm = describe(raw), describe(managed)
    first_m, last_m = int(idx[mask][0]), int(idx[mask][-1])
    dw = np.abs(np.diff(w))
    turnover = float(dw.mean()) * 12 if dw.size else float("nan")
    capped = int((res.capped & mask).sum()) if args.max_leverage is not None else None
    items += [
        ("window", f"{month_label(first_m)}..{month_label(last_m)}"),
        ("months", int(mask.sum())),
        (
            "conventions",
            (
                "percent annualized (mean x12 and vol x sqrt12); vol is the sample sd (n-1); "
                "Sharpe is mean / vol, RF is not subtracted; max drawdown is the worst fall from a "
                f"peak of wealth that starts at 1; w_t uses the sample variance of the trailing "
                f"{args.window} months before t; turnover is the mean absolute change of w x12; "
                "raw and managed are compared over the same months"
            ),
        ),
        (
            "compare",
            ToonTable(
                ["series", "n", "mean_pct", "vol_pct", "sharpe", "maxdd_pct"],
                [
                    ["raw", sr.n, _r(sr.mean), _r(sr.vol), _r(sr.sharpe), _r(sr.maxdd)],
                    ["managed", sm.n, _r(sm.mean), _r(sm.vol), _r(sm.sharpe), _r(sm.maxdd)],
                ],
            ),
        ),
        (
            "weights",
            {
                "mean": _r(float(w.mean()), 3),
                "min": _r(float(w.min()), 3),
                "max": _r(float(w.max()), 3),
                "turnover_annual": _r(turnover, 3),
                "capped_months": capped,
            },
        ),
    ]
    if wants_series(args.series, args.full):
        label = [month_label(int(i)) for i in idx[mask]]
        rows = [[label[i], _r(raw[i]), _r(w[i], 3), _r(managed[i])] for i in range(len(label))]
        table = ToonTable(["month", "raw_pct", "weight", "managed_pct"], rows)
        items += series_items("series", table, args.full)
    items.append(
        (
            "help",
            [
                f"run `ff-axi volmanage {info.id} --factor {args.factor} --max-leverage 2` to cap leverage",
                (
                    f"run `ff-axi volmanage {info.id} --factor {args.factor} --series` for monthly "
                    "values (--full when there are more than 100)"
                ),
            ],
        )
    )
    return encode(items), 0


def _figure(args: argparse.Namespace) -> tuple[str, int]:
    clashes = {
        "--table": args.table is not None,
        "--vintage": args.vintage is not None,
        "--vintages": args.vintages is not None,
        "--report": args.report,
        "--report-dir": args.report_dir is not None,
        "--extend": args.extend,
        "--after-paper": args.after_paper,
    }
    for option, given in clashes.items():
        if given:
            raise AxiError("usage", f"--figure cannot be combined with {option}", EXIT_USAGE)
    if args.svg == "":
        raise AxiError("bad_value", "--svg must not be empty", EXIT_USAGE)
    series = wants_series(args.series, args.full)
    return replicate_figure(args.figure, args.svg, series, args.refresh, args.full)


def _cell_view(args: argparse.Namespace) -> View:
    """--full and --fields shape the cell listing; with --figure, --full is the whole series."""
    if args.figure is not None:
        if args.fields is not None:
            raise AxiError(
                "usage",
                "--fields shapes the cell listing and cannot be combined with --figure",
                EXIT_USAGE,
                help=["drop --fields"],
            )
        return View(args.full)
    modes = {
        "--vintages": args.vintages is not None,
        "--extend": args.extend,
        "--report": args.report,
    }
    given = next((flag for flag, on in modes.items() if on), None)
    if given and (args.full or args.fields is not None):
        flag = "--full" if args.full else "--fields"
        raise AxiError(
            "usage",
            f"{flag} shapes the cell listing and cannot be combined with {given}",
            EXIT_USAGE,
            help=[f"drop {flag}"],
        )
    columns = ROW_FIELDS if args.vintage == "current" else CELL_FIELDS
    return parse_view(args.full, args.fields, columns)


def cmd_replicate(args: argparse.Namespace) -> tuple[str, int]:
    view = _cell_view(args)
    if args.figure is not None:
        return _figure(args)
    if args.svg is not None or args.series:
        raise AxiError(
            "usage",
            f"{'--svg' if args.svg is not None else '--series'} needs --figure",
            EXIT_USAGE,
            help=["run `ff-axi replicate moreira-muir --figure 4 --svg figure-4.svg`"],
        )
    if args.vintages is not None:
        clashes = {
            "--vintage": args.vintage is not None,
            "--report": args.report,
            "--report-dir": args.report_dir is not None,
            "--extend": args.extend,
            "--after-paper": args.after_paper,
        }
        for option, given in clashes.items():
            if given:
                raise vintages_error(f"--vintages cannot be combined with {option}")
        if args.table != "I":
            raise vintages_error("--vintages covers Table I Panel A only and needs --table I")
        return table_one_sensitivity(parse_vintages(args.vintages), refresh=args.refresh)
    if args.extend:
        clashes = {
            "--table": args.table is not None,
            "--vintage": args.vintage is not None,
            "--report": args.report,
            "--report-dir": args.report_dir is not None,
        }
        for option, given in clashes.items():
            if given:
                raise AxiError(
                    "usage",
                    f"--extend covers the whole paper on the latest data and cannot be combined "
                    f"with {option}",
                    EXIT_USAGE,
                    help=["run `ff-axi replicate moreira-muir --extend`"],
                )
        return extend(refresh=args.refresh, after_paper=args.after_paper)
    if args.after_paper:
        raise AxiError(
            "usage",
            "--after-paper needs --extend",
            EXIT_USAGE,
            help=["run `ff-axi replicate moreira-muir --extend --after-paper`"],
        )
    if args.report_dir is not None and not args.report:
        raise AxiError("usage", "--report-dir needs --report", EXIT_USAGE)
    if args.report_dir == "":
        raise AxiError("bad_value", "--report-dir must not be empty", EXIT_USAGE)
    if args.report and args.table is not None:
        raise AxiError(
            "usage",
            "--report always covers the whole paper and cannot be combined with --table",
            EXIT_USAGE,
            help=["run `ff-axi replicate moreira-muir --report`"],
        )
    if args.report and args.vintage == "current":
        raise AxiError(
            "usage",
            "--report is tied to the pinned vintage and cannot be combined with --vintage current",
            EXIT_USAGE,
            help=["run `ff-axi replicate moreira-muir --vintage current` without --report"],
        )
    if args.vintage == "current":
        return compare_vintages(args.table, refresh=args.refresh, view=view)
    if args.report:
        return report(args.report_dir, refresh=args.refresh)
    return replicate(args.table, refresh=args.refresh, view=view)


def cmd_verify(args: argparse.Namespace) -> tuple[str, int]:
    def usage(message: str) -> AxiError:
        return AxiError("usage", message, EXIT_USAGE, help=["run `ff-axi verify --help` for usage"])

    if args.list:
        if args.claim is not None:
            raise usage("--list takes no claim id")
        if args.vintage is not None or args.refresh:
            raise usage("--list reads no data, so --vintage and --refresh do not apply")
        return list_claims(args.table, parse_view(args.full, args.fields, LIST_COLUMNS))
    if args.table is not None:
        raise usage("--table needs --list")
    if args.full or args.fields is not None:
        raise usage(f"{'--full' if args.full else '--fields'} needs --list")
    if args.claim is None:
        raise usage("a claim id or --list is required")
    return verify(args.claim, args.vintage or "pinned", args.refresh)


def bin_path(argv0: str) -> str:
    """The command that is running, with the home directory as ~."""
    if os.path.basename(argv0) == "__main__.py":
        return f"{_tilde(sys.executable)} -m ff_axi"
    return _tilde(shutil.which(argv0) or argv0)


def _tilde(path: str) -> str:
    path = os.path.abspath(path)
    home = os.path.expanduser("~")
    return "~" + path[len(home) :] if path.startswith(home + os.sep) else path


def home_text() -> str:
    """No arguments, and --help: who this is and how to use it, from static text with no download."""
    identity = encode([("bin", bin_path(sys.argv[0])), ("description", DESCRIPTION)])
    return f"{identity}\nusage: {USAGE}\n{guide()}"


def cmd_home() -> tuple[str, int]:
    return home_text(), 0


# --------------------------------------------------------------------- main

_COMMANDS = {
    "list": cmd_list,
    "summary": cmd_summary,
    "volmanage": cmd_volmanage,
    "regress": cmd_regress,
    "rolling-beta": cmd_rolling_beta,
    "grs": cmd_grs,
    "spanning": cmd_spanning,
    "voltarget": cmd_voltarget,
    "oos": cmd_oos,
    "replicate": cmd_replicate,
    "verify": cmd_verify,
}


def run(argv: list[str]) -> tuple[str, int]:
    parser = build_parser()
    if not argv:
        return cmd_home()
    args, unknown = parser.parse_known_args(argv)
    if unknown:
        raise unrecognized(parser, args.command, unknown)
    if args.command is not None:
        with using_cache_dir(getattr(args, "cache_dir", None)):
            return _COMMANDS[args.command](args)
    raise AxiError("usage", "a command is required", EXIT_USAGE, help=["run `ff-axi list`"])


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        text, code = run(args)
    except AxiError as err:
        sys.stdout.write(render_error(err) + "\n")
        return err.exit_code
    except KeyboardInterrupt:
        return 130
    except Exception as exc:  # noqa: BLE001 - last-resort structured error
        err = AxiError("internal", f"{type(exc).__name__}: {exc}", EXIT_RUNTIME)
        sys.stdout.write(render_error(err) + "\n")
        return err.exit_code
    sys.stdout.write(text + "\n")
    return code
