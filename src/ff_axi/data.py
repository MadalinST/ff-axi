"""Data layer: on-demand download into a user cache, and parsing.

The Fama-French files are copyright Fama and French. ff-axi never ships or
commits them; each user downloads them into their own cache on demand.
"""

from __future__ import annotations

import hashlib
import io
import os
import re
import tempfile
import urllib.error
import urllib.request
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

import numpy as np

from .errors import EXIT_DATA, EXIT_NOT_FOUND, EXIT_USAGE, AxiError, download_reason

DEFAULT_BASE_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp"
MISSING_SENTINELS = (-99.99, -999.0)


@dataclass(frozen=True)
class DatasetInfo:
    id: str
    remote_name: str  # <remote_name>_CSV.zip on the Ken French site
    region: str
    description: str
    factors: tuple[str, ...]  # expected columns, used when nothing is cached
    frequency: str = "monthly"  # or "daily"

    @property
    def is_daily(self) -> bool:
        return self.frequency == "daily"


def _daily(info: DatasetInfo) -> DatasetInfo:
    """The daily file that goes with a monthly one; the library names it <name>_daily."""
    return replace(
        info,
        id=f"{info.id}-daily",
        remote_name=f"{info.remote_name}_daily",
        description=f"{info.description}, daily",
        frequency="daily",
    )


_MONTHLY = {
    d.id: d
    for d in (
        DatasetInfo(
            "ff3",
            "F-F_Research_Data_Factors",
            "US",
            "Fama-French 3 factors",
            ("Mkt-RF", "SMB", "HML", "RF"),
        ),
        DatasetInfo(
            "ff5",
            "F-F_Research_Data_5_Factors_2x3",
            "US",
            "Fama-French 5 factors (2x3)",
            ("Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF"),
        ),
        DatasetInfo(
            "mom",
            "F-F_Momentum_Factor",
            "US",
            "Momentum factor",
            ("Mom",),
        ),
        DatasetInfo(
            "europe5",
            "Europe_5_Factors",
            "Europe",
            "Fama-French 5 factors, Europe",
            ("Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF"),
        ),
    )
}

# Daily files exist for these; the replication of the paper uses the same three.
_WITH_DAILY = ("ff3", "ff5", "mom")
DATASETS: dict[str, DatasetInfo] = _MONTHLY | {
    f"{id}-daily": _daily(_MONTHLY[id]) for id in _WITH_DAILY
}

# Factors that are a rate, not a return to a risk factor.
RATE_COLUMNS = ("RF",)


def resolve_dataset(name: str) -> DatasetInfo:
    """Accept the short id (ff5) or the remote file name (case-insensitive)."""
    key = name.strip().lower()
    if key in DATASETS:
        return DATASETS[key]
    for info in DATASETS.values():
        if info.remote_name.lower() == key:
            return info
    raise AxiError(
        "unknown_dataset",
        f"unknown dataset {name!r}",
        EXIT_NOT_FOUND,
        help=["run `ff-axi list` to see datasets"],
        valid=list(DATASETS),
    )


def monthly_daily_pair(info: DatasetInfo) -> tuple[DatasetInfo, DatasetInfo]:
    """The (monthly, daily) datasets of one family, from the id of either."""
    base = info.id.removesuffix("-daily")
    if base not in _WITH_DAILY:
        raise AxiError(
            "no_daily_data",
            f"dataset {info.id} has no matching daily file",
            EXIT_NOT_FOUND,
            help=["use one of the valid datasets, or `--method rolling` on monthly data"],
            valid=list(_WITH_DAILY),
        )
    return DATASETS[base], DATASETS[f"{base}-daily"]


_CACHE_DIR: ContextVar[Path | None] = ContextVar("cache_dir", default=None)


@contextmanager
def using_cache_dir(directory: str | None) -> Iterator[None]:
    """Use another cache directory inside the block (--cache-dir); None changes nothing."""
    if directory == "" or (directory and Path(directory).exists() and not Path(directory).is_dir()):
        raise AxiError("bad_value", "--cache-dir must name a directory", EXIT_USAGE)
    token = _CACHE_DIR.set(Path(directory) if directory else _CACHE_DIR.get())
    try:
        yield
    finally:
        _CACHE_DIR.reset(token)


def cache_dir() -> Path:
    chosen = _CACHE_DIR.get()
    if chosen is not None:
        return chosen
    override = os.environ.get("FF_AXI_CACHE_DIR")
    if override:
        return Path(override)
    xdg = os.environ.get("XDG_CACHE_HOME")
    base = Path(xdg) if xdg else Path.home() / ".cache"
    return base / "ff-axi"


def base_url() -> str:
    return os.environ.get("FF_AXI_BASE_URL", DEFAULT_BASE_URL).rstrip("/")


def zip_path(info: DatasetInfo) -> Path:
    return cache_dir() / f"{info.remote_name}_CSV.zip"


def remote_url(info: DatasetInfo) -> str:
    return f"{base_url()}/{info.remote_name}_CSV.zip"


def download(info: DatasetInfo) -> Path:
    """Download the zip for a dataset into the cache (atomic replace)."""
    url = remote_url(info)
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            payload = resp.read()
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise AxiError(
            "download_failed",
            f"could not download {url}: {download_reason(exc)}",
            EXIT_DATA,
            help=["check the network connection and retry"],
        ) from exc
    if not zipfile.is_zipfile(io.BytesIO(payload)):
        raise AxiError(
            "download_invalid",
            f"{url} did not return a zip file",
            EXIT_DATA,
            help=["retry later or run with --refresh"],
        )
    target = zip_path(info)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return target


def read_csv_text(path: Path, payload: bytes | None = None) -> str:
    """The CSV inside a cached zip; payload gives its bytes if they are already read."""
    try:
        with zipfile.ZipFile(path if payload is None else io.BytesIO(payload)) as zf:
            members = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if not members:
                raise AxiError(
                    "bad_archive",
                    f"{path.name} contains no .csv file",
                    EXIT_DATA,
                    help=["run again with --refresh to re-download"],
                )
            return zf.read(members[0]).decode("latin-1")
    except zipfile.BadZipFile as exc:
        raise AxiError(
            "bad_archive",
            f"{path.name} is not a valid zip file",
            EXIT_DATA,
            help=["run again with --refresh to re-download"],
        ) from exc


_VINTAGE = re.compile(r"(\d{6})\s+(\w+)\s+database", re.IGNORECASE)
_MONTH_CELL = re.compile(r"^(\d{4})(0[1-9]|1[0-2])$")


@dataclass(frozen=True)
class Table:
    """Monthly returns in percent. Missing months are NaN."""

    vintage: str  # e.g. "202609", or "unknown"
    source: str  # e.g. "CRSP", or "unknown"
    factors: tuple[str, ...]
    first_month: int  # month index = year * 12 + (month - 1)
    values: np.ndarray  # shape (months, factors)

    @property
    def n_months(self) -> int:
        return int(self.values.shape[0])

    @property
    def last_month(self) -> int:
        return self.first_month + self.n_months - 1


def month_index(year: int, month: int) -> int:
    return year * 12 + (month - 1)


def month_label(index: int) -> str:
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def _read_head(lines: list[str]) -> tuple[str, str, tuple[str, ...], int]:
    """Return (vintage, source, factors, header line number) of a Ken French CSV."""
    vintage, source = "unknown", "unknown"
    for line in lines[:40]:
        m = _VINTAGE.search(line)
        if m:
            vintage, source = m.group(1), m.group(2)
            break

    header_at = next((i for i, ln in enumerate(lines) if ln.startswith(",")), None)
    if header_at is None:
        raise AxiError("parse_error", "no column header line found", EXIT_DATA)
    factors = tuple(c.strip() for c in lines[header_at].split(",")[1:])
    if not factors or any(not f for f in factors):
        raise AxiError("parse_error", "malformed column header", EXIT_DATA)
    return vintage, source, factors, header_at


def parse_csv(text: str) -> Table:
    """Parse the monthly block of a Ken French CSV, stopping before annual data."""
    lines = text.splitlines()
    vintage, source, factors, header_at = _read_head(lines)

    rows: dict[int, list[float]] = {}
    started = False
    for lineno, line in enumerate(lines[header_at + 1 :], start=header_at + 2):
        cells = [c.strip() for c in line.split(",")]
        m = _MONTH_CELL.match(cells[0])
        if m is None:
            if not started and not line.strip():
                continue  # blank lines between header and first row
            break  # blank line or annual block: monthly data is over
        started = True
        if len(cells) - 1 != len(factors):
            raise AxiError(
                "parse_error",
                f"line {lineno}: expected {len(factors)} values, got {len(cells) - 1}",
                EXIT_DATA,
            )
        try:
            vals = [float(c) for c in cells[1:]]
        except ValueError as exc:
            raise AxiError("parse_error", f"line {lineno}: {exc}", EXIT_DATA) from exc
        idx = month_index(int(m.group(1)), int(m.group(2)))
        if idx in rows:
            raise AxiError("parse_error", f"line {lineno}: duplicate month {cells[0]}", EXIT_DATA)
        rows[idx] = [np.nan if _is_missing(v) else v for v in vals]

    if not rows:
        raise AxiError("parse_error", "no monthly rows found", EXIT_DATA)
    first, last = min(rows), max(rows)
    values = np.full((last - first + 1, len(factors)), np.nan)
    for idx, vals in rows.items():
        values[idx - first] = vals
    return Table(vintage, source, factors, first, values)


@dataclass(frozen=True)
class DailyTable:
    """Daily returns in percent, one row per trading day. Missing values are NaN."""

    vintage: str
    source: str
    factors: tuple[str, ...]
    dates: np.ndarray  # YYYYMMDD integers, strictly increasing
    values: np.ndarray  # shape (days, factors)

    @property
    def months(self) -> np.ndarray:
        """Month index (same scale as Table.first_month) of every trading day."""
        ym = self.dates // 100
        return (ym // 100) * 12 + ym % 100 - 1


def parse_daily_csv(text: str) -> DailyTable:
    """Parse the daily (YYYYMMDD) block of a Ken French CSV."""
    lines = text.splitlines()
    vintage, source, factors, header_at = _read_head(lines)
    dates: list[int] = []
    rows: list[list[float]] = []
    for lineno, line in enumerate(lines[header_at + 1 :], start=header_at + 2):
        if not line.strip():
            if not dates:
                continue
            break  # only the copyright notice follows the daily block
        cells = [c.strip() for c in line.split(",")]
        try:
            if len(cells[0]) != 8 or not cells[0].isdigit():
                raise ValueError(f"{cells[0]!r} is not a YYYYMMDD date")
            date.fromisoformat(cells[0])
            if len(cells) - 1 != len(factors):
                raise ValueError(f"expected {len(factors)} values, got {len(cells) - 1}")
            vals = [float(c) for c in cells[1:]]
            day = int(cells[0])
            if dates and day <= dates[-1]:
                raise ValueError(f"date {day} is not after {dates[-1]}")
        except ValueError as exc:
            raise AxiError("parse_error", f"line {lineno}: {exc}", EXIT_DATA) from exc
        dates.append(day)
        rows.append([np.nan if _is_missing(v) else v for v in vals])
    if not rows:
        raise AxiError("parse_error", "no daily rows found", EXIT_DATA)
    return DailyTable(vintage, source, factors, np.array(dates), np.array(rows))


def day_label(day: int) -> str:
    """20151130 -> 2015-11-30."""
    return f"{day // 10000:04d}-{day // 100 % 100:02d}-{day % 100:02d}"


def _is_missing(v: float) -> bool:
    return any(abs(v - s) < 1e-9 for s in MISSING_SENTINELS)


@dataclass(frozen=True)
class CurrentFile:
    """Identity of a cached current-vintage file: where it comes from and what was read."""

    id: str
    vintage: str
    url: str
    sha256: str


def load_identified(
    info: DatasetInfo, refresh: bool = False
) -> tuple[Table | DailyTable, CurrentFile]:
    """A dataset with the SHA-256 of exactly the bytes that were parsed."""
    path = zip_path(info)
    if refresh or not path.exists():
        path = download(info)
    payload = path.read_bytes()
    table = (parse_daily_csv if info.is_daily else parse_csv)(read_csv_text(path, payload))
    sha256 = hashlib.sha256(payload).hexdigest()
    return table, CurrentFile(info.id, table.vintage, remote_url(info), sha256)


def _cached_text(info: DatasetInfo, refresh: bool) -> str:
    path = zip_path(info)
    if refresh or not path.exists():
        path = download(info)
    return read_csv_text(path)


def load(info: DatasetInfo, refresh: bool = False) -> Table:
    return parse_csv(_cached_text(info, refresh))


def load_daily(info: DatasetInfo, refresh: bool = False) -> DailyTable:
    return parse_daily_csv(_cached_text(info, refresh))
