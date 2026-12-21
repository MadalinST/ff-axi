"""The commands regress, rolling-beta, grs and spanning. The formulas are in regression.py."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from functools import reduce
from typing import Any

import numpy as np

from .data import DATASETS, RATE_COLUMNS, DatasetInfo, resolve_dataset
from .errors import EXIT_DATA, EXIT_NOT_FOUND, EXIT_USAGE, AxiError
from .frames import Frame, factor_or_error, load_frame, vintage_of
from .frames import rounded as _r
from .moreira_muir import ols
from .regression import (
    FTest,
    check_regressors,
    default_lags,
    grs,
    is_perfect,
    newey_west_se,
    rolling_ols,
    spanning,
)
from .toon import Table as ToonTable
from .toon import encode
from .views import series_items, wants_series

DEFAULT_WINDOW = {"months": 60, "days": 252}
Items = list[tuple[str, Any]]


# ------------------------------------------------------------------ inputs


@dataclass(frozen=True)
class Ref:
    """A factor named on the command line: `HML`, or `ff5:HML` with its dataset."""

    flag: str
    name: str
    dataset: str | None = None


def _ref(flag: str, text: str) -> Ref:
    dataset, _, name = text.strip().rpartition(":")
    if name.strip() == "" or (":" in text and dataset.strip() == ""):
        raise AxiError("bad_value", f"{flag} has an empty factor name: {text!r}", EXIT_USAGE)
    return Ref(flag, name.strip(), dataset.strip() or None)


def _names(flag: str, text: str) -> tuple[Ref, ...]:
    refs = tuple(_ref(flag, n) for n in text.split(","))
    twice = sorted({r.name for r in refs if [x.name for x in refs].count(r.name) > 1})
    if twice:
        raise AxiError("bad_value", f"{flag} repeats {', '.join(twice)}", EXIT_USAGE)
    return refs


def _bare(refs: tuple[Ref, ...]) -> tuple[str, ...]:
    return tuple(r.name for r in refs)


def _disjoint(left: tuple[Ref, ...], right: tuple[Ref, ...]) -> None:
    both = [r.name for r in left if r.name in _bare(right)]
    if both:
        raise AxiError(
            "bad_value",
            f"{', '.join(both)} is in both {left[0].flag} and {right[0].flag}",
            EXIT_USAGE,
            help=["a factor cannot explain itself; name it on one side only"],
        )


def _dataset_of(primary: DatasetInfo | None, ref: Ref) -> DatasetInfo:
    """The dataset a factor comes from: the one named, else the command's, else the only other
    dataset of the same region and frequency that has a factor of this name."""
    if ref.dataset is not None:
        return resolve_dataset(ref.dataset)
    if primary is None:
        raise AxiError(
            "usage",
            f"{ref.flag} {ref.name!r} has no dataset",
            EXIT_USAGE,
            help=["name a dataset before the options, or write every factor as dataset:factor"],
        )
    if ref.name in primary.factors:
        return primary
    others = [
        d
        for d in DATASETS.values()
        if d.id != primary.id
        and (d.frequency, d.region) == (primary.frequency, primary.region)
        and ref.name in d.factors
        and ref.name not in RATE_COLUMNS
    ]
    if len(others) > 1:
        ids = [f"{d.id}:{ref.name}" for d in others]
        raise AxiError(
            "ambiguous_factor",
            f"{ref.flag} {ref.name} is not in {primary.id} and is in {len(others)} other datasets",
            EXIT_USAGE,
            help=[f"write it as {' or '.join(ids)}"],
            valid=ids,
        )
    return others[0] if others else primary


@dataclass(frozen=True)
class _Input:
    info: DatasetInfo
    frame: Frame
    factors: tuple[str, ...]  # the ones taken from this dataset


@dataclass(frozen=True)
class _Sample:
    inputs: tuple[_Input, ...]
    frame: Frame  # the rows of the sample; its values are the columns asked for
    left: np.ndarray
    right: np.ndarray
    rf: np.ndarray | None
    dataset: str  # as the user wrote it, or empty: for the next-step commands

    @property
    def n(self) -> int:
        return self.left.shape[0]

    @property
    def coverage(self) -> str:
        return self.frame.coverage

    @property
    def name(self) -> str:
        return "+".join(i.info.id for i in self.inputs)

    @property
    def ds(self) -> str:
        """The dataset argument of a next-step command: a space and the id, or nothing."""
        return f" {self.dataset}" if self.dataset else ""

    def items(self) -> Items:
        tables = [i.frame.table for i in self.inputs]
        vintages = list(dict.fromkeys(str(vintage_of(t)) for t in tables))
        sources = list(dict.fromkeys(t.source for t in tables))
        head: Items = [
            ("vintage", vintage_of(tables[0]) if len(vintages) == 1 else "/".join(vintages)),
            ("source", "/".join(sources)),
            ("dataset", self.name),
        ]
        if len(self.inputs) > 1:
            rows = [
                [
                    *(i.info.id, "/".join(i.factors), vintage_of(i.frame.table)),
                    *(i.frame.table.source, i.frame.coverage),
                ]
                for i in self.inputs
            ]
            head.append(
                ("inputs", ToonTable(["dataset", "factors", "vintage", "source", "range"], rows))
            )
            if len(vintages) > 1:
                head.append(
                    (
                        "vintages_note",
                        "the files are from different releases; --refresh brings all to the latest",
                    )
                )
        return head + [
            ("coverage", self.coverage),
            ("window", self.frame.window),
            ("N", self.n),
        ]


def _same_frequency(used: list[DatasetInfo]) -> None:
    daily = next((d for d in used if d.is_daily), None)
    monthly = next((d for d in used if not d.is_daily), None)
    if daily and monthly:
        raise AxiError(
            "mixed_frequency",
            f"{monthly.id} is monthly and {daily.id} is daily; one command needs one",
            EXIT_USAGE,
            help=[f"use {monthly.id}-daily or {daily.id.removesuffix('-daily')}"],
        )


def _risk_free_home(used: list[DatasetInfo], command: str) -> DatasetInfo:
    """The first dataset in use that has RF, for the commands that add it back."""
    for info in used:
        if "RF" in info.factors:
            return info
    what = f"dataset {used[0].id}" if len(used) == 1 else f"none of {', '.join(d.id for d in used)}"
    raise AxiError(
        "no_risk_free",
        f"{what} has no RF column, which {command} needs",
        EXIT_NOT_FOUND,
        help=["use a dataset with RF, for example ff3 or ff5"],
    )


def _sample(
    args: argparse.Namespace,
    left: tuple[Ref, ...],
    right: tuple[Ref, ...],
    with_rf: bool = False,
) -> _Sample:
    """The named columns over the window, without leading and trailing missing rows.

    Factors of different datasets are merged by month (or day): the sample is the dates that every
    file has.
    """
    primary = resolve_dataset(args.dataset) if args.dataset else None
    refs = [*left, *right]
    homes = [_dataset_of(primary, r) for r in refs]
    named = [h.id for h in homes]
    used_ids = list(
        dict.fromkeys([primary.id, *named] if primary and primary.id in named else named)
    )
    used = [DATASETS[i] for i in used_ids]
    _same_frequency(used)
    rf_home = _risk_free_home(used, args.command) if with_rf else None
    frames = {d.id: load_frame(d, args.start, args.end, args.refresh) for d in used}
    for ref, home in zip(refs, homes, strict=True):
        try:
            factor_or_error(home, frames[home.id].table, ref.name)
        except AxiError as e:
            if e.code == "unknown_factor":
                e.help.append("a factor of another dataset is named dataset:factor, as in mom:Mom")
            raise
    coverage, dates = _merge(args, frames)
    columns = [_column(frames[h.id], r.name, dates) for r, h in zip(refs, homes, strict=True)]
    if rf_home is not None:
        columns.append(_column(frames[rf_home.id], "RF", dates))
    values = np.column_stack(columns)
    frame = replace(frames[used_ids[0]], values=values, dates=dates, coverage=coverage)
    missing = np.isnan(values).any(axis=1)
    whole = np.flatnonzero(~missing)
    first, last = (int(whole[0]), int(whole[-1]) + 1) if whole.size else (0, 0)
    if missing[first:last].any():
        row = first + int(np.flatnonzero(missing[first:last])[0])
        raise AxiError(
            "missing_data",
            f"a return is missing in {frame.label(row)}, inside the sample",
            EXIT_DATA,
            help=["use a --start/--end window without the gap"],
        )
    frame = replace(frame, values=values[first:last], dates=dates[first:last])
    taken = [tuple(r.name for r, h in zip(refs, homes, strict=True) if h.id == d.id) for d in used]
    inputs = tuple(_Input(d, frames[d.id], names) for d, names in zip(used, taken, strict=True))
    i, j = len(left), len(left) + len(right)
    rf = frame.values[:, j] if with_rf else None
    return _Sample(inputs, frame, frame.values[:, :i], frame.values[:, i:j], rf, args.dataset or "")


def _merge(args: argparse.Namespace, frames: dict[str, Frame]) -> tuple[str, np.ndarray]:
    """The coverage of the files in common, and the dates every file has inside the window."""
    dates = reduce(np.intersect1d, [f.dates for f in frames.values()])
    if len(frames) == 1:
        return next(iter(frames.values())).coverage, dates
    if dates.size == 0 and all(f.dates.size for f in frames.values()):
        unit = next(iter(frames.values())).unit[:-1]
        windowed = args.start or args.end
        window = f" in the window {args.start or 'start'}..{args.end or 'end'}" if windowed else ""
        covers = "; ".join(f"{i} covers {f.coverage}" for i, f in frames.items())
        raise AxiError(
            "no_overlap",
            f"{', '.join(frames)} have no {unit} in common{window}: {covers}",
            EXIT_DATA,
            help=["run `ff-axi list` for the date ranges, or take the factors from other datasets"],
        )
    spans = [f.coverage.split("..") for f in frames.values()]
    return f"{max(s[0] for s in spans)}..{min(s[1] for s in spans)}", dates


def _column(frame: Frame, name: str, dates: np.ndarray) -> np.ndarray:
    return frame.values[np.searchsorted(frame.dates, dates), frame.table.factors.index(name)]


def _need(s: _Sample, minimum: int, why: str) -> None:
    if s.n < minimum:
        raise AxiError(
            "insufficient_data",
            f"{why} needs at least {minimum} {s.frame.unit}; the sample has {s.n}",
            EXIT_DATA,
            help=[f"use a wider window; {s.name} covers {s.coverage}"],
        )


def _check_perfect(perfect: bool, what: str) -> None:
    if perfect:
        raise AxiError(
            "collinear",
            f"the regressors explain {what} exactly, so there is no residual risk",
            EXIT_DATA,
            help=["use other regressors or another window"],
        )


def _p(x: float) -> float:
    """Four significant digits, so a small p-value is not printed as zero."""
    return float(f"{x:.4g}")


# ---------------------------------------------------------------- commands


def cmd_regress(args: argparse.Namespace) -> tuple[str, int]:
    yr, xr = (_ref("--y", args.y),), _names("--x", args.x)
    _disjoint(yr, xr)
    y_name, xs = yr[0].name, _bare(xr)
    if args.nw_lags is not None and args.nw_lags < 0:
        raise AxiError("bad_value", "--nw-lags must be 0 or more", EXIT_USAGE)
    s = _sample(args, yr, xr)
    _need(s, len(xs) + 2, "the regression")
    lags = default_lags(s.n) if args.nw_lags is None else args.nw_lags
    if lags >= s.n:
        raise AxiError(
            "bad_value", f"--nw-lags must be below the {s.n} {s.frame.unit} used", EXIT_USAGE
        )
    y, periods = s.left[:, 0], s.frame.periods
    check_regressors((y_name,), y)
    check_regressors(xs, s.right)
    fit = ols(y, *s.right.T)
    _check_perfect(is_perfect(fit), y_name)
    white, nw = fit.se_hc1, newey_west_se(y, s.right, fit.coef, lags)
    scale = np.array([periods, *[1] * len(xs)])
    rows = [
        [
            *(name, _r(b * k, 4), _r(w * k, 4), _r(b / w), _r(h * k, 4), _r(b / h)),
        ]
        for name, b, w, h, k in zip(
            ("alpha", *xs), fit.coef.tolist(), white.tolist(), nw.tolist(), scale, strict=True
        )
    ]
    vol = fit.rmse() * np.sqrt(periods)
    rule = "floor(4 (N / 100)^(2/9))"
    items = s.items() + [
        ("y", y_name),
        ("x", ",".join(xs)),
        ("nw_lags", lags),
        (
            "nw_lags_rule",
            f"default, {rule}" if args.nw_lags is None else f"chosen; the default is {rule}",
        ),
        (
            "conventions",
            (
                f"percent; alpha and its se are per {s.frame.unit[:-1]} x{periods}; residual vol is "
                f"sqrt(SSR / (N - K - 1)) x sqrt{periods}; White is HC1; Newey-West uses Bartlett "
                "weights 1 - l / (L + 1); both variances are multiplied by N / (N - K - 1), so lag 0 "
                "equals White; RF is not subtracted (excess or long-short returns)"
            ),
        ),
        (
            "regression",
            ToonTable(["term", "estimate", "white_se", "white_t", "nw_se", "nw_t"], rows),
        ),
        ("R2", _r(fit.r2, 4)),
        ("residual_vol_pct", _r(vol, 4)),
        ("appraisal_ratio", _r(float(fit.coef[0]) * periods / vol, 4)),
        (
            "help",
            [
                f"run `ff-axi rolling-beta{s.ds} --y {args.y} --x {args.x}` to see if the betas are stable",
                f"run `ff-axi grs{s.ds} --test {args.y} --factors {args.x}` for the exact test of alpha",
            ],
        ),
    ]
    return encode(items), 0


def cmd_rolling_beta(args: argparse.Namespace) -> tuple[str, int]:
    yr, xr = (_ref("--y", args.y),), _names("--x", args.x)
    _disjoint(yr, xr)
    y_name, xs = yr[0].name, _bare(xr)
    least = len(xs) + 2
    if args.window is not None and args.window < least:
        raise AxiError(
            "bad_value",
            f"--window must be at least {least} with {len(xs)} regressors, got {args.window}",
            EXIT_USAGE,
        )
    s = _sample(args, yr, xr)
    unit, periods = s.frame.unit, s.frame.periods
    window = args.window or DEFAULT_WINDOW[unit]
    _need(s, max(window, least), f"a {window}-{unit[:-1]} window")
    path = rolling_ols(s.left[:, 0], s.right, window, (y_name, *xs))
    coef = path.coef * np.array([periods, *[1] * len(xs)])
    terms = ["alpha", *xs]
    labels = [s.frame.label(int(e)) for e in path.ends]
    rows = [
        [
            t,
            *(_r(float(v), 4) for v in (c[0], c[-1], c.mean(), c.min())),
            labels[int(c.argmin())],
            _r(float(c.max()), 4),
            labels[int(c.argmax())],
        ]
        for t, c in zip(terms, coef.T, strict=True)
    ]
    first, last = labels[0], labels[-1]
    items = s.items() + [
        ("y", y_name),
        ("x", ",".join(xs)),
        ("rolling_window", f"{window} {unit}"),
        ("windows", path.ends.size),
        ("window_ends", f"{first}..{last}"),
        (
            "detail",
            (
                f"each row of data uses the {window} {unit} up to and including its label; "
                "--start is the first one used, earlier data is not"
            ),
        ),
        (
            "conventions",
            (
                f"percent; OLS with an intercept on each trailing window; alpha is the intercept, "
                f"per {unit[:-1]} x{periods}; betas are not scaled; no standard errors are computed; "
                "min_end and max_end are the window_end of the minimum and maximum, the first one "
                "if two are equal"
            ),
        ),
        (
            "paths",
            ToonTable(["term", "first", "last", "mean", "min", "min_end", "max", "max_end"], rows),
        ),
    ]
    if wants_series(args.series, args.full):
        series = [
            [label, *(_r(v, 4) for v in c)] for label, c in zip(labels, coef.tolist(), strict=True)
        ]
        items += series_items("series", ToonTable(["window_end", *terms], series), args.full)
    else:
        command = f"ff-axi rolling-beta{s.ds} --y {args.y} --x {args.x} --window {window}"
        items.append(
            (
                "help",
                [
                    f"run `{command} --series` for every window (--full when there are more than 100)"
                ],
            )
        )
    return encode(items), 0


def _two_sets(args: argparse.Namespace) -> tuple[tuple[Ref, ...], tuple[Ref, ...]]:
    test, factors = _names("--test", args.test), _names("--factors", args.factors)
    _disjoint(test, factors)
    return test, factors


def _test_row(name: str, hypothesis: str, t: FTest) -> list[Any]:
    return [name, hypothesis, _r(t.f, 4), t.df1, t.df2, _p(t.p)]


_P_NOTE = "a p_value of 0 is below 1e-300"
_TEST_COLUMNS = ["test", "null_hypothesis", "F", "df1", "df2", "p_value"]


def cmd_grs(args: argparse.Namespace) -> tuple[str, int]:
    test_refs, factor_refs = _two_sets(args)
    s = _sample(args, test_refs, factor_refs)
    test, factors = _bare(test_refs), _bare(factor_refs)
    _need(s, len(test) + len(factors) + 1, "the GRS test")
    check_regressors(factors, s.right)
    result = grs(s.left, s.right)
    rows = []
    for name, y in zip(test, s.left.T, strict=True):
        fit = ols(y, *s.right.T)
        a, se = float(fit.coef[0]), float(fit.se_hc1[0])
        rows.append([name, _r(a * s.frame.periods, 4), _r(a / se), _r(fit.r2, 4)])
    items = s.items() + [
        ("test_assets", ",".join(test)),
        ("factors", ",".join(factors)),
        (
            "method",
            (
                "Gibbons, Ross and Shanken (1989): F = (T-N-K)/N x a'S^-1 a / (1 + m'W^-1 m), "
                "S and W divided by T; exact if the residuals are normal and iid"
            ),
        ),
        (
            "grs",
            ToonTable(_TEST_COLUMNS, [_test_row("GRS", "all alphas are zero", result)]),
        ),
        (
            "alphas",
            ToonTable(["asset", "alpha_pct", "white_t", "R2"], rows),
        ),
        (
            "conventions",
            (
                f"alpha is percent per {s.frame.unit[:-1]} x{s.frame.periods}; t is White (HC1, "
                f"variance x N / (N - K - 1)); S and W are divided by T; {_P_NOTE}"
            ),
        ),
        (
            "help",
            [
                f"run `ff-axi spanning{s.ds} --test {args.test} --factors {args.factors}` to test spanning"
            ],
        ),
    ]
    return encode(items), 0


def cmd_spanning(args: argparse.Namespace) -> tuple[str, int]:
    test_refs, factor_refs = _two_sets(args)
    s = _sample(args, test_refs, factor_refs, with_rf=True)
    test, factors = _bare(test_refs), _bare(factor_refs)
    _need(s, len(test) + len(factors) + 1, "the spanning test")
    check_regressors(factors, s.right)
    rf = s.rf[:, None]
    bench, assets = s.right + rf, s.left + rf
    check_regressors(factors, bench)
    r = spanning(assets, bench)
    form = (
        "exact F for one test asset, (1/U - 1) (T-K-1)/2"
        if len(test) == 1
        else "Wilks form for two or more test assets, (1/sqrt(U) - 1) (T-K-N)/N"
    )
    items = s.items() + [
        ("test_assets", ",".join(test)),
        ("benchmark", ",".join(factors)),
        (
            "returns",
            (
                "RF is added to every factor, because the factors are excess or zero-cost returns "
                f"and the test needs fully invested ones; the columns are {'/'.join(RATE_COLUMNS)} "
                "plus the factor"
            ),
        ),
        (
            "method",
            (
                f"Huberman and Kandel (1987) joint test, {form}; step-down tests of Kan and Zhou "
                "(2012); exact if the residuals are normal and iid"
            ),
        ),
        (
            "tests",
            ToonTable(
                _TEST_COLUMNS,
                [
                    _test_row("joint", "alpha = 0 and betas sum to 1", r.joint),
                    _test_row("step_down_F1", "alpha = 0", r.alpha),
                    _test_row("step_down_F2", "betas sum to 1 given alpha = 0", r.beta),
                ],
            ),
        ),
        (
            "assets",
            ToonTable(
                ["asset", "alpha_pct", "beta_sum"],
                [
                    [n, _r(float(a) * s.frame.periods, 4), _r(float(b), 4)]
                    for n, a, b in zip(test, r.intercepts, r.beta_sums, strict=True)
                ],
            ),
        ),
        (
            "conventions",
            (
                f"alpha is percent per {s.frame.unit[:-1]} x{s.frame.periods}, from returns that "
                "include RF, so it differs from the alpha of regress and grs; p-values assume "
                f"normal, independent residuals; {_P_NOTE}"
            ),
        ),
        (
            "help",
            [
                f"run `ff-axi grs{s.ds} --test {args.test} --factors {args.factors}` for the test with a riskless asset"
            ],
        ),
    ]
    return encode(items), 0
