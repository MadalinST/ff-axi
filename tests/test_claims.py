"""The claims file and `ff-axi verify`, offline on synthetic pinned and current files."""

import csv
import json
from dataclasses import replace

import numpy as np
import pytest
from conftest import run_cli as run
from test_vintages import rows_of

from ff_axi import claims, moreira_muir, pinned, replicate

PASSING, FAILING = "mm2017-I-A-Mkt-N", "mm2017-I-A-SMB-alpha"
FIELDS = ("table", "panel", "page", "column", "statistic")


def target_rows() -> list[dict[str, str]]:
    with replicate.targets_path().open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def committed() -> list[dict]:
    return json.loads(claims.claims_path().read_text("utf-8"))["claims"]


def scalars(out: str) -> dict[str, str]:
    """The top-level `key: value` lines."""
    lines = [ln for ln in out.splitlines() if not ln.startswith(" ") and ": " in ln]
    return {k: v.strip('"') for k, v in (ln.split(": ", 1) for ln in lines)}


@pytest.fixture
def synthetic(pinned_site, tmp_path, monkeypatch):
    """Claims that require the synthetic pinned files."""
    path = tmp_path / "claims.json"
    path.write_text(claims.render_claims())
    monkeypatch.setattr(claims, "claims_path", lambda: path)
    return path


# ----------------------------------------------------------------- the file


def test_the_committed_file_is_what_the_targets_and_pins_give():
    assert claims.claims_path().read_text("utf-8") == claims.render_claims()


def test_every_target_has_one_claim_with_its_exact_fields():
    rows, found = target_rows(), committed()
    assert len(found) == len(rows) == len({c["id"] for c in found}) == 404
    for c, r in zip(found, rows, strict=True):
        assert c["value"] == r["published"] and c["decimals"] == int(r["decimals"])
        assert [str(c[k]) for k in FIELDS] == [r[k] for k in FIELDS]
        assert " " not in c["id"] and c["definition"] and c["tolerance"].startswith("exact")


def test_required_files_are_pins_and_samples_fit_the_printed_n():
    for c in committed():
        need = c["required_vintage"]
        known = replicate.NOT_COMPUTED.get(c["column"])
        if known:
            assert need == {
                "status": "not available",
                "detail": replicate.REASONS[known[1]],
                "inputs": [],
            }
        else:
            assert need["status"] == "pinned" and need["inputs"]
            for i in need["inputs"]:
                pin = replicate.PINNED[i["id"]]
                assert (i["release"], i["sha256"]) == (pin.vintage, pin.sha256)
        s = c["sample"]
        if s["printed_n"] and s["first_month"]:
            (y0, m0), (y1, m1) = (map(int, s[k].split("-")) for k in ("first_month", "last_month"))
            assert (y1 - y0) * 12 + m1 - m0 + 1 == s["printed_n"], c["id"]
        assert s["note"] or s["printed_period"]


def test_required_files_are_those_that_change_the_cell(pinned_site):
    """Revise one file at a time: a cell may react only to the files that its claim names."""
    tables, targets = replicate.TABLES, replicate.read_targets()
    base = replicate.load_families(replicate.pins_for_tables(tables))
    before = replicate.run_tables(tables, base, targets).values
    reacts: dict[tuple, set] = {}
    for family, data in base.items():
        for frequency in ("daily", "monthly"):
            table = getattr(data, frequency)
            noise = np.random.default_rng(1).normal(0, 0.3, table.values.shape)
            parts = {"daily": data.daily, "monthly": data.monthly}
            parts[frequency] = replace(table, values=table.values + noise)
            revised = base | {family: moreira_muir.FamilyData(**parts)}
            after = replicate.run_tables(tables, revised, targets).values
            for key in before:
                if after[key] != before[key]:
                    reacts.setdefault(key, set()).add((family, frequency))
    columns: dict[tuple, set] = {}
    for t in targets:
        if replicate.not_computed(t):
            continue
        roles = set(claims.required_roles(t))
        moved = reacts.get((t.table, t.panel, t.column, t.statistic), set())
        assert moved <= roles, claims.claim_id(t)
        seen, _ = columns.setdefault((t.table, t.panel, t.column), (set(), roles))
        seen |= moved
    for key, (seen, roles) in columns.items():
        if key[2] == "buy_and_hold":  # the daily file only decides which months count
            roles = roles - {("ff3", "daily")}
        assert seen == roles, key


@pytest.mark.parametrize("damage", ["value", "missing", "not_json"])
def test_a_claims_file_that_departs_from_the_targets_is_refused(capsys, synthetic, damage):
    content = json.loads(synthetic.read_text())
    if damage == "value":
        content["claims"][2]["value"] = "4.87"
    else:
        del content["claims"][5]
    synthetic.write_text("{" if damage == "not_json" else json.dumps(content))
    expected = "claims_unreadable" if damage == "not_json" else "claims_stale"
    for argv in (("--list",), (PASSING,)):
        code, out = run(capsys, "verify", *argv)
        assert code == 4 and f"\ncode: {expected}\n" in out
        assert "outcome" not in out and "claims[" not in out


# ------------------------------------------------------------------- --list


def test_list_needs_no_data_and_equals_the_targets(capsys, tmp_path, monkeypatch):
    cache = tmp_path / "empty"
    monkeypatch.setenv("FF_AXI_CACHE_DIR", str(cache))
    monkeypatch.setattr(pinned, "_fetch", lambda *a, **k: pytest.fail("a download"))
    code, out = run(capsys, "verify", "--list", "--full")
    assert code == 0 and not cache.exists() and "\ncount: 404\n" in out
    assert "\nvintage: 201509\n" in "\n" + out and "\nsource: " in out
    head = "\nclaims[404]{id,table,panel,page,column,statistic,value,decimals,required_vintage,"
    assert head + "required_inputs}:\n" in out
    rows = [r for r in csv.reader(ln.strip() for ln in out.splitlines()) if len(r) == 10][1:]
    assert len({r[0] for r in rows}) == 404
    for r, t in zip(rows, target_rows(), strict=True):
        assert r[1:6] == [t[k] for k in FIELDS]
        assert float(r[6]) == float(t["published"]) and r[7] == t["decimals"]
        assert (r[8] == "not available") == (t["column"] in replicate.NOT_COMPUTED)
    code, out = run(capsys, "verify", "--list", "--table", "IV")
    assert code == 0 and "\nclaims[35]{id,value,page}:\n" in out
    assert "mm2017-IV-leverage_1.5-abs_dw," in out and "by_table" not in out


def test_list_is_short_by_default_and_says_how_to_get_the_rest(capsys):
    code, out = run(capsys, "verify", "--list")
    assert code == 0 and "\ncount: 404\n" in out and "\nby_table[7]{table,claims}:\n" in out
    assert "\nclaims_shown: 10 of 404; the first of all\n" in out
    assert "\nclaims[10]{id,value,page}:\n" in out and "ff-axi verify --list --full" in out
    assert len(out) < 2000
    code, out = run(capsys, "verify", "--list", "--table", "I", "--fields", "column,statistic")
    assert code == 0 and "\nclaims[90]{id,value,page,column,statistic}:\n" in out
    for argv, message in (
        (("--list", "--fields", "nope"), "unknown field 'nope'"),
        (("--list", "--full", "--fields", "page"), "drop --fields"),
        (("mm2017-I-A-Mkt-alpha", "--full"), "--full needs --list"),
    ):
        code, out = run(capsys, "verify", *argv)
        assert code == 2 and message in out, argv


# ----------------------------------------------------------------- outcomes


def test_pass_and_fail_on_the_required_files(capsys, synthetic):
    code, out = run(capsys, "verify", PASSING)
    assert code == 0 and out.startswith("vintage: 201509\nsource: ")
    s = scalars(out)
    assert (s["outcome"], s["published"], s["reproduced"]) == ("pass", "1065", "1065")
    assert (s["diff"], s["reason"], s["page"], s["exit"]) == ("0", "null", "1619", "0")
    for id in ("ff3_daily_201509", "ff3_monthly_201509"):
        pin = replicate.PINNED[id]
        assert out.count(pin.sha256) == 2 and pin.url in out
    assert "mom_daily" not in out
    assert run(capsys, "verify", PASSING) == (code, out)

    code, out = run(capsys, "verify", FAILING)
    s = scalars(out)
    assert code == 5 and s["outcome"] == "fail" and s["exit"] == "5"
    assert s["reason"] == "revision_sized" and s["detail"] == replicate.REASONS["revision_sized"]
    assert float(s["diff"]) == pytest.approx(float(s["reproduced"]) + 0.58, abs=1e-9)


@pytest.mark.parametrize("vintage", ["pinned", "current"])
def test_not_replicable_comes_first_and_reads_nothing(capsys, synthetic, monkeypatch, vintage):
    monkeypatch.setattr(claims, "compute", lambda *a: pytest.fail("a computation"))
    code, out = run(capsys, "verify", "mm2017-I-A-ROE-alpha", "--vintage", vintage)
    s = scalars(out)
    assert code == 5 and s["outcome"] == "not replicable" and s["published"] == "5.48"
    assert s["reproduced"] == s["diff"] == "null"
    assert s["reason"] == "hxz_2015_vintage_not_archived" and s["detail"]
    assert s["vintage"] == s["required_vintage"] == "not available"
    assert "\nrequired_inputs[0]" in out and "\ninputs[0]" in out


def test_current_files_give_vintage_differs(capsys, both, synthetic):
    _, table = run(
        capsys, "replicate", "moreira-muir", "--table", "I", "--vintage", "current", "--full"
    )
    current = {(r[1], r[3], r[4]): (r[9], r[10]) for r in rows_of(table, 13)}
    # The second one has the published value on these files too, which must not matter.
    for id, key in ((FAILING, ("A", "SMB", "alpha")), (PASSING, ("A", "Mkt", "N"))):
        code, out = run(capsys, "verify", id, "--vintage", "current")
        s = scalars(out)
        assert code == 6 and s["outcome"] == "vintage differs" and s["exit"] == "6"
        assert (s["reproduced"], s["diff"]) == current[key]
        assert (s["vintage"], s["required_vintage"]) == ("202610", "201509")
        assert s["reason"] == "inputs_differ"
        used = out[out.index("\ninputs[2]") :]
        assert "\n  ff3-daily,202610," in used and "\n  ff3,202610," in used


def test_bab_claims_are_not_computed_on_either_vintage(capsys, both, synthetic):
    for vintage in ("pinned", "current"):
        code, out = run(capsys, "verify", "mm2017-I-A-BAB-alpha", "--vintage", vintage)
        s = scalars(out)
        assert code == 5 and s["outcome"] == "not replicable" and s["reproduced"] == "null"
        assert s["reason"] == replicate.BAB_REASON
        assert s["vintage"] == s["required_vintage"] == "not available"


def test_other_pinned_files_than_the_claim_requires_are_a_vintage_difference(capsys, pinned_site):
    """The committed claims name the real files, and this run uses the synthetic ones."""
    code, out = run(capsys, "verify", PASSING)
    assert code == 6 and scalars(out)["outcome"] == "vintage differs"


@pytest.mark.parametrize("table", replicate.TABLES)
def test_verify_equals_the_row_of_replicate(capsys, synthetic, table):
    _, out = run(capsys, "replicate", "moreira-muir", "--table", table, "--full")
    rows = [r for r in rows_of(out, 10) if r[6] != "null"]
    by_key = {tuple(r[:2]) + tuple(r[3:5]): r for r in rows}
    chosen = [
        (c, t)
        for c, t in claims.load_claims()
        if (t.table, t.panel, t.column, t.statistic) in by_key
    ]
    assert len(chosen) == len(rows)
    for c, t in (chosen[0], chosen[-1]):
        r = by_key[t.table, t.panel, t.column, t.statistic]
        code, text = run(capsys, "verify", c["id"])
        s = scalars(text)
        assert s["outcome"] == r[8].lower() and code == (0 if r[8] == "PASS" else 5)
        assert [s["published"], s["reproduced"], s["diff"], s["reason"]] == [*r[5:8], r[9]]


# ------------------------------------------------------------------- errors


def test_unknown_id_and_usage_errors(capsys, synthetic):
    code, out = run(capsys, "verify", "mm2017-I-A-mkt-alpha")
    assert code == 3 and "\ncode: unknown_claim\n" in out
    assert "verify --list" in out and "similar: mm2017-I-A-Mkt-alpha" in out
    for argv in (
        *((), (PASSING, "--list"), (PASSING, "--table", "I"), ("--table", "I")),
        *(("--list", "--vintage", "current"), ("--list", "--refresh"), ("--list", "--table", "X")),
        (PASSING, "--vintage", "201406"),
    ):
        code, out = run(capsys, "verify", *argv)
        assert code == 2 and "\ncode: usage\n" in out, argv


@pytest.mark.parametrize("vintage", ["pinned", "current"])
def test_a_damaged_pinned_file_gives_no_outcome(capsys, both, synthetic, vintage):
    run(capsys, "verify", PASSING)
    victim = pinned.pinned_path(replicate.PINNED["ff3_daily_201509"])
    victim.write_bytes(victim.read_bytes() + b"x")
    code, out = run(capsys, "verify", PASSING, "--vintage", vintage)
    assert code == 4 and "\ncode: checksum_mismatch\n" in out and "outcome" not in out
    assert run(capsys, "verify", PASSING, "--vintage", vintage, "--refresh")[0] in (0, 6)


def test_a_missing_current_file_gives_no_outcome(capsys, both, synthetic):
    (both / "F-F_Research_Data_Factors_CSV.zip").unlink()
    code, out = run(capsys, "verify", PASSING, "--vintage", "current")
    assert code == 4 and "\ncode: download_failed\n" in out and "outcome" not in out


def test_real_files_give_the_golden_status():
    pins = [p for pair in replicate.pins_for_tables(("I",)).values() for p in pair]
    if not all(pinned.pinned_path(p).exists() for p in pins):
        pytest.skip("pinned files not cached; run `ff-axi replicate moreira-muir --table I`")
    text, code = claims.verify("mm2017-I-A-Mkt-alpha")
    s = scalars(text)
    assert code == 0 and (s["outcome"], s["reproduced"], s["diff"]) == ("pass", "4.86", "0")
    text, code = claims.verify(FAILING)
    assert code == 5 and scalars(text)["outcome"] == "fail"
