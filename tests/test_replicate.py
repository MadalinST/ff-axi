"""The replication command, offline on synthetic files, and against the golden record."""

import csv
import json
from dataclasses import replace

import numpy as np
import pytest
from conftest import run_cli as run

from ff_axi import moreira_muir, pinned, replicate, timing
from ff_axi.data import parse_csv
from ff_axi.errors import AxiError
from ff_axi.replicate import (
    load_families,
    pins_for_tables,
    read_targets,
    round_to,
    table_one_pins,
)

GOLDEN = json.loads(replicate.targets_path().with_name("golden_table_I.json").read_text())
TABLE_ONE = tuple(moreira_muir.FACTORS)  # the computed columns of Table I
GOLDEN_TIMING = json.loads(replicate.targets_path().with_name("golden_table_IV_V.json").read_text())


def cell_rows(out: str, table: str = "I") -> list[list[str]]:
    return list(csv.reader(ln.strip() for ln in out.splitlines() if ln.startswith(f"  {table},")))


def test_table_one_output_shape(capsys, pinned_site):
    code, out = run(capsys, "replicate", "moreira-muir", "--table", "I", "--full")
    assert code == 5
    assert out.startswith("vintage: 201509\nsource: ")
    rows = cell_rows(out)
    assert len(rows) == 90
    computed = [r for r in rows if r[3] in TABLE_ONE]
    assert len(computed) == 54
    assert all(r[8] in ("PASS", "FAIL") for r in computed)
    for r in computed:
        assert (r[8] == "PASS") == (float(r[5]) == float(r[6]))
        assert float(r[7]) == pytest.approx(float(r[6]) - float(r[5]), abs=1e-9)
    n = {r[3]: r[6] for r in computed if r[4] == "N"}
    assert list(n.values()) == ["1065", "1065", "1065", "1060", "621", "621"]
    passed = sum(r[8] == "PASS" for r in rows)
    assert f"  passed: {passed}\n  failed: {54 - passed}\n" in out
    assert "  not_replicable: 36\n  not_implemented: 0\n" in out
    assert "looks ahead" in out
    for pin in replicate.PINNED.values():
        assert pin.sha256 in out and pin.url in out


def test_uncomputed_cells_have_no_value_and_a_reason(capsys, pinned_site):
    _, out = run(capsys, "replicate", "moreira-muir", "--table", "I", "--full")
    rest = [r for r in cell_rows(out) if r[3] not in TABLE_ONE]
    assert len(rest) == 36
    for r in rest:
        assert r[6] == r[7] == "null"
        assert r[8] == "NOT_REPLICABLE"
        assert f"\n  {r[9]}," in out


def test_second_run_is_identical_and_uses_the_cache(capsys, pinned_site):
    first = run(capsys, "replicate", "moreira-muir", "--table", "I", "--full")
    for p in pinned_site.iterdir():
        p.unlink()
    assert run(capsys, "replicate", "moreira-muir", "--table", "I", "--full") == first


def test_one_changed_byte_is_a_checksum_error(capsys, pinned_site):
    run(capsys, "replicate", "moreira-muir", "--table", "I", "--full")
    victim = pinned.pinned_path(replicate.PINNED["mom_daily_201509"])
    blob = bytearray(victim.read_bytes())
    blob[len(blob) // 2] ^= 1
    victim.write_bytes(bytes(blob))
    code, out = run(capsys, "replicate", "moreira-muir", "--table", "I", "--full")
    assert code == 4
    assert "code: checksum_mismatch" in out and "mom_daily_201509" in out
    assert "cells[" not in out
    assert victim.read_bytes() == bytes(blob)  # not silently replaced
    assert run(capsys, "replicate", "moreira-muir", "--table", "I", "--full", "--refresh")[0] == 5


def test_download_with_wrong_hash_is_not_cached(capsys, pinned_site):
    (pinned_site / "ff3_daily.zip").write_bytes(b"<html>throttled</html>")
    code, out = run(capsys, "replicate", "moreira-muir", "--table", "I", "--full")
    assert code == 4 and "checksum_mismatch" in out
    assert not pinned.pinned_dir().exists()


def test_missing_source_and_wrong_vintage(pinned_site):
    pin = replicate.PINNED["ff3_monthly_201509"]
    with pytest.raises(AxiError) as e:
        pinned.load_monthly(replace(pin, vintage="201601"))
    assert e.value.code == "vintage_mismatch"
    (pinned_site / "mom_daily.zip").unlink()
    with pytest.raises(AxiError) as e:
        pinned.load_daily(replicate.PINNED["mom_daily_201509"])
    assert e.value.code == "download_failed"


def test_full_run_prints_every_published_cell(capsys, pinned_site):
    code, out = run(capsys, "replicate", "moreira-muir", "--full")
    assert code == 5
    assert "\ncells[404]{" in out
    rows = [r for t in replicate.TABLES for r in cell_rows(out, t) if len(r) == 10]
    assert [sum(r[0] == t for r in rows) for t in replicate.TABLES] == [90, 90, 48, 35, 56, 40, 45]
    for status, name in (("PASS", "passed"), ("FAIL", "failed")):
        assert f"  {name}: {sum(r[8] == status for r in rows)}\n" in out
    assert "  computed: 286\n" in out
    assert "  not_replicable: 118\n  not_implemented: 0\n" in out
    assert not [r for r in rows if r[8] == "NOT_IMPLEMENTED"]
    assert f"  cells: {len(read_targets())}\n" in out
    assert run(capsys, "replicate", "moreira-muir", "--table", "IX")[0] == 2
    assert run(capsys, "replicate", "someone-else")[0] == 2


def test_exit_zero_only_when_every_cell_passes(monkeypatch, pinned_site):
    data = load_families(pins_for_tables(("I",)))
    results = moreira_muir.table_one(data)
    targets = [t for t in read_targets() if t.table == "I" and t.column in TABLE_ONE]
    exact = [
        replace(t, published=round_to(results[t.column].cells[t.panel, t.statistic], t.decimals))
        for t in targets
    ]
    monkeypatch.setattr(replicate, "read_targets", lambda: exact)
    assert replicate.replicate("I")[1] == 0
    off = replace(exact[0], published=exact[0].published + round_to(0.01, 2))
    monkeypatch.setattr(replicate, "read_targets", lambda: [off, *exact[1:]])
    assert replicate.replicate("I")[1] == 5


def test_pipeline_against_an_independent_computation(pinned_site):
    """Recompute Mom by explicit loops, with numpy's solver, from the parsed files."""
    data = load_families(table_one_pins())
    got = moreira_muir.table_one(data)["Mom"]
    daily, monthly, ff3 = data["mom"].daily, data["mom"].monthly, data["ff3"].monthly
    f, w, controls = [], [], []
    for t in range(1927 * 12, 2015 * 12 + 4):
        prior = [v for m, v in zip(daily.months, daily.values[:, 0], strict=True) if m == t - 1]
        mean = sum(prior) / len(prior)
        w.append((len(prior) - 1) / sum((v - mean) ** 2 for v in prior))
        f.append(monthly.values[t - monthly.first_month, 0])
        controls.append(ff3.values[t - ff3.first_month, :3])
    f, w = np.array(f), np.array(w)
    y = 12 * f * w * f.std() / (f * w).std()
    x = np.column_stack([np.ones(f.size), 12 * f])
    coef, ssr, *_ = np.linalg.lstsq(x, y, rcond=None)
    assert got.cells["A", "alpha"] == pytest.approx(coef[0])
    assert got.cells["A", "beta"] == pytest.approx(coef[1])
    assert got.cells["A", "RMSE"] == pytest.approx(np.sqrt(ssr[0] / (f.size - 2)))
    coef = np.linalg.lstsq(np.column_stack([x, 12 * np.array(controls)]), y, rcond=None)[0]
    assert got.cells["B", "alpha"] == pytest.approx(coef[0])


def test_return_of_month_t_cannot_change_relative_weight_of_month_t(pinned_site):
    """Only the labelled constant c looks ahead: managed / (c f) at t uses t-1 data."""
    data = load_families(table_one_pins())["ff3"]
    base = moreira_muir.build_managed(data, "Mkt-RF", moreira_muir.CHOSEN)
    t = 500
    month = int(base.months[t])
    daily_values = data.daily.values.copy()
    daily_values[data.daily.months == month] *= 3
    monthly_values = data.monthly.values.copy()
    monthly_values[month - data.monthly.first_month] += 25
    shocked = moreira_muir.FamilyData(
        replace(data.daily, values=daily_values), replace(data.monthly, values=monthly_values)
    )
    alt = moreira_muir.build_managed(shocked, "Mkt-RF", moreira_muir.CHOSEN)
    old = base.managed / base.buy_hold / base.c
    new = alt.managed / alt.buy_hold / alt.c
    np.testing.assert_allclose(new[: t + 1], old[: t + 1])
    assert new[t + 1] == pytest.approx(old[t + 1] / 9)  # the test can fail


def test_old_text_layout_parses_like_csv():
    text = (
        "Made using the 201406 CRSP database.\n\n        Mkt-RF     SMB\n"
        "192607    2.95   -2.46\n192608    2.63   -1.19\n\n Annual Factors\n1927  1.0  2.0\n"
    )
    t = parse_csv(pinned.txt_to_csv(text))
    assert t.vintage == "201406" and t.factors == ("Mkt-RF", "SMB")
    assert t.values.tolist() == [[2.95, -2.46], [2.63, -1.19]]


def test_golden_record_is_consistent_with_targets_manifest_and_convention():
    """Offline: no data needed. Catches edits to targets, hashes, convention or record."""
    assert GOLDEN["convention"] == moreira_muir.CHOSEN.describe()
    pins = pins_for_tables(("I",))
    assert GOLDEN["inputs"] == {p.id: p.sha256 for pair in pins.values() for p in pair}
    targets = [t for t in read_targets() if t.table == "I" and t.column in TABLE_ONE]
    assert len(targets) == len(GOLDEN["cells"]) == 54
    for t in targets:
        g = GOLDEN["cells"][f"{t.panel}/{t.column}/{t.statistic}"]
        assert str(round_to(g["value"], t.decimals)) == g["reproduced"]
        assert g["status"] == (
            "PASS" if round_to(g["value"], t.decimals) == t.published else "FAIL"
        )


def test_real_files_reproduce_the_golden_record():
    pins = [p for pair in pins_for_tables(("I",)).values() for p in pair]
    if not all(pinned.pinned_path(p).exists() for p in pins):
        pytest.skip("pinned files not cached; run `ff-axi replicate moreira-muir --table I`")
    now = replicate.golden_record()
    assert now["inputs"] == GOLDEN["inputs"]
    for key, g in GOLDEN["cells"].items():
        assert now["cells"][key]["reproduced"] == g["reproduced"], key
        assert now["cells"][key]["value"] == pytest.approx(g["value"], abs=2e-6), key


# ------------------------------------------------------- Tables IV and V


@pytest.mark.parametrize(("table", "computed"), [("IV", 35), ("V", 46)])
def test_timing_table_output_shape(capsys, pinned_site, table, computed):
    code, out = run(capsys, "replicate", "moreira-muir", "--table", table, "--full")
    assert code == 5
    rows = cell_rows(out, table)
    targets = [t for t in read_targets() if t.table == table]
    assert [tuple(r[:5]) for r in rows] == [
        (t.table, t.panel, str(t.page), t.column, t.statistic) for t in targets
    ]
    assert [float(r[5]) for r in rows] == [float(t.published) for t in targets]
    done = [r for r in rows if r[8] in ("PASS", "FAIL")]
    assert len(done) == computed
    for r in done:
        assert (r[8] == "PASS") == (float(r[5]) == float(r[6]))
        assert float(r[7]) == pytest.approx(float(r[6]) - float(r[5]), abs=1e-9)
        assert (r[9] == "null") == (r[8] == "PASS")
        assert r[8] == "PASS" or f"\n  {r[9]}," in out
    for r in rows:
        if r not in done:
            assert r[1].startswith("B") and r[3] in ("calls", "calls_puts")
            assert r[6] == r[7] == "null"
            assert r[8:] == ["NOT_REPLICABLE", "option_data_proprietary"]
    passed = sum(r[8] == "PASS" for r in rows)
    assert f"  computed: {computed}\n  passed: {passed}\n  failed: {computed - passed}\n" in out
    assert f"  not_replicable: {len(rows) - computed}\n" in out
    assert "paper_inconsistency:" in out and "look_ahead_tables_IV_V:" in out
    assert "inputs[2]" in out and "mom_daily" not in out  # only the market files are read
    assert run(capsys, "replicate", "moreira-muir", "--table", table, "--full") == (code, out)


def test_the_two_tables_share_one_value_per_strategy(capsys, pinned_site):
    _, out = run(capsys, "replicate", "moreira-muir", "--full")
    four = {r[3]: r[6] for r in cell_rows(out, "IV") if r[4] == "alpha_pct"}
    five = {r[3]: r[6] for r in cell_rows(out, "V") if r[4] == "alpha"}
    one = {r[4]: r[6] for r in cell_rows(out) if r[1] == "A" and r[3] == "Mkt"}
    assert four == {k: five[k] for k in four} and len(four) == 5
    assert four["realized_variance"] == one["alpha"]


def test_published_inconsistency_is_compared_as_printed():
    """No label is swapped: each table keeps its own published alpha."""
    printed = {
        (t.table, t.column): str(t.published)
        for t in read_targets()
        if t.statistic in ("alpha", "alpha_pct") and t.table in ("IV", "V") and t.panel != "B"
    }
    assert printed["IV", "realized_vol"] == printed["V", "expected_variance"] == "3.85"
    assert printed["V", "realized_vol"] == printed["IV", "expected_variance"] == "3.30"


def test_timing_golden_record_is_consistent():
    expected = moreira_muir.CHOSEN.describe() | timing.TIMING.describe()
    assert GOLDEN_TIMING["convention"] == expected
    assert GOLDEN_TIMING["inputs"] == {p.id: p.sha256 for p in table_one_pins()["ff3"]}
    targets = [
        t
        for t in read_targets()
        if t.table in ("IV", "V") and t.column not in ("calls", "calls_puts")
    ]
    assert len(targets) == len(GOLDEN_TIMING["cells"]) == 81
    for t in targets:
        g = GOLDEN_TIMING["cells"][f"{t.table}/{t.column}/{t.statistic}"]
        got = round_to(g["value"], t.decimals)
        assert str(got) == g["reproduced"]
        assert g["status"] == ("PASS" if got == t.published else "FAIL")
    for name in timing.STRATEGIES:
        cells = GOLDEN_TIMING["cells"]
        assert cells[f"IV/{name}/alpha_pct"]["value"] == cells[f"V/{name}/alpha"]["value"]


def test_real_files_reproduce_the_timing_golden_record():
    if not all(pinned.pinned_path(p).exists() for p in table_one_pins()["ff3"]):
        pytest.skip("pinned files not cached; run `ff-axi replicate moreira-muir --table IV`")
    now = replicate.golden_record("IV_V")
    assert now["inputs"] == GOLDEN_TIMING["inputs"]
    for key, g in GOLDEN_TIMING["cells"].items():
        assert now["cells"][key]["reproduced"] == g["reproduced"], key
        assert now["cells"][key]["value"] == pytest.approx(g["value"], abs=2e-6), key
