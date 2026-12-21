"""`replicate moreira-muir --table I --vintages`, offline on synthetic French releases."""

import csv
import json
from dataclasses import replace

import pytest
from conftest import FRENCH_NAMES, write_release
from conftest import run_cli as run

from ff_axi import pinned, replicate, sensitivity
from ff_axi.data import month_index

TABLE = ("replicate", "moreira-muir", "--table", "I")
ALL = "201509,201406,201601,202406,current"
GOLDEN = replicate.targets_path().with_name("golden_table_I_vintages.json")


@pytest.fixture
def releases(both, pinned_site):
    """The pinned and current sites plus the three other archived releases, with the real gaps."""
    families = replicate.load_families(replicate.table_one_pins())
    pins = replicate.PINNED  # already the synthetic copy of this test
    old = {f: families[f] for f in ("ff3", "mom")}
    write_release(pinned_site, pins, "201406", old, month_index(2014, 6))
    last = month_index(2015, 6)
    write_release(pinned_site, pins, "201601", families, last, skip=("ff5_daily_201601",))
    write_release(pinned_site, pins, "202406", families, last)
    return pinned_site


def block(out: str, name: str) -> list[dict[str, str]]:
    """One TOON table as dictionaries."""
    lines = out.split("\n")
    at = next(i for i, ln in enumerate(lines) if ln.startswith(f"{name}["))
    head = next(csv.reader([lines[at].split("{", 1)[1].removesuffix("}:")]))
    count = int(lines[at].split("[")[1].split("]")[0])
    rows = [next(csv.reader([ln.strip()])) for ln in lines[at + 1 : at + 1 + count]]
    return [dict(zip(head, r, strict=True)) for r in rows]


def panel_a(rows):
    return [r for r in rows if r["panel"] == "A"]


def test_pinned_and_current_columns_equal_the_existing_commands(capsys, releases):
    code, out = run(capsys, *TABLE, "--vintages", ALL)
    cells = block(out, "cells")
    assert code == 5 and len(cells) == 70
    assert len({(r["column"], r["statistic"]) for r in cells}) == 70
    default = panel_a(block(run(capsys, *TABLE, "--full")[1], "cells"))
    side = panel_a(block(run(capsys, *TABLE, "--vintage", "current", "--full")[1], "cells"))
    for r, d, s in zip(cells, default, side, strict=True):
        for key in ("column", "statistic", "page", "published", "status", "reason"):
            assert r[key] == d[key]
        assert r["v201509"] == d["reproduced"] == s["pinned"]
        assert r["current"] == s["current"]
    for r in cells:
        for label in ("v201509", "v201406", "v201601", "v202406", "current"):
            state = r[f"{label}_vs_paper"]
            if r[label] == "null":
                assert state in {n["reason"] for n in block(out, "not_computed")}
            else:
                assert state == ("equal" if float(r[label]) == float(r["published"]) else "differs")


def test_missing_files_give_nulls_with_a_reason_and_are_not_borrowed(capsys, releases):
    _, out = run(capsys, *TABLE, "--vintages", ALL)
    for r in block(out, "cells"):
        five = r["column"] in ("RMW", "CMA")
        if five:
            assert r["v201406"] == r["v201601"] == "null"
            assert r["v201406_vs_paper"] == "no_ff5_daily_or_monthly_file"
            assert r["v201601_vs_paper"] == "no_ff5_daily_file"
            assert r["v202406"] != "null"
        if r["column"] == "BAB":
            assert r["v201509"] == r["current"] == "null"
    used = {(r["id"], r["used_by"], r["release"]) for r in block(out, "inputs")}
    assert not any(id.startswith("ff5") and by in ("201406", "201601") for id, by, _ in used)
    assert all(by in (rel, "current") for _, by, rel in used)


def test_short_sample_has_its_own_n_and_label(capsys, releases):
    _, out = run(capsys, *TABLE, "--vintages", ALL)
    samples = {(r["vintage"], r["column"]): r for r in block(out, "samples")}
    old, new = samples["201406", "Mkt"], samples["202406", "Mkt"]
    assert (old["end"], old["N"], old["sample"]) == ("2014-06", "1055", "short")
    assert (new["end"], new["N"], new["sample"]) == ("2015-04", "1065", "full")
    shown = {(r["column"], r["statistic"]): r for r in block(out, "cells")}
    assert shown["Mom", "N"]["v201406"] == "1050"
    assert "short_sample_note" in out
    assert "short_sample_note" not in run(capsys, *TABLE, "--vintages", "201509,202406,current")[1]


def test_values_of_an_archived_release_come_from_its_own_files(capsys, releases):
    _, out = run(capsys, *TABLE, "--vintages", "201509,202406,current")
    shown = {(r["column"], r["statistic"]): r["v202406"] for r in block(out, "cells")}
    data = replicate.load_families(replicate.table_one_pins("202406"))
    values = replicate.table_one_values(replicate.table_one(data))
    for t in replicate.read_targets():
        if t.table == "I" and t.panel == "A" and t.column in replicate.FACTORS:
            got = replicate.round_to(values["I", "A", t.column, t.statistic], t.decimals)
            assert float(shown[t.column, t.statistic]) == float(got)


def test_summary_counts_the_rows(capsys, releases):
    _, out = run(capsys, *TABLE, "--vintages", ALL)
    cells = block(out, "cells")
    french = [r for r in cells if r["varies_with_french_vintage"] == "yes"]
    assert len(french) == 42
    for s in block(out, "vintage_summary"):
        k = "current" if s["vintage"] == "current" else f"v{s['vintage']}"
        eq = f"{k}_vs_paper"
        assert int(s["computed"]) == sum(r[k] != "null" for r in cells)
        assert int(s["equal_paper"]) == sum(r[eq] == "equal" for r in cells)
        assert int(s["not_computed"]) == sum(r[k] == "null" for r in cells)
        assert int(s["french_equal_paper"]) == sum(r[eq] == "equal" for r in french)
        base = "v201509_vs_paper"
        gained = sum(r[eq] == "equal" and r[base] == "differs" for r in french)
        lost = sum(r[eq] == "differs" and r[base] == "equal" for r in french)
        assert [int(s["french_gained_vs_201509"]), int(s["french_lost_vs_201509"])] == [
            gained,
            lost,
        ]
    failed = [r for r in french if r["status"] == "FAIL"]
    later = ("v201601_vs_paper", "v202406_vs_paper", "current_vs_paper")
    hit = sum(any(r[k] == "equal" for k in later) for r in failed)
    assert f"  failed_on_201509: {len(failed)}\n" in out
    assert f"  equal_paper_on_another_full_sample_vintage: {hit}\n" in out


def test_order_baseline_and_determinism(capsys, releases):
    first = run(capsys, *TABLE, "--vintages", "current, 202406,201601")
    assert '\nvintages: "201509,current,202406,201601"\n' in first[1]
    for path in releases.iterdir():
        path.unlink()
    assert run(capsys, *TABLE, "--vintages", "current, 202406,201601") == first
    assert run(capsys, *TABLE, "--vintages", "201509,current,202406,201601") == first


@pytest.mark.parametrize(
    "extra",
    [
        ("--vintages", "201509,nope,current"),
        ("--vintages", "201509,,current"),
        ("--vintages", ""),
        ("--vintages", "201509,201406"),
        ("--vintages", "201406,current"),
        ("--vintages", "201509,current,current"),
        ("--vintages", ALL, "--vintage", "current"),
        ("--vintages", ALL, "--vintage", "pinned"),
        ("--vintages", ALL, "--report"),
        ("--vintages", ALL, "--report-dir", "x"),
        ("--vintages", ALL, "--extend"),
        ("--vintages", ALL, "--table", "II"),
    ],
)
def test_usage_errors_list_the_valid_names(capsys, monkeypatch, extra):
    monkeypatch.setattr(sensitivity, "compute", None)  # nothing may be read
    code, out = run(capsys, *TABLE, *extra)
    assert code == 2 and "\ncode: usage\n" in out and "cells[" not in out
    assert all(name in out.split("\nvalid[5]:")[1] for name in sensitivity.VINTAGES)


def test_vintages_need_table_one(capsys):
    code, out = run(capsys, "replicate", "moreira-muir", "--vintages", ALL)
    assert code == 2 and "needs --table I" in out


@pytest.mark.parametrize("victim", ["ff3_daily_201509", "mom_monthly_201406", "ff5_daily_202406"])
def test_one_changed_byte_stops_the_run_without_rows(capsys, releases, victim):
    assert run(capsys, *TABLE, "--vintages", ALL)[0] == 5
    path = pinned.pinned_path(replicate.PINNED[victim])
    blob = bytearray(path.read_bytes())
    blob[len(blob) // 2] ^= 1
    path.write_bytes(bytes(blob))
    code, out = run(capsys, *TABLE, "--vintages", ALL)
    assert code == 4 and "\ncode: checksum_mismatch\n" in out and victim in out
    assert "cells[" not in out and "summary" not in out


def test_a_failed_download_is_an_error_not_a_null(capsys, releases):
    (releases / "ff5_daily_202406.zip").unlink()
    code, out = run(capsys, *TABLE, "--vintages", ALL)
    assert code == 4 and "code: download_failed" in out and "cells[" not in out


def test_the_exit_code_is_the_one_of_the_pinned_cells(capsys, releases, monkeypatch):
    cells = [c for c in replicate.compute("I").cells if c.reproduced is not None]
    targets = [replace(c.target, published=c.reproduced) for c in cells]
    monkeypatch.setattr(replicate, "read_targets", lambda: targets)
    code, out = run(capsys, *TABLE, "--vintages", ALL)
    assert code == 0 and any(r["current_vs_paper"] == "differs" for r in block(out, "cells"))


# ------------------------------------------------------------- real files


def test_pre_2025_pins_are_one_release_from_before_2025():
    pins = [p for p in pinned.PINNED.values() if p.vintage == "202406"]
    assert {p.id for p in pins} == {
        f"{f}_{q}_202406" for f in FRENCH_NAMES for q in ("daily", "monthly")
    }
    for p in pins:
        assert p.url.startswith("https://web.archive.org/web/20240810")


def test_golden_vintages_use_the_pinned_files():
    golden = json.loads(GOLDEN.read_text("utf-8"))
    assert list(golden) == ["201406", "201601", "202406"]
    for g in golden.values():
        assert g["inputs"] == {id: pinned.PINNED[id].sha256 for id in g["inputs"]}
    assert [len(g["cells"]) for g in golden.values()] == [28, 28, 42]
    method = replicate.targets_path().with_name("METHOD.md").read_text("utf-8")
    base = json.loads(GOLDEN.with_name("golden_table_I.json").read_text("utf-8"))["cells"]
    targets = {
        f"{t.column}/{t.statistic}": t
        for t in replicate.read_targets()
        if (t.table, t.panel) == ("I", "A")
    }
    for name, g in golden.items():  # the table in METHOD.md
        equal, changed, gained, lost = 0, 0, 0, 0
        for key, value in g["cells"].items():
            ok = float(value) == float(targets[key].published)
            before = base[f"A/{key}"]
            passed = before["status"] == "PASS"
            equal += ok
            changed += value != before["reproduced"]
            gained += ok and not passed
            lost += passed and not ok
        row = f"| {name} | {len(g['cells'])} | {equal} | {changed} | {gained} | {lost} |"
        assert row in method


@pytest.mark.skipif(
    not all(pinned.pinned_path(p).exists() for p in pinned.PINNED.values()),
    reason="archived releases not cached; run `ff-axi replicate moreira-muir --table I --vintages`",
)
def test_real_files_reproduce_the_golden_vintages():
    assert sensitivity.golden_vintages() == json.loads(GOLDEN.read_text("utf-8"))
