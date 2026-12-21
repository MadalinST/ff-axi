"""The report's comparison with ballast: the committed file, the cause rule and the rerun."""

import csv
import hashlib
import json
import shutil
from collections import Counter
from dataclasses import replace
from decimal import Decimal

import numpy as np
import pytest
from conftest import run_cli as run
from test_integrity import needs_real_files
from test_report import ARGS, Tables, markdown_tables, needs_later_files

from ff_axi import ballast, pinned, replicate, report
from ff_axi.errors import AxiError
from ff_axi.moreira_muir import FACTORS

GOLDEN = replicate.targets_path().with_name("golden_table_I_ballast.json")
STATISTICS = ("beta", "beta_se", "alpha", "alpha_se", "N", "R2", "RMSE")
# results/table1_paper_sample.csv of ballast 96fa404; * marks `differs` in table1_differences.csv.
RECORDED = {
    "Mkt": "0.601057* 0.053011 4.93189* 1.565729* 1065 0.36127* 51.793164*",
    "SMB": "0.604977* 0.079441 -0.588422* 0.913392 1065 0.365997* 30.54742*",
    "HML": "0.539395* 0.074436 1.727328* 1.051954* 1065 0.290947* 35.682413*",
    "Mom": "0.450403* 0.065387 12.828908* 1.716405* 1060 0.202863* 51.084087*",
    "RMW": "0.582627* 0.083787 2.80106* 0.892549* 621 0.339455* 21.839232*",
    "CMA": "0.672386* 0.04846 0.360642* 0.674393 621 0.452103* 17.65029*",
}


def targets():
    return {
        (t.column, t.statistic): t
        for t in replicate.read_targets()
        if (t.table, t.panel) == ("I", "A") and t.column in FACTORS
    }


def test_committed_file_equals_the_recorded_values():
    source = ballast.read_ballast()
    recorded = {
        (n, s): (float(x.rstrip("*")), x.endswith("*"))
        for n, line in RECORDED.items()
        for s, x in zip(STATISTICS, line.split(), strict=True)
    }
    cells = {(c["column"], c["statistic"]): c for c in source["cells"]}
    assert len(source["cells"]) == len(cells) == 42
    assert {k: (c["value"], c["differs"]) for k, c in cells.items()} == recorded
    assert sum(c["differs"] for c in cells.values()) == 28
    for key, t in targets().items():
        assert Decimal(str(cells[key]["paper"])) == t.published
        rounded = replicate.round_to(cells[key]["value"], t.decimals)
        assert cells[key]["differs"] == (rounded != t.published)
    assert "Permission is hereby granted" in source["license"]
    assert "Copyright (c) 2026 Mal0ss" in source["license"]
    assert len(source["commit"]) == 40 and all(len(f["sha256"]) == 64 for f in source["sources"])


COPIES = replicate.targets_path().with_name("ballast")
NAMES = {"MKT": "Mkt", "MOM": "Mom", "nobs": "N", "r2": "R2", "rmse": "RMSE"}


def check_against_copies(directory, text):
    """ballast_table1.json (as text) against the verbatim copies of ballast's own files."""
    source = json.loads(text, parse_float=Decimal)
    assert {f["path"] for f in source["sources"]} == {
        f"results/{n}"
        for n in ("table1_paper_sample.csv", "table1_differences.csv", "data_vintage.json")
    }
    for f in source["sources"]:
        copy = directory / f["path"].removeprefix("results/")
        assert hashlib.sha256(copy.read_bytes()).hexdigest() == f["sha256"], copy.name
    assert (directory / "LICENSE").read_text("utf-8") == source["license"]
    check_rows(directory, source)


def check_rows(directory, source):
    def rows(name):
        with (directory / name).open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    values = {NAMES.get(r["factor"], r["factor"]): r for r in rows("table1_paper_sample.csv")}
    flags = [r for r in rows("table1_differences.csv") if r["table"] == "MM Table 1 Panel A"]
    cells = {(c["column"], c["statistic"]): c for c in source["cells"]}
    assert len(flags) == len(source["cells"]) == len(cells) == 42
    assert values.keys() == source["samples"].keys() == set(FACTORS)
    for r in flags:
        column = NAMES.get(r["factor"], r["factor"])
        c = cells.pop((column, NAMES.get(r["statistic"], r["statistic"])))
        value = Decimal(values[column][r["statistic"]])
        assert c["value"] == value, (column, r["statistic"])
        assert abs(Decimal(r["ours"]) - value) <= Decimal("0.00005")
        assert c["paper"] == Decimal(r["paper"])
        assert r["differs"] in ("True", "False") and c["differs"] is (r["differs"] == "True")
    assert not cells and sum(r["differs"] == "True" for r in flags) == 28
    for n, r in values.items():
        assert source["samples"][n] == {"start": r["first_month"], "end": r["last_month"]}
    vintage = json.loads((directory / "data_vintage.json").read_text("utf-8"))
    ours = source["data_vintage"]
    assert ours["files"] == {n: f["sha256_zip"] for n, f in vintage["files"].items()}
    for key in ("last_month_in_data", "downloaded_utc"):
        assert ours[key] == vintage[key]


def test_committed_file_equals_the_copies_of_ballast_files():
    check_against_copies(COPIES, ballast.ballast_path().read_text("utf-8"))
    readme = (COPIES / "README.md").read_text("utf-8")
    source = ballast.read_ballast()
    for text in (source["url"], source["commit"], *(f["sha256"] for f in source["sources"])):
        assert text in readme
    assert "never a target" in readme


@pytest.mark.parametrize("index", range(42))
def test_every_changed_value_or_flag_is_found(index):
    text = ballast.ballast_path().read_text("utf-8")
    for change in (
        lambda c: {"value": c["value"] + Decimal("0.000001")},
        lambda c: {"differs": not c["differs"]},
    ):
        source = json.loads(text, parse_float=Decimal)
        source["cells"][index] |= change(source["cells"][index])
        with pytest.raises(AssertionError):
            check_rows(COPIES, source)


@pytest.mark.parametrize(
    "name", ["table1_paper_sample.csv", "table1_differences.csv", "data_vintage.json", "LICENSE"]
)
def test_a_changed_byte_in_a_copy_is_found(tmp_path, name):
    copies = shutil.copytree(COPIES, tmp_path / "ballast")
    (copies / name).write_bytes((copies / name).read_bytes() + b"\n")
    with pytest.raises(AssertionError):
        check_against_copies(copies, ballast.ballast_path().read_text("utf-8"))


def cell(ours, rerun, theirs):
    paper = Decimal("1.00")
    return ballast.BallastCell(
        "Mkt", "alpha", 2, paper, ours, theirs, rerun, rerun, paper, theirs != 1
    )


@pytest.mark.parametrize(
    ("ours", "rerun", "theirs", "cause"),
    [
        (1.0, 1.0, 1.2, ballast.DATA),
        (0.9, 1.004, 1.2, ballast.DATA),  # ff-axi's own value does not matter here
        (1.0, 1.2, 1.204, ballast.CONVENTIONS),  # the rest is below the printed decimals
        (1.0, 1.2, 1.3, ballast.BOTH),
        (0.9, 1.2, 1.3, ballast.UNKNOWN),
        (0.9, 1.2, 1.2, ballast.UNKNOWN),
        (0.9, 1.2, 1.004, None),
        (1.0, 1.2, 1.0, None),
    ],
)
def test_cause_rule(ours, rerun, theirs, cause):
    c = cell(ours, rerun, theirs)
    assert c.cause == cause
    assert c.convention_part + c.remaining_part == pytest.approx(theirs - ours)


def test_rerun_on_synthetic_files_equals_the_formulas_by_hand(report_site):
    """RV as a sum of squared deviations, c from the regression months, HC0, divisor n - 2."""
    b = ballast.compare_ballast(replicate.compute("I"))
    assert len(b.cells) == 42
    for release, pick in (("201509", "rerun"), ("202406", "later")):
        d = replicate.load_families(replicate.table_one_pins(release))["mom"]
        rv = {}
        for m in np.unique(d.daily.months):
            x = d.daily.values[d.daily.months == m, 0]
            rv[int(m)] = sum((x - x.sum() / x.size) ** 2)
        first, end = d.monthly.first_month, 2015 * 12 + 3
        months = [m for m in range(first, end + 1) if m - 1 in rv]
        f = np.array([d.monthly.values[m - first, 0] for m in months])
        g = f / np.array([rv[m - 1] for m in months])
        y, x = 12 * g * np.std(f, ddof=1) / np.std(g, ddof=1), 12 * f
        dev = x - x.mean()
        beta = (dev @ y) / (dev @ dev)
        alpha = y.mean() - beta * x.mean()
        e = y - alpha - beta * x
        # HC0 with one regressor: each estimate is a weighted sum of y.
        w = dev / (dev @ dev)
        expected = {
            "beta": beta,
            "beta_se": np.sqrt((w**2) @ e**2),
            "alpha": alpha,
            "alpha_se": np.sqrt((1 / y.size - x.mean() * w) ** 2 @ e**2),
            "N": y.size,
            "R2": 1 - e @ e / ((y - y.mean()) @ (y - y.mean())),
            "RMSE": np.sqrt(e @ e / (y.size - 2)),
        }
        got = {c.statistic: getattr(c, pick) for c in b.cells if c.column == "Mom"}
        assert got == pytest.approx(expected, rel=1e-10)


def section(tables):
    grids = [rows for _, rows in tables]
    (cells,) = [g for g in grids if "ballast against paper" in g[0]]
    (causes,) = [g for g in grids if g[0][:2] == ["cause", "cells"]]
    return [dict(zip(cells[0], r, strict=True)) for r in cells[1:]], causes[1:]


def check_section(tables, capsys):
    rows, causes = section(tables)
    recorded = ballast.read_ballast()["cells"]
    values = {(c["column"], c["statistic"]): c["value"] for c in recorded}
    paper = targets()
    _, out = run(capsys, "replicate", "moreira-muir", "--table", "I", "--full")
    cli = {tuple(r.split(",")[3:5]): r.split(",") for r in out.splitlines() if r[:6] == "  I,A,"}
    assert len(rows) == 42
    for r in rows:
        key = (r["factor"], r["statistic"])
        t = paper[key]
        assert Decimal(r["paper"]) == t.published
        assert Decimal(r["ballast"]) == replicate.round_to(values[key], t.decimals)
        assert float(r["ff-axi on 201509"]) == float(cli[key][6])
        assert Decimal(r["ballast less paper"]) == Decimal(r["ballast"]) - t.published
        differs = Decimal(r["ballast"]) != t.published
        assert r["ballast against paper"] == ("differs" if differs else "equals the paper")
        assert (r["cause"] in ballast.CAUSES) == differs
        assert len(r["convention part"].split(".")[1]) == 4
    counted = Counter(r["cause"] for r in rows if r["cause"] != "-")
    assert {c[0]: int(c[1]) for c in causes} == {k: counted[k] for k in ballast.CAUSES}
    assert sum(counted.values()) == 28
    return counted


def test_section_in_both_files(capsys, report_site, tmp_path):
    run(capsys, *ARGS, str(tmp_path))
    md = (tmp_path / "REPORT.md").read_text("utf-8")
    page = (tmp_path / "REPORT.html").read_text("utf-8")
    assert check_section(markdown_tables(md), capsys) == check_section(Tables(page).tables, capsys)
    for text in (md, page):
        assert report.BALLAST_HEADING in text and "never a target" in text
        assert "CRSP 202609" in text and "HC0" in text and "that release was not rerun" in text


def test_a_wrong_copy_is_reported(report_site, tmp_path, monkeypatch):
    source = ballast.read_ballast()
    source["cells"][0] |= {"paper": 0.6, "differs": False}
    source["samples"]["Mkt"]["start"] = "1926-09"
    path = tmp_path / "ballast.json"
    path.write_text(json.dumps(source))
    monkeypatch.setattr(ballast, "ballast_path", lambda: path)
    text = report.to_markdown(report.build(replicate.compute(None)))
    assert text.count("DISAGREE in Mkt beta.") == 2 and "NOT the same for every factor" in text
    for damage in ("not json", "{}"):
        path.write_text(damage)
        with pytest.raises(AxiError) as err:
            ballast.read_ballast()
        assert (err.value.code, err.value.exit_code) == ("ballast_unreadable", 4)


def test_golden_rerun_is_consistent():
    g = json.loads(GOLDEN.read_text("utf-8"))
    assert g["convention"] == ballast.CONVENTION.describe()
    assert ballast.CONVENTION == replace(
        replicate.CHOSEN, rv="sum_demeaned", c_sample="regression", se="HC0"
    )
    for release in ("201509", "202406"):
        inputs, cells = g[release]["inputs"], g[release]["cells"]
        assert inputs == {i: pinned.PINNED[i].sha256 for i in inputs} and len(inputs) == 6
        assert len(cells) == 42
    # The counts in README.md and METHOD.md follow from the two golden files.
    base = json.loads(GOLDEN.with_name("golden_table_I.json").read_text("utf-8"))["cells"]
    theirs = {(c["column"], c["statistic"]): c["value"] for c in ballast.read_ballast()["cells"]}
    causes = Counter(
        replace(
            cell(base[f"A/{n}/{s}"]["value"], g["201509"]["cells"][f"{n}/{s}"], theirs[n, s]),
            paper=t.published,
            decimals=t.decimals,
        ).cause
        for (n, s), t in targets().items()
    )
    assert causes == {
        None: 14,
        ballast.DATA: 1,
        ballast.CONVENTIONS: 3,
        ballast.BOTH: 9,
        ballast.UNKNOWN: 15,
    }


@needs_real_files
@needs_later_files
def test_real_files_reproduce_the_golden_rerun():
    assert ballast.golden_ballast() == json.loads(GOLDEN.read_text("utf-8"))
