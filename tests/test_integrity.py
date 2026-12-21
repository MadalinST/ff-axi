"""Checks that do not rely on the production formulas or parsers, or on one process."""

import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest
from conftest import run_cli

from ff_axi import pinned, replicate
from ff_axi.replicate import TABLES, pins_for_tables

PINS = [p for pair in pins_for_tables(TABLES).values() for p in pair]
needs_real_files = pytest.mark.skipif(
    not all(pinned.pinned_path(p).exists() for p in PINS),
    reason="pinned files not cached; run `ff-axi replicate moreira-muir --table I`",
)


def test_targets_file_is_unchanged():
    """The committed transcription of the paper, same bytes as in revision 29786aa."""
    digest = hashlib.sha256(replicate.targets_path().read_bytes()).hexdigest()
    assert digest == "0308ad95c5c20749bade2dd1e6eeb74f57461e50b2ddde42f1c287ecb837758f"


# ------------------------------------------- independent recomputation


def read_rows(family: str, frequency: str) -> dict[str, dict[str, float]]:
    """date -> column -> value, straight from the archive with the csv module."""
    pin = next(p for p in PINS if p.id == f"{family}_{frequency}_201509")
    width = 8 if frequency == "daily" else 6
    with zipfile.ZipFile(pinned.pinned_path(pin)) as zf:
        lines = zf.read(zf.namelist()[0]).decode("latin-1").splitlines()
    out: dict[str, dict[str, float]] = {}
    header: list[str] = []
    for row in csv.reader(lines):
        cells = [c.strip() for c in row]
        if len(cells) > 1 and cells[0] == "":
            if out:
                break  # the annual block
            header = cells[1:]
        elif cells and cells[0].isdigit() and len(cells[0]) == width:
            out[cells[0]] = dict(zip(header, map(float, cells[1:]), strict=False))
    return out


def previous_month(month: str) -> str:
    year, m = int(month[:4]), int(month[4:])
    return f"{year - 1}12" if m == 1 else f"{year}{m - 1:02d}"


def robust_ols(y: list[float], x: list[list[float]]):
    """Coefficients, HC1 standard errors, R2 and RMSE by the normal equations, in loops."""
    n, k = len(y), len(x[0])
    xx = [[sum(r[i] * r[j] for r in x) for j in range(k)] for i in range(k)]
    xy = [sum(r[i] * v for r, v in zip(x, y, strict=True)) for i in range(k)]
    b = np.linalg.solve(xx, xy)
    e = [v - sum(bi * ri for bi, ri in zip(b, r, strict=True)) for r, v in zip(x, y, strict=True)]
    meat = [
        [sum(u * u * r[i] * r[j] for r, u in zip(x, e, strict=True)) for j in range(k)]
        for i in range(k)
    ]
    half = np.linalg.solve(xx, meat)  # (X'X)^-1 M
    cov = np.linalg.solve(xx, half.T)  # (X'X)^-1 M (X'X)^-1
    se = [(cov[i][i] * n / (n - k)) ** 0.5 for i in range(k)]
    ssr = sum(u * u for u in e)
    mean = sum(y) / n
    return b, se, 1 - ssr / sum((v - mean) ** 2 for v in y), (ssr / (n - k)) ** 0.5


@needs_real_files
@pytest.mark.parametrize(
    ("paper", "family", "column"),
    [("Mkt", "ff3", "Mkt-RF"), ("Mom", "mom", "Mom"), ("RMW", "ff5", "RMW")],
)
def test_real_data_recomputed_independently(capsys, paper, family, column):
    """All nine Table I statistics of three factors, from the raw files, equal the CLI's."""
    by_month: dict[str, list[float]] = {}
    for day, row in read_rows(family, "daily").items():
        value = row[column] if column in row else row["UMD"]
        by_month.setdefault(day[:6], []).append(value)
    monthly = {m: r for m, r in read_rows(family, "monthly").items() if m <= "201504"}
    ff3 = read_rows("ff3", "monthly")

    months = [m for m in monthly if previous_month(m) in by_month]
    f = [monthly[m][column] for m in months]
    scaled = []
    for m, r in zip(months, f, strict=True):
        days = by_month[previous_month(m)]
        mean = sum(days) / len(days)
        scaled.append(r * (len(days) - 1) / sum((d - mean) ** 2 for d in days))

    def deviation(v: list[float]) -> float:
        mean = sum(v) / len(v)
        return (sum((a - mean) ** 2 for a in v) / (len(v) - 1)) ** 0.5

    c = deviation([r[column] for r in monthly.values()]) / deviation(scaled)
    y = [12 * c * v for v in scaled]
    one = [[1.0, 12 * v] for v in f]
    others = [k for k in ("Mkt-RF", "SMB", "HML") if k != column]
    many = [[*r, *(12 * ff3[m][k] for k in others)] for r, m in zip(one, months, strict=True)]
    (alpha, beta), (alpha_se, beta_se), r2, rmse = robust_ols(y, one)
    b, se, *_ = robust_ols(y, many)
    mine = {
        ("A", "beta"): beta,
        ("A", "beta_se"): beta_se,
        ("A", "alpha"): alpha,
        ("A", "alpha_se"): alpha_se,
        ("A", "N"): len(y),
        ("A", "R2"): r2,
        ("A", "RMSE"): rmse,
        ("B", "alpha"): b[0],
        ("B", "alpha_se"): se[0],
    }
    code, out = run_cli(capsys, "replicate", "moreira-muir", "--table", "I", "--full")
    assert code == 5
    rows = [r for r in csv.reader(io.StringIO(out.replace("\n  ", "\n"))) if r[:1] == ["I"]]
    cli = {(r[1], r[4]): (float(r[5]), float(r[6]), r[8]) for r in rows if r[3] == paper}
    assert cli.keys() == mine.keys()
    for key, value in mine.items():
        published, reproduced, status = cli[key]
        rounded = round(float(value), 0 if key[1] == "N" else 2)
        assert rounded == reproduced, key
        assert status == ("PASS" if rounded == published else "FAIL"), key


# --------------------------------------------- corrupted cache, real process


def flip_one_byte(path: Path) -> None:
    blob = bytearray(path.read_bytes())
    blob[len(blob) // 2] ^= 1
    path.write_bytes(bytes(blob))


def replicate_in_a_process(cache: Path, *launcher: str) -> tuple[int, str]:
    done = subprocess.run(
        [sys.executable, *launcher, "replicate", "moreira-muir", "--table", "I"],
        env={**os.environ, "FF_AXI_CACHE_DIR": str(cache)},
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert done.stderr == ""
    return done.returncode, done.stdout


def assert_checksum_error(result: tuple[int, str], id: str) -> None:
    code, out = result
    assert code == 4
    assert "code: checksum_mismatch" in out and id in out
    assert "cells[" not in out and "summary:" not in out


@needs_real_files
def test_corrupted_copy_of_the_real_cache_is_refused(tmp_path):
    cache = tmp_path / "copy"
    (cache / "pinned").mkdir(parents=True)
    for pin in PINS:
        shutil.copy(pinned.pinned_path(pin), cache / "pinned")
    assert replicate_in_a_process(cache, "-m", "ff_axi")[0] == 5  # intact copy works
    victim = PINS[2]
    flip_one_byte(cache / "pinned" / victim.filename)
    assert_checksum_error(replicate_in_a_process(cache, "-m", "ff_axi"), victim.id)


def test_corrupted_synthetic_cache_is_refused(pinned_site, tmp_path):
    """The same check offline: a child process with the synthetic manifest."""
    manifest = tmp_path / "pins.json"
    manifest.write_text(json.dumps([vars(p) for p in replicate.PINNED.values()]))
    driver = tmp_path / "driver.py"
    driver.write_text(
        "import json, sys\n"
        "from ff_axi import cli, pinned, replicate\n"
        f"pins = json.load(open({str(manifest)!r}))\n"
        "replicate.PINNED = {p['id']: pinned.PinnedFile(**p) for p in pins}\n"
        "sys.exit(cli.main(sys.argv[1:]))\n"
    )
    cache = tmp_path / "cache"
    assert replicate_in_a_process(cache, str(driver))[0] == 5
    victim = replicate.PINNED["ff5_daily_201509"]
    flip_one_byte(cache / "pinned" / victim.filename)
    assert_checksum_error(replicate_in_a_process(cache, str(driver)), victim.id)
