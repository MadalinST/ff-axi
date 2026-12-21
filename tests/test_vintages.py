"""`replicate moreira-muir --vintage current`, offline: two synthetic vintages that differ."""

import csv
import hashlib
import io
import zipfile
from dataclasses import replace

import numpy as np
import pytest
from conftest import FRENCH_NAMES as NAMES
from conftest import make_zip, perturbed
from conftest import run_cli as run

from ff_axi import data as data_layer
from ff_axi import moreira_muir, pinned, replicate, vintages
from ff_axi.errors import AxiError
from ff_axi.views import View

COMMAND = ("replicate", "moreira-muir", "--full")
CURRENT = (*COMMAND, "--vintage", "current")


def rows_of(out: str, width: int) -> list[list[str]]:
    body = out[out.index("\ncells[") :].split("\n")[2:]
    rows = []
    for line in body:
        if not line.startswith("  "):
            break
        rows.append(next(csv.reader([line.strip()])))
    assert all(len(r) == width for r in rows)
    return rows


def test_pinned_columns_equal_the_default_run_and_current_ones_differ(capsys, both):
    default_code, default = run(capsys, *COMMAND)
    code, out = run(capsys, *CURRENT)
    assert code == default_code == 5
    a, b = rows_of(default, 10), rows_of(out, 13)
    assert len(a) == len(b) == 404
    assert [[*r[:9], r[12]] for r in b] == a
    for r in b:
        if r[6] == "null":
            assert r[7] == "null" and r[9:12] == ["null"] * 3
            assert r[8] == "NOT_REPLICABLE" and f"\n  {r[12]}," in out
        else:
            assert float(r[10]) == pytest.approx(float(r[9]) - float(r[5]), abs=1e-9)
            assert float(r[11]) == pytest.approx(float(r[9]) - float(r[6]), abs=1e-9)
    done = [r for r in b if r[6] != "null"]
    french = [r for r in done if r[4] != "N"]
    assert sum(r[11] != "0" for r in french) > len(french) / 2
    for r in done:
        if r[4] == "N":
            assert r[9] == r[6]  # the same sample months
    equal = sum(float(r[9]) == float(r[5]) for r in done)
    passed = sum(r[8] == "PASS" for r in done)
    changed = sum(r[11] != "0" for r in done)
    assert f"\n  all,286,{passed},{equal},{changed}\n" in out
    summary = default[default.index("summary:\n") + 9 : default.index("  exit: 5")]
    assert f"summary:\n  decided_by: pinned\n{summary}" in out
    assert "comparison only, not the acceptance gate" in out


def test_current_values_are_those_of_the_revised_history_alone(capsys, both):
    """Months outside the paper's sample, 40 percent a day here, must not matter."""
    _, out = run(capsys, *CURRENT)
    shown = {tuple(r[:2]) + tuple(r[3:5]): r[9] for r in rows_of(out, 13)}
    families = replicate.load_families(replicate.pins_for_tables(replicate.TABLES))
    for fam, (daily, monthly) in perturbed().items():
        families[fam] = moreira_muir.FamilyData(
            replace(families[fam].daily, values=daily),
            replace(families[fam].monthly, values=monthly),
        )
    targets = replicate.read_targets()
    values = replicate.run_tables(replicate.TABLES, families, targets).values
    for t in targets:
        key = (t.table, t.panel, t.column, t.statistic)
        if key in values:
            assert float(shown[key]) == float(replicate.round_to(values[key], t.decimals)), key


def test_inputs_of_both_vintages_are_listed(capsys, both):
    code, out = run(capsys, *CURRENT, "--table", "I")
    assert code == 5
    assert len(rows_of(out, 13)) == 90
    assert "\ncurrent_vintage: 202610\n" in out and "current_vintage_note" not in out
    assert "\ninputs[12]{id,used_by,vintage,url,sha256}:" in out
    listed = {r[0]: r for r in csv.reader(io.StringIO(out.split("\ninputs[12]")[1])) if len(r) == 5}
    listed = {k.strip(): v for k, v in listed.items()}
    for pin in replicate.PINNED.values():
        assert listed[pin.id][1:] == ["pinned", pin.vintage, pin.url, pin.sha256]
    for fam, name in NAMES.items():
        for id, suffix in ((f"{fam}-daily", "_daily"), (fam, "")):
            path = both / f"{name}{suffix}_CSV.zip"
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            assert listed[id][1:] == ["current", "202610", path.as_uri(), digest]
    # Market tables read the market files only.
    _, out = run(capsys, *CURRENT, "--table", "IV")
    assert "\ninputs[4]{" in out


def test_cached_runs_are_identical_and_refresh_reads_the_site_again(capsys, both):
    first = run(capsys, *CURRENT, "--table", "IV")
    path = both / "F-F_Research_Data_Factors_CSV.zip"
    with zipfile.ZipFile(path) as zf:
        text = zf.read(zf.namelist()[0]).decode()
    path.write_bytes(make_zip("x", text.replace("202610", "202611")))
    assert run(capsys, *CURRENT, "--table", "IV") == first
    code, out = run(capsys, *CURRENT, "--table", "IV", "--refresh")
    assert code == 5
    assert '\ncurrent_vintage: "202610,202611"\n' in out and "current_vintage_note" in out


def test_default_run_never_reads_the_current_files(capsys, both):
    for path in both.iterdir():
        path.unlink()
    code, out = run(capsys, *COMMAND, "--table", "I")
    assert code == 5 and "current" not in out
    assert run(capsys, *COMMAND, "--table", "I", "--vintage", "pinned") == (code, out)


@pytest.mark.parametrize("damage", ["missing", "not_a_zip", "bad_row", "short", "late", "gap"])
def test_a_bad_current_file_is_an_error_without_rows(capsys, both, damage):
    path = both / "F-F_Momentum_Factor_CSV.zip"
    with zipfile.ZipFile(path) as zf:
        lines = zf.read(zf.namelist()[0]).decode().split("\r\n")
    start = next(i for i, ln in enumerate(lines) if ln.startswith("192612"))
    end = lines.index("", start)
    if damage == "missing":
        path.unlink()
    elif damage == "not_a_zip":
        path.write_bytes(b"<html>moved</html>")
    else:
        if damage == "bad_row":
            lines[start + 50] = lines[start + 50].split(",")[0] + ", abc"
        elif damage == "short":
            del lines[end - 60 : end]
        elif damage == "late":
            del lines[start : start + 24]
        else:
            del lines[start + 50]
        path.write_bytes(make_zip("x", "\r\n".join(lines)))
    code, out = run(capsys, *CURRENT, "--table", "I")
    expected = {
        "missing": "download_failed",
        "not_a_zip": "download_invalid",
        "bad_row": "parse_error",
        "short": "insufficient_data",
        "late": "insufficient_data",
        "gap": "missing_data",
    }
    assert code == 4 and f"\ncode: {expected[damage]}\n" in out
    assert out.startswith('error: "current vintage: ')
    assert "cells[" not in out and "summary:" not in out


def test_a_failed_refresh_does_not_fall_back_to_the_cache(capsys, both):
    assert run(capsys, *CURRENT, "--table", "IV")[0] == 5
    (both / "F-F_Research_Data_Factors_CSV.zip").unlink()
    code, out = run(capsys, *CURRENT, "--table", "IV", "--refresh")
    assert code == 4 and "code: download_failed" in out and "cells[" not in out


def test_a_damaged_pinned_file_still_stops_the_run(capsys, both):
    run(capsys, *CURRENT, "--table", "IV")
    victim = pinned.pinned_path(replicate.PINNED["ff3_daily_201509"])
    victim.write_bytes(victim.read_bytes() + b"x")
    code, out = run(capsys, *CURRENT, "--table", "IV")
    assert code == 4 and "checksum_mismatch" in out and "cells[" not in out


def test_usage_errors(capsys, both, tmp_path):
    target = tmp_path / "report"
    current = ("replicate", "moreira-muir", "--vintage", "current")
    code, out = run(capsys, *current, "--report", "--report-dir", str(target))
    assert code == 2 and "code: usage" in out and "--vintage current" in out
    assert not target.exists()
    assert run(capsys, *current, "--report")[0] == 2
    assert run(capsys, *COMMAND, "--vintage", "201406")[0] == 2


def test_a_pinned_pass_decides_the_exit_code(capsys, both, monkeypatch):
    """Published values set to the pinned ones: exit 0, although current values differ."""
    cells = replicate.compute("IV").cells
    exact = [replace(c.target, published=c.reproduced) for c in cells]
    monkeypatch.setattr(replicate, "read_targets", lambda: exact)
    text, code = vintages.compare_vintages("IV", view=View(full=True))
    assert code == 0
    assert any(r[10] != "0" for r in rows_of(text, 13))


def test_uncomputable_current_tables_are_a_structured_error(both, monkeypatch):
    calls = []

    def fail(*args):
        calls.append(args)
        raise ValueError("the weights cannot be scaled to sum to one")

    monkeypatch.setattr(vintages, "run_tables", fail)
    with pytest.raises(AxiError) as e:
        vintages.compare_vintages("II")
    assert calls
    assert e.value.code == "not_computable" and e.value.exit_code == 4


def test_hash_is_that_of_the_parsed_bytes(both):
    info = data_layer.DATASETS["mom"]
    table, file = data_layer.load_identified(info)
    payload = data_layer.zip_path(info).read_bytes()
    assert file.sha256 == hashlib.sha256(payload).hexdigest()
    assert file.vintage == table.vintage == "202610"


# ------------------------------------------------- causes of the Table I cells


def test_table_one_causes_follow_the_signs_in_method_md():
    """The CLI's reason for each failing cell is the one the signed table gives."""
    method = replicate.targets_path().with_name("METHOD.md").read_text("utf-8")
    block = method.split("<!-- search:begin -->")[1].split("<!-- search:end -->")[0]
    expected, no_file = {}, set()
    for line in block.splitlines():
        r = [c.strip() for c in line.strip("| ").split("|")]
        if len(r) != 9 or r[0] not in ("A", "B"):
            continue
        key = tuple(r[:3])
        if r[7] == "no file":
            no_file.add(key)
            continue
        needed, back = float(r[6]), float(r[7])
        assert np.sign(needed) == np.sign(float(r[3]) - float(r[4])), key
        if abs(back) < abs(needed):
            assert back * needed > 0, key  # a partial revision must have the right sign
            expected[key] = ("smaller", "vintage_drift")
        else:
            right = back * needed > 0
            expected[key] = ("toward", "revision_sized") if right else ("away", "revision_opposite")
        assert r[8] == expected[key][0], key
    assert {k for k, v in expected.items() if v[0] == "away"} == {
        *(("A", "HML", "alpha"), ("B", "HML", "alpha"), ("A", "HML", "RMSE")),
        *(("A", "Mom", "alpha"), ("B", "Mom", "alpha")),
    }
    assert {k: v[1] for k, v in expected.items()} == replicate.TABLE_ONE_REVISIONS
    targets = {
        (t.panel, t.column, t.statistic): t for t in replicate.read_targets() if t.table == "I"
    }
    for key, (_, reason) in expected.items():
        assert replicate.fail_reason(targets[key]) == reason
    assert {k[1] for k in no_file} == {"RMW", "CMA"} and len(no_file) == 11
    for key in no_file:
        assert replicate.fail_reason(targets[key]) == "vintage_drift_inferred"
    assert replicate.REASONS["revision_opposite"].startswith("unknown:")
