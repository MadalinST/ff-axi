"""Synthetic fixtures in the same layout as the Ken French CSV zips.

No real Fama-French data is stored in this repository.
"""

from __future__ import annotations

import hashlib
import io
import struct
import zipfile
from pathlib import Path

import numpy as np
import pytest


def make_csv(
    factors: list[str],
    rows: list[tuple[int, list[float]]],
    vintage: str = "202609",
    source: str = "CRSP",
    padded: bool = False,
    annual: bool = True,
) -> str:
    """Build a CSV with a preamble, monthly block, blank line and annual block."""
    out = [
        f"This file was created using the {vintage} {source} database.",
        "The annual TBill return is compounded from the monthly T-bill rates.",
        "",
        "," + ",".join(factors),
    ]
    for ym, vals in rows:
        if padded:
            out.append(f"{ym}    ," + ",".join(f"{v:<8.2f}" for v in vals))
        else:
            out.append(f"{ym}," + ",".join(f"{v:7.2f}" for v in vals))
    if annual:
        out += ["", " Annual Factors: January-December ", "," + ",".join(factors)]
        for year in sorted({ym // 100 for ym, _ in rows}):
            out.append(f"{year}," + ",".join("  999.00" for _ in factors))
        out += ["", "Copyright 2026 Eugene F. Fama and Kenneth R. French"]
    return "\r\n".join(out) + "\r\n"


def make_zip(name: str, csv_text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(f"{name}.csv", csv_text)
    return buf.getvalue()


def synth_rows(n: int, k: int, start: tuple[int, int] = (2000, 1), seed: int = 0):
    rng = np.random.default_rng(seed)
    data = np.round(rng.normal(0.8, 4.0, size=(n, k)), 2)
    rows = []
    y, m = start
    for i in range(n):
        rows.append((y * 100 + m, [float(x) for x in data[i]]))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return rows


@pytest.fixture
def site(tmp_path: Path, monkeypatch):
    """A fake Ken French site (file:// URL) plus an isolated cache dir."""
    root = tmp_path / "site"
    root.mkdir()
    rows5 = synth_rows(120, 6, seed=5)
    rows3 = synth_rows(60, 4, seed=3)
    rows_mom = synth_rows(60, 1, seed=1)
    rows_eu = synth_rows(48, 6, start=(2010, 1), seed=9)
    f5 = ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF"]
    files = {
        "F-F_Research_Data_5_Factors_2x3": make_csv(f5, rows5),
        "F-F_Research_Data_Factors": make_csv(["Mkt-RF", "SMB", "HML", "RF"], rows3),
        "F-F_Momentum_Factor": make_csv(["Mom"], rows_mom),
        "Europe_5_Factors": make_csv(
            f5, rows_eu, vintage="202610", source="Bloomberg", padded=True
        ),
    }
    f3 = ["Mkt-RF", "SMB", "HML", "RF"]
    for name, cols, seed in (
        ("F-F_Research_Data_Factors_daily", f3, 13),
        ("F-F_Research_Data_5_Factors_2x3_daily", f5, 15),
        ("F-F_Momentum_Factor_daily", ["Mom"], 11),
    ):
        last = "2010-01-01" if "5_Factors" in name else "2005-01-01"
        days = _ints(_days("2000-01-01", last))
        values = np.round(np.random.default_rng(seed).normal(0.04, 1.0, (len(days), len(cols))), 2)
        rows = list(zip(days, values.tolist(), strict=True))
        files[name] = make_csv(cols, rows, annual=False) + "\r\nCopyright 2026 X\r\n"
    for name, text in files.items():
        (root / f"{name}_CSV.zip").write_bytes(make_zip(name, text))
    monkeypatch.setenv("FF_AXI_BASE_URL", root.as_uri())
    monkeypatch.setenv("FF_AXI_CACHE_DIR", str(tmp_path / "cache"))
    return root


def daily_csv(factors: list[str], rows: list[tuple[int, list[float]]]) -> str:
    """The French daily layout: YYYYMMDD rows, then a copyright notice, no annual block."""
    return make_csv(factors, rows, vintage="201509", annual=False) + "\r\nCopyright 2015 X\r\n"


def _days(start: str, end: str) -> np.ndarray:
    days = np.arange(np.datetime64(start), np.datetime64(end))
    return days[np.is_busday(days)]


def _ints(dates: np.ndarray) -> list[int]:
    return [int(str(d).replace("-", "")) for d in dates]


def make_xls(records: list[tuple[int, bytes]], sheet: str = "Data") -> bytes:
    """A minimal .xls: a compound file whose Workbook stream holds one BIFF8 worksheet."""

    def record(kind: int, body: bytes) -> bytes:
        return struct.pack("<HH", kind, len(body)) + body

    bof, eof = record(0x0809, bytes(16)), record(0x000A, b"")
    name = sheet.encode("latin-1")
    size = len(bof) + 4 + 8 + len(name) + len(eof)
    bound = record(0x0085, struct.pack("<IHBB", size, 0, len(name), 0) + name)
    body = bof + bound + eof + bof + b"".join(record(*r) for r in records) + eof
    body += bytes(max(4096, -(-len(body) // 512) * 512) - len(body))
    sectors = len(body) // 512
    end, free, fat_mark = 0xFFFFFFFE, 0xFFFFFFFF, 0xFFFFFFFD
    fat = [fat_mark, end, *range(3, 2 + sectors), end]
    header = bytes.fromhex("d0cf11e0a1b11ae1") + bytes(16)
    header += struct.pack("<HHHHH", 0x3E, 3, 0xFFFE, 9, 6) + bytes(10)
    header += struct.pack("<IIIIIIII", 1, 1, 0, 4096, end, 0, end, 0)
    header += struct.pack("<109I", 0, *[free] * 108)
    entry = "Workbook".encode("utf-16-le")
    directory = entry.ljust(64, b"\0") + struct.pack("<H", len(entry) + 2) + bytes(50)
    directory += struct.pack("<II", 2, len(body)) + bytes(4)
    assert len(fat) <= 128 and len(header) == 512 and len(directory) == 128
    table = struct.pack("<128I", *fat, *[free] * (128 - len(fat)))
    return header + table + directory.ljust(512, b"\0") + body


def xls_number(row: int, column: int, value: float) -> tuple[int, bytes]:
    return 0x0203, struct.pack("<HHHd", row, column, 0, value)


def cape_workbook(rng: np.random.Generator) -> bytes:
    """Shiller's layout, 1926-01 to 2015-05: a date such as 1926.1 for October, CAPE in column K."""
    records, level = [], 2.8
    for i in range(89 * 12 + 5):
        level = 2.8 + 0.98 * (level - 2.8) + rng.normal(0, 0.04)
        date = round(1926 + i // 12 + (i % 12 + 1) / 100, 2)
        records += [xls_number(8 + i, 0, date), xls_number(8 + i, 10, float(np.exp(level)))]
    return make_xls(records)


@pytest.fixture
def pinned_site(tmp_path: Path, monkeypatch):
    """Synthetic pinned files on file:// URLs, covering the paper's sample months."""
    from ff_axi import pinned

    monkeypatch.setenv("FF_AXI_CACHE_DIR", str(tmp_path / "cache"))
    root = tmp_path / "archive"
    root.mkdir()
    rng = np.random.default_rng(42)
    families = {
        "ff3": (["Mkt-RF", "SMB", "HML", "RF"], "1926-07", "1926-07"),
        "mom": (["Mom"], "1926-11", "1927-01"),
        "ff5": (["Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF"], "1963-07", "1963-07"),
    }
    pins = {}
    for fam, (cols, first_day, first_month) in families.items():
        days = _days(f"{first_day}-01", "2015-07-01")
        months = np.arange(np.datetime64(first_month), np.datetime64("2015-07"))
        vol = np.where(np.arange(days.size) // 500 % 2 == 0, 0.5, 1.5)
        daily = np.round(rng.normal(0.03, 1.0, (days.size, len(cols))) * vol[:, None], 2)
        monthly = np.round(rng.normal(0.6, 4.0, (months.size, len(cols))), 2)
        monthly[monthly == 0] = 0.01  # tests divide by the return to recover the weight
        texts = {
            "daily": daily_csv(cols, list(zip(_ints(days), daily.tolist(), strict=True))),
            "monthly": make_csv(
                cols, list(zip(_ints(months), monthly.tolist(), strict=True)), vintage="201509"
            ),
        }
        for freq, text in texts.items():
            path = root / f"{fam}_{freq}.zip"
            path.write_bytes(make_zip(fam, text))
            id = f"{fam}_{freq}_201509"
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            pins[id] = pinned.PinnedFile(id, "201509", freq, path.as_uri(), sha)
    monkeypatch.setattr("ff_axi.replicate.PINNED", pins)
    path = root / "ie_data.xls"
    path.write_bytes(cape_workbook(rng))
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    cape = pinned.PinnedFile("shiller_cape_201505", "201505", "monthly", path.as_uri(), sha)
    monkeypatch.setattr("ff_axi.shiller.CAPE_FILE", cape)
    return root


FRENCH_NAMES = {
    "ff3": "F-F_Research_Data_Factors",
    "mom": "F-F_Momentum_Factor",
    "ff5": "F-F_Research_Data_5_Factors_2x3",
}


def perturbed():
    """The pinned synthetic data with every return revised, on the same dates."""
    from ff_axi import replicate

    out = {}
    for i, (fam, d) in enumerate(
        replicate.load_families(replicate.table_one_pins()).items(), start=1
    ):
        rng = np.random.default_rng(i)
        out[fam] = tuple(
            np.round(v + rng.normal(0, 0.2, v.shape), 2) for v in (d.daily.values, d.monthly.values)
        )
    return out


def write_release(root: Path, pins: dict, release: str, families: dict, end: int, skip=()) -> None:
    """Archive files of one synthetic release: revised returns up to month `end`."""
    from ff_axi import pinned

    rng = np.random.default_rng(int(release))
    for fam, d in families.items():
        days = d.daily.months <= end
        months = range(d.monthly.first_month, min(end, d.monthly.last_month) + 1)
        blocks = {
            "daily": (d.daily.dates[days].tolist(), d.daily.values[days]),
            "monthly": (
                [m // 12 * 100 + m % 12 + 1 for m in months],
                d.monthly.values[: len(months)],
            ),
        }
        for freq, (dates, values) in blocks.items():
            id = f"{fam}_{freq}_{release}"
            if id in skip:
                continue
            revised = np.round(values + rng.normal(0, 0.1, values.shape), 2).tolist()
            rows = list(zip(dates, revised, strict=True))
            text = make_csv(list(d.daily.factors), rows, vintage=release, annual=freq == "monthly")
            path = root / f"{id}.zip"
            path.write_bytes(make_zip(id, text))
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            pins[id] = pinned.PinnedFile(id, release, freq, path.as_uri(), sha)


@pytest.fixture
def extension_site(pinned_site, tmp_path, monkeypatch):
    """A current site: the pinned months, revised, then continuous months to 2017-12."""
    from ff_axi import replicate

    root = tmp_path / "current"
    root.mkdir()
    families = replicate.load_families(replicate.table_one_pins())
    revised = perturbed()
    rng = np.random.default_rng(7)
    for fam, name in FRENCH_NAMES.items():
        d, (daily, monthly) = families[fam], revised[fam]
        k = len(d.daily.factors)
        new_days = _days("2015-07-01", "2018-01-01")
        new_months = np.arange(np.datetime64("2015-07"), np.datetime64("2018-01"))
        first, n = d.monthly.first_month, d.monthly.n_months
        day_rows = zip(
            [*d.daily.dates.tolist(), *_ints(new_days)],
            [*daily.tolist(), *np.round(rng.normal(0.03, 1.0, (new_days.size, k)), 2).tolist()],
            strict=True,
        )
        month_rows = zip(
            [m // 12 * 100 + m % 12 + 1 for m in range(first, first + n)] + _ints(new_months),
            [*monthly.tolist(), *np.round(rng.normal(0.6, 4.0, (new_months.size, k)), 2).tolist()],
            strict=True,
        )
        for suffix, rows, annual in (("_daily", day_rows, False), ("", month_rows, True)):
            text = make_csv(list(d.daily.factors), list(rows), vintage="202610", annual=annual)
            (root / f"{name}{suffix}_CSV.zip").write_bytes(make_zip(name, text))
    monkeypatch.setenv("FF_AXI_BASE_URL", root.as_uri())
    return root


@pytest.fixture
def report_site(pinned_site, extension_site):
    """The pinned and current sites plus the later release that the ballast section reads."""
    from ff_axi import replicate

    families = replicate.load_families(replicate.table_one_pins())
    write_release(pinned_site, replicate.PINNED, "202406", families, 2015 * 12 + 5)
    return pinned_site


@pytest.fixture
def both(pinned_site, tmp_path, monkeypatch):
    """A current site: revised history, plus wild months before and after the paper's sample."""
    from ff_axi import replicate

    root = tmp_path / "current"
    root.mkdir()
    families = replicate.load_families(replicate.table_one_pins())
    revised = perturbed()
    for fam, name in FRENCH_NAMES.items():
        d, (daily, monthly) = families[fam], revised[fam]
        k = len(d.daily.factors)
        wild = np.tile([40.0, -35.0], (10, k))[:, :k].tolist()
        early_days = [19260601 + i for i in range(10)]
        late_days = [20160104 + i for i in range(10)]
        day_rows = [
            *zip(early_days, wild, strict=True),
            *zip(d.daily.dates.tolist(), daily.tolist(), strict=True),
            *zip(late_days, wild, strict=True),
        ]
        first, n = d.monthly.first_month, d.monthly.n_months
        months = [m // 12 * 100 + m % 12 + 1 for m in range(first - 1, first + n + 12)]
        month_rows = list(
            zip(months, [wild[0], *monthly.tolist(), *(wild + wild)[:12]], strict=True)
        )
        for suffix, rows, annual in (("_daily", day_rows, False), ("", month_rows, True)):
            text = make_csv(list(d.daily.factors), rows, vintage="202610", annual=annual)
            (root / f"{name}{suffix}_CSV.zip").write_bytes(make_zip(name, text))
    monkeypatch.setenv("FF_AXI_BASE_URL", root.as_uri())
    return root


def run_cli(capsys, *argv):
    from ff_axi import cli

    code = cli.main(list(argv))
    return code, capsys.readouterr().out
