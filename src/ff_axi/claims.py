"""The claims layer: one checkable claim per published cell, and `ff-axi verify`.

`targets.csv` is the single source of truth for the published numbers. `claims.json` is
generated from it, adding what a cell means, its sample and the input files it needs.
Nothing is computed here: values come from `replicate.compute` and `vintages.current_run`.
"""

from __future__ import annotations

import difflib
import json
from importlib import resources
from pathlib import Path
from typing import Any

from .data import CurrentFile
from .errors import EXIT_DATA, EXIT_MISMATCH, EXIT_NOT_FOUND, EXIT_VINTAGE, AxiError
from .moreira_muir import FACTORS
from .mve import PORTFOLIOS
from .pinned import PinnedFile
from .replicate import (
    CLAIM_PREFIX,
    FAIL,
    PAPER,
    PASS,
    REASONS,
    SOURCE,
    TABLES,
    Cell,
    Target,
    claim_id,
    compare,
    compute,
    not_computed,
    number,
    pins_for_tables,
    read_targets,
)
from .toon import Table as ToonTable
from .toon import encode
from .views import PREVIEW_OVER, PREVIEW_ROWS, SHORT, View, select
from .vintages import CURRENT_SOURCE, current_run

PREFIX = CLAIM_PREFIX
EXACT = "exact: the reproduced value rounded to the printed decimals equals the published value"
NOT_AVAILABLE = "not available"
ID_SCHEME = (
    f"{PREFIX}-<table>[-<panel>]-<column>-<statistic>; a table without panels has no panel "
    "part, a space becomes _, a dot stays; ids are case-sensitive"
)

OUTCOMES = {"pass": 0, "fail": EXIT_MISMATCH, "vintage differs": EXIT_VINTAGE}
NOT_REPLICABLE = "not replicable"

Role = tuple[str, str]  # (file family, "daily" or "monthly")


# ------------------------------------------------------------ required inputs


def _both(*families: str) -> tuple[Role, ...]:
    return tuple((f, freq) for f in families for freq in ("daily", "monthly"))


def required_roles(t: Target) -> tuple[Role, ...]:
    """The files that enter this cell: fewer than its table reads. Empty if not computable."""
    if not_computed(t):
        return ()
    if t.table in ("IV", "V"):
        return _both("ff3")
    if t.table in ("II", "VI"):
        return _both(*dict.fromkeys(f for f, _ in PORTFOLIOS[t.column]))
    family = FACTORS[t.column][0]
    if t.table == "VII":
        # The component needs the daily files of Mkt, SMB, HML and Mom, the factor its returns.
        return (("ff3", "daily"), ("mom", "daily"), (family, "monthly"))
    controls = (("ff3", "monthly"),) if t.table == "I" and t.panel == "B" else ()
    return tuple(dict.fromkeys(_both(family) + controls))


def _pick(pins: dict[str, tuple[PinnedFile, PinnedFile]], role: Role) -> PinnedFile:
    family, frequency = role
    return pins[family][0 if frequency == "daily" else 1]


# --------------------------------------------------------------- definitions

ANNUAL = "percent a year (monthly x 12)"
HC = (
    "heteroskedasticity-robust standard error (the paper does not print the variant; "
    "HC1 here) of the "
)
_STATISTIC = {
    "N": "number of monthly observations in the regression",
    "R2": "R-squared of the regression, a fraction (the paper does not say adjusted or not)",
    "RMSE": f"root mean squared error of the regression residuals, {ANNUAL}, not x sqrt(12)",
    "alpha": f"intercept of the regression, {ANNUAL}",
    "beta": "slope on the unmanaged series",
    "beta0": "slope on the unmanaged factor outside recessions",
    "beta1_rec": "change of the slope on the unmanaged factor in NBER recession months",
    "sharpe": "annualized Sharpe ratio of the strategy (monthly x sqrt(12))",
    "original_sharpe": "annualized Sharpe ratio of the unmanaged portfolio (monthly x sqrt(12))",
    "managed_sharpe": "annualized Sharpe ratio of the managed portfolio (monthly x sqrt(12))",
    "appraisal_ratio": "annualized appraisal ratio, alpha / RMSE (monthly x sqrt(12))",
    "abs_dw": "mean absolute monthly change in the weight |dw|, in units of the weight",
    "mean_return_pct": f"mean return E[R] of the strategy, {ANNUAL}",
    "alpha_pct": f"alpha before trading costs, {ANNUAL}",
    "breakeven_bps": "trading cost that brings alpha to zero, basis points per unit of |dw|",
    **{f"alpha_{k}bps": f"alpha after trading costs of {k} bps, {ANNUAL}" for k in (1, 10, 14)},
    **{
        f"w_p{k}": f"percentile {k} of the monthly weight, as a multiple of wealth"
        for k in (50, 75, 90, 99)
    },
}
_STRATEGY = {
    "realized_variance": "weight c / RV of the previous month",
    "realized_vol": "weight c / realized volatility of the previous month",
    "expected_variance": "weight c / expected variance, from an AR(1) on log variance in print",
    "no_leverage": "weight c / RV of the previous month, capped at 1",
    "leverage_1.5": "weight c / RV of the previous month, capped at 1.5",
    "buy_and_hold": "held without timing",
    "vol_timing": "weight c / RV of the previous month",
    "calls": "volatility timing with leverage from in-the-money S&P 500 calls",
    "calls_puts": "volatility timing with leverage from S&P 500 calls bought and puts sold",
}


def _context(t: Target) -> str:
    """The regression or strategy behind the statistic."""
    c = t.column
    managed = f"{c} scaled by c / its realized variance of the previous month"
    if t.table == "I":
        extra = ""
        if t.panel == "B":
            own = FACTORS.get(c, ("",))[0] == "ff3"
            extra = f" and the {'other two' if own else 'three'} factors of the Fama-French three-factor model"
        return f"{managed}, regressed on unmanaged {c}{extra}"
    if t.table == "II":
        part = f", months of the {t.panel[2:]} subsample only" if t.panel != "A" else ""
        return (
            f"mean-variance efficient portfolio of {c}, scaled by c / its realized variance of "
            f"the previous month, regressed on the unmanaged portfolio{part}"
        )
    if t.table == "III":
        return f"{managed}, regressed on {c}, a recession dummy and their product"
    if t.table in ("IV", "V"):
        regression = t.statistic.startswith(("alpha", "beta", "appraisal", "breakeven"))
        tail = "; the regression is on the unmanaged market" if regression else ""
        return f"market factor, {_STRATEGY[c]}{tail}"
    if t.table == "VI":
        if c == "BAB":
            return f"{managed}, regressed on unmanaged BAB"
        return (
            f"managed efficient portfolio of {c} from Table II, regressed on the unmanaged "
            "portfolio and a risk parity portfolio of the same factors"
            + (" (the same series here, so the reproduction leaves it out)" if c == "Mkt" else "")
        )
    return (
        f"{c} scaled by c / the first principal component of the factors' realized variances "
        f"of the previous month, regressed on unmanaged {c}"
    )


def definition(t: Target) -> str:
    base = t.statistic.removesuffix("_se")
    what = _STATISTIC[base]
    if base != t.statistic:
        what = HC + what
    return f"{what}; {_context(t)}"


# -------------------------------------------------------------------- sample

# Printed N -> the only months the files allow for it (METHOD.md). The paper prints no months.
_MONTHS = {
    1065: ("1926-08", "2015-04"),
    1061: ("1926-12", "2015-04"),
    1060: ("1927-01", "2015-04"),
    622: ("1963-07", "2015-04"),
    621: ("1963-08", "2015-04"),
}
_PERIOD = {
    **dict.fromkeys(("Mkt", "SMB", "HML", "Mom"), "1926 to 2015"),
    **dict.fromkeys(("RMW", "CMA"), "1963 to 2015"),
    **dict.fromkeys(("ROE", "IA"), "1967 to 2015"),
    "FX": "1983 to 2015",
    "BAB": "1929 to 2012",
}


def sample(t: Target, printed_n: dict[tuple[str, str], int]) -> dict[str, Any]:
    """The paper's sample of this column. What the paper does not print is null, with a note."""
    n = printed_n.get((t.table, t.column))
    first, last = _MONTHS.get(n, (None, None))
    period = None
    notes = []
    if t.table == "I":
        period = f"{_PERIOD[t.column]} (Table I note, p. 1619)"
        if t.panel == "B":
            notes.append("N is printed in Panel A only")
    elif t.table == "II" and t.panel != "A":
        period, n, first, last = f"{t.panel[2:]} (row label, p. 1622)", None, None, None
        notes.append(
            "the paper prints neither N nor the months; the reproduction breaks after 1954-12 "
            "and 1984-12, see METHOD.md"
        )
    elif t.table == "V" and t.panel != "A":
        period, first, last = "April 1986 to January 2012 (Table V note)", "1986-04", "2012-01"
        notes.append("N is not printed")
    elif t.table in ("IV", "V"):
        first, last = _MONTHS[1065]
        notes.append(
            "the paper prints no sample for this table; the months are those of the market column "
            "of Table I, whose N is 1065"
        )
        if t.column == "expected_variance":
            notes.append("the reproduction starts in 1926-10, after the lags of its forecast")
    else:
        notes.append("the paper prints N but no years for this column in this table")
    if n is not None and first:
        notes.append("the months are not printed; they are inferred from N and the data files")
    elif n is not None:
        notes.append("the months are not printed and not established")
    return {
        "printed_period": period,
        "printed_n": n,
        "first_month": first,
        "last_month": last,
        "note": "; ".join(notes),
    }


# --------------------------------------------------------------- claims file


def _required_vintage(t: Target, pins: dict[str, tuple[PinnedFile, PinnedFile]]) -> dict[str, Any]:
    skipped = not_computed(t)
    if skipped:
        return {"status": NOT_AVAILABLE, "detail": REASONS[skipped[1]], "inputs": []}
    files = [_pick(pins, role) for role in required_roles(t)]
    return {
        "status": "pinned",
        "inputs": [{"id": p.id, "release": p.vintage, "sha256": p.sha256} for p in files],
    }


def build_claims() -> dict[str, Any]:
    """The content of claims.json, from targets.csv and the pins in the code."""
    targets = read_targets()
    printed_n = {(t.table, t.column): int(t.published) for t in targets if t.statistic == "N"}
    pins = pins_for_tables(tuple(dict.fromkeys(t.table for t in targets)))
    return {
        "paper": PAPER,
        "generated_from": "targets.csv, by replication/moreira-muir/update_claims.py; do not edit",
        "id_scheme": ID_SCHEME,
        "claims": [
            {
                "id": claim_id(t),
                "value": str(t.published),
                "decimals": t.decimals,
                "table": t.table,
                "panel": t.panel,
                "page": t.page,
                "column": t.column,
                "statistic": t.statistic,
                "definition": definition(t),
                "sample": sample(t, printed_n),
                "tolerance": EXACT,
                "required_vintage": _required_vintage(t, pins),
            }
            for t in targets
        ],
    }


def render_claims() -> str:
    return json.dumps(build_claims(), indent=1) + "\n"


def claims_path() -> Path:
    """The repository copy, or the copy shipped inside an installed wheel."""
    repo = Path(__file__).resolve().parents[2] / "replication" / "moreira-muir" / "claims.json"
    if repo.is_file():
        return repo
    return Path(str(resources.files("ff_axi") / "moreira_muir_claims.json"))


_TARGET_FIELDS = ("value", "decimals", "table", "panel", "page", "column", "statistic")


def load_claims() -> list[tuple[dict[str, Any], Target]]:
    """Every claim with its target. A claim that departs from targets.csv is an error."""
    path, targets = claims_path(), read_targets()
    try:
        claims = json.loads(path.read_text("utf-8"))["claims"]
        found = [(c["id"], *(c[k] for k in _TARGET_FIELDS)) for c in claims]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise AxiError("claims_unreadable", f"cannot read {path}: {exc}", EXIT_DATA) from exc
    expected = [
        (claim_id(t), str(t.published), t.decimals, t.table, t.panel, t.page, t.column, t.statistic)
        for t in targets
    ]
    if found != expected:
        raise AxiError(
            "claims_stale",
            f"{path} does not agree with targets.csv, the source of truth",
            EXIT_DATA,
            help=["run `uv run python replication/moreira-muir/update_claims.py`"],
        )
    return list(zip(claims, targets, strict=True))


# ------------------------------------------------------------------ commands


def _release(releases: list[str]) -> str | int:
    """One release as a number, several joined in order, none as 'not available'."""
    unique = list(dict.fromkeys(releases))
    if len(unique) == 1 and unique[0].isdigit():
        return int(unique[0])
    return ",".join(unique) or NOT_AVAILABLE


LIST_COLUMNS = [
    *("id", "table", "panel", "page", "column", "statistic", "value", "decimals"),
    *("required_vintage", "required_inputs"),
]
SHORT_CLAIMS = ["id", "value", "page"]


def list_claims(table: str | None = None, view: View = SHORT) -> tuple[str, int]:
    """Every claim, without reading or downloading any data."""
    rows, releases = [], []
    for c, t in load_claims():
        if table not in (None, t.table):
            continue
        inputs = c["required_vintage"]["inputs"]
        releases += [i["release"] for i in inputs]
        rows.append(
            [
                *(c["id"], t.table, t.panel, t.page, t.column, t.statistic, number(t.published)),
                t.decimals,
                _release([i["release"] for i in inputs]),
                " ".join(i["id"] for i in inputs) or None,
            ]
        )
    claims = ToonTable(LIST_COLUMNS, rows)
    items: list[tuple[str, Any]] = [
        ("vintage", _release(releases)),
        ("source", SOURCE),
        ("paper", PAPER),
        ("count", len(rows)),
        ("id_scheme", ID_SCHEME),
    ]
    hints = ["run `ff-axi verify <id>` to check one claim"]
    if view.full:
        items.append(("claims", claims))
    else:
        if table is None:
            tables = [r[1] for r in rows]
            items.append(
                (
                    "by_table",
                    ToonTable(["table", "claims"], [[t, tables.count(t)] for t in TABLES]),
                )
            )
        if len(rows) > PREVIEW_OVER:
            items.append(("claims_shown", f"{PREVIEW_ROWS} of {len(rows)}; the first of all"))
            claims = ToonTable(LIST_COLUMNS, rows[:PREVIEW_ROWS])
            hints.append("run `ff-axi verify --list --table I` for every id of one table, I to VII")
        items.append(("claims", select(claims, SHORT_CLAIMS, view)))
        scope = f" --table {table}" if table else ""
        hints.append(f"run `ff-axi verify --list{scope} --full` for every claim and field")
    items.append(("help", hints))
    return encode(items), 0


def _find(id: str) -> tuple[dict[str, Any], Target]:
    claims = {c["id"]: (c, t) for c, t in load_claims()}
    if id not in claims:
        near = difflib.get_close_matches(id, claims, n=3)
        raise AxiError(
            "unknown_claim",
            f"no claim {id!r}",
            EXIT_NOT_FOUND,
            help=[
                "run `ff-axi verify --list` for all ids",
                *(f"similar: {n}" for n in near),
            ],
        )
    return claims[id]


def _evaluate(
    t: Target, vintage: str, refresh: bool
) -> tuple[Cell, list[PinnedFile | CurrentFile]]:
    """The claim's cell and the files that entered it, from a run of its table alone."""
    if not_computed(t):
        return compare([t], {})[0], []
    r = compute(t.table, refresh)
    used: list[PinnedFile | CurrentFile] = [_pick(r.pins, role) for role in required_roles(t)]
    if vintage == "pinned":
        return next(c for c in r.cells if c.target == t), used
    run, files = current_run(r, refresh)
    current = {f.id: f for f in files}
    used = [current[f"{fam}-daily" if freq == "daily" else fam] for fam, freq in required_roles(t)]
    return compare([t], run.values)[0], used


DIFFERS = (
    "the inputs used are not the required ones, so this neither confirms nor refutes the claim; "
    "reproduced and diff are from the inputs used"
)


def _outcome(
    cell: Cell, required: list[str], used: list[PinnedFile | CurrentFile]
) -> tuple[str, int, str | None, str | None]:
    """(outcome, exit code, reason code, detail). Only file hashes decide 'vintage differs'."""
    if cell.status not in (PASS, FAIL):
        return NOT_REPLICABLE, EXIT_MISMATCH, cell.reason, REASONS[cell.reason]
    if [f.sha256 for f in used] != required:
        return "vintage differs", EXIT_VINTAGE, "inputs_differ", DIFFERS
    outcome = cell.status.lower()
    return outcome, OUTCOMES[outcome], cell.reason, REASONS[cell.reason] if cell.reason else None


def verify(id: str, vintage: str = "pinned", refresh: bool = False) -> tuple[str, int]:
    """Check one claim. The exit code follows the outcome."""
    claim, t = _find(id)
    cell, used = _evaluate(t, vintage, refresh)
    required = claim["required_vintage"]["inputs"]
    outcome, code, reason, detail = _outcome(cell, [i["sha256"] for i in required], used)

    sources = []
    if any(isinstance(f, CurrentFile) for f in used):
        sources.append(CURRENT_SOURCE)
    if any(isinstance(f, PinnedFile) for f in used):
        sources.append(SOURCE)
    other = "pinned" if vintage == "current" else "current"
    items: list[tuple[str, Any]] = [
        ("vintage", _release([f.vintage for f in used])),
        ("source", "; ".join(sources) or "none: nothing is read for this claim"),
        ("paper", PAPER),
        ("claim", id),
        ("outcome", outcome),
        ("published", number(t.published)),
        ("reproduced", number(cell.reproduced)),
        ("diff", number(cell.diff)),
        ("reason", reason),
        *([("detail", detail)] if detail else []),
        ("table", t.table),
        ("panel", t.panel),
        ("page", t.page),
        ("column", t.column),
        ("statistic", t.statistic),
        ("decimals", t.decimals),
        ("definition", claim["definition"]),
        ("sample", claim["sample"]),
        ("tolerance", claim["tolerance"]),
        ("requested_vintage", vintage),
        ("required_vintage", _release([i["release"] for i in required])),
        (
            "required_inputs",
            ToonTable(
                ["id", "vintage", "sha256"],
                [[i["id"], int(i["release"]), i["sha256"]] for i in required],
            ),
        ),
        (
            "inputs",
            ToonTable(
                ["id", "vintage", "url", "sha256"],
                [[f.id, _release([f.vintage]), f.url, f.sha256] for f in used],
            ),
        ),
        ("exit", code),
        (
            "help",
            [
                *(
                    [f"run `ff-axi verify {id} --vintage {other}` for the other vintage"]
                    * bool(used)
                ),
                f"run `ff-axi replicate moreira-muir --table {t.table}` for the whole table",
            ],
        ),
    ]
    return encode(items), code
