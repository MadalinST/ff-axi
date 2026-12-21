"""`replicate moreira-muir --extend`: an extension, not a replication. Offline on synthetic files."""

import csv
import hashlib
import importlib.util
import io
import re
import subprocess
import sys

import numpy as np
import pytest
from conftest import _days, _ints
from conftest import run_cli as run
from test_integrity import needs_real_files

from ff_axi import cli, data, extension, replicate
from ff_axi.data import DailyTable, Table, month_index, month_label
from ff_axi.report import EXTENSION_HEADING

CHECK = replicate.targets_path().with_name("check_extension.py")
_spec = importlib.util.spec_from_file_location("check_extension", CHECK)
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)

LABEL = "EXTENSION, NOT A REPLICATION"
PAPER_END = month_index(2015, 4)
LAST = month_index(2017, 12)


def synthetic(seed=1):
    """One factor, daily and monthly, 1963-07 to 2017-12, with calm and wild stretches."""
    rng = np.random.default_rng(seed)
    days = _days("1963-07-01", "2018-01-01")
    vol = 0.6 + 0.9 * np.abs(np.sin(np.arange(days.size) / 700))
    daily = np.round(rng.normal(0.03, 1.0, days.size) * vol, 3)
    months = np.arange(np.datetime64("1963-07"), np.datetime64("2018-01"))
    monthly = np.round(rng.normal(0.6, 4.0, months.size), 2)
    return (
        Table("202610", "CRSP", ("Mkt-RF",), month_index(1963, 7), monthly[:, None]),
        DailyTable("202610", "CRSP", ("Mkt-RF",), np.array(_ints(days)), daily[:, None]),
    )


def shocked(table, daily, first, last=10**9):
    """The same data with every return of the months first..last replaced by large ones."""
    values = table.values.copy()
    at = np.arange(table.first_month, table.first_month + len(values))
    values[(at >= first) & (at <= last)] = 17.0
    days = daily.values.copy()
    days[(daily.months >= first) & (daily.months <= last)] *= -5
    return (
        Table(table.vintage, table.source, table.factors, table.first_month, values),
        DailyTable(daily.vintage, daily.source, daily.factors, daily.dates, days),
    )


def rows_of(table, daily, after_paper=True):
    got = extension.factor_results("Mkt", table, daily, after_paper)
    return {(r.period, r.scaling): r for r in got}


@pytest.fixture(scope="module")
def base():
    return synthetic()


def test_sample_splits(base):
    rows = rows_of(*base)
    paper, after = rows["paper", "full_sample_c"], rows["after_paper", "full_sample_c"]
    full = rows["full", "full_sample_c"]
    assert paper.first == month_index(1963, 8) and paper.last == PAPER_END
    assert after.first == PAPER_END + 1 and after.last == LAST
    assert (full.first, full.last) == (paper.first, after.last)
    assert paper.n + after.n == full.n
    for scaling in ("fixed_c_paper_end", "expanding_c"):
        assert (rows["after_paper", scaling].first, rows["after_paper", scaling].last) == (
            after.first,
            after.last,
        )
    expanding = rows["full", "expanding_c"]
    assert expanding.first == paper.first + extension.MIN_HISTORY and expanding.last == LAST
    for r in rows.values():
        assert (np.diff(r.run.months) == 1).all() and r.n == r.run.months.size == r.fit.n
    assert [r.short for r in (paper, after, full)] == [False, True, False]


def test_default_is_the_papers_months_and_the_full_period_only(base):
    rows = rows_of(*base, after_paper=False)
    assert set(rows) == {
        ("paper", "full_sample_c"),
        ("full", "full_sample_c"),
        ("full", "expanding_c"),
    }
    assert {(p, s) for p, s, *_ in extension.CUTS} == set(rows)
    paper, full = rows["paper", "full_sample_c"], rows["full", "full_sample_c"]
    assert full.first == paper.first and paper.last == PAPER_END and full.last == LAST
    # the full period contains every month of the paper: the paper's months are its first ones
    assert full.n > paper.n and (full.run.months[: paper.n] == paper.run.months).all()
    # the same rows come out with the option; it only adds the after-paper ones
    more = rows_of(*base)
    assert set(more) - set(rows) == {(p, s) for p, s, *_ in extension.AFTER_CUTS}
    for key, r in rows.items():
        assert more[key].alpha == r.alpha and more[key].sharpe_managed == r.sharpe_managed


def test_formulas_equal_an_independent_recomputation(base):
    table, daily = base
    monthly = {table.first_month + i: float(v) for i, v in enumerate(table.values[:, 0])}
    days = {int(d): float(v) for d, v in zip(daily.dates, daily.values[:, 0], strict=True)}
    mine = check.factor_rows(monthly, days)
    rows = rows_of(table, daily)
    assert set(rows) == set(mine) == {(p, s) for p, s, *_ in extension.CUTS + extension.AFTER_CUTS}
    for key, r in rows.items():
        theirs = mine[key]
        got = {
            "alpha": r.alpha,
            "alpha_se": r.alpha_se,
            "beta": r.beta,
            "beta_se": r.beta_se,
            "R2": r.fit.r2,
            "N": r.n,
            "c": r.c,
            "sharpe_original": r.sharpe_raw,
            "sharpe_managed": r.sharpe_managed,
        }
        for name, value in got.items():
            assert value == pytest.approx(theirs[name], rel=1e-9), (key, name)
        assert (month_label(r.first), month_label(r.last)) == (theirs["first"], theirs["last"])


def test_hand_checked_constant_and_weight():
    """c is std(f) / std(f / RV_(t-1)), and the weight of month t is c / RV_(t-1)."""
    table, daily = synthetic(seed=3)
    r = rows_of(table, daily)["paper", "full_sample_c"]
    f = r.run.raw
    lagged = r.run.c[0] / r.run.weight
    every = table.values[: month_index(2015, 5) - table.first_month, 0]  # months to 2015-04
    assert r.c == pytest.approx(every.std(ddof=1) / (f / lagged).std(ddof=1))
    days = daily.values[:, 0][daily.months == r.run.months[100] - 1]
    assert lagged[100] == pytest.approx(days.var(ddof=1))
    np.testing.assert_allclose(r.run.managed, r.run.weight * f)
    # the regression is of 12 x managed on 12 x raw
    assert r.beta == pytest.approx(np.cov(r.run.managed, f)[0, 1] / f.var(ddof=1))


@pytest.mark.parametrize("only_that_month", [False, True])
def test_investable_versions_use_nothing_from_month_t_or_later(base, only_that_month):
    t = month_index(2016, 6)
    new_table, new_daily = shocked(*base, t, t if only_that_month else 10**9)
    old, new = rows_of(*base), rows_of(new_table, new_daily)
    for key in (("after_paper", "expanding_c"), ("full", "expanding_c")):
        a, b = old[key].run, new[key].run
        np.testing.assert_array_equal(a.months, b.months)
        before, upto = a.months < t, a.months <= t
        np.testing.assert_array_equal(a.managed[before], b.managed[before])
        np.testing.assert_array_equal(a.weight[upto], b.weight[upto])
        np.testing.assert_array_equal(a.c[upto], b.c[upto])
        assert not np.array_equal(a.managed[a.months == t], b.managed[b.months == t])
    fixed_old, fixed_new = (
        old["after_paper", "fixed_c_paper_end"],
        new["after_paper", "fixed_c_paper_end"],
    )
    paper_c = old["paper", "full_sample_c"].c
    assert (fixed_old.run.c == paper_c).all() and (fixed_new.run.c == paper_c).all()
    before = fixed_old.run.months < t
    np.testing.assert_array_equal(fixed_old.run.managed[before], fixed_new.run.managed[before])
    # the paper's months do not see the months after them
    for key in (("paper", "full_sample_c"),):
        np.testing.assert_array_equal(old[key].run.managed, new[key].run.managed)
        assert old[key].c == new[key].c
    # the test can fail: the paper's own constant of the later months does look ahead
    assert old["after_paper", "full_sample_c"].c != new["after_paper", "full_sample_c"].c
    assert old["full", "full_sample_c"].c != new["full", "full_sample_c"].c


def test_fixed_c_is_the_papers_c_and_changes_with_nothing_later(base):
    rows = rows_of(*base)
    fixed, own = rows["after_paper", "fixed_c_paper_end"], rows["after_paper", "full_sample_c"]
    assert fixed.c == rows["paper", "full_sample_c"].c != own.c
    # a constant scale leaves the t-statistic and the Sharpe ratio of the managed factor alone
    assert fixed.alpha_t == pytest.approx(own.alpha_t) and fixed.sharpe_managed == pytest.approx(
        own.sharpe_managed
    )
    assert fixed.alpha / own.alpha == pytest.approx(fixed.c / own.c)


@pytest.mark.parametrize(
    ("alpha", "se", "word"),
    [
        (1.0, 1.0, "not distinguishable from zero"),
        (1.95, 1.0, "not distinguishable from zero"),
        (-1.95, 1.0, "not distinguishable from zero"),
        (1.96, 1.0, "positive, distinguishable from zero"),
        (-2.5, 1.0, "negative, distinguishable from zero"),
    ],
)
def test_alpha_wording_follows_the_t_statistic(alpha, se, word):
    assert extension.reading(alpha, se) == word


# ----------------------------------------------------------------------------- the command


def toon_table(out, name):
    lines = out.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith(f"{name}["))
    cols = lines[start].split("{")[1].split("}")[0].split(",")
    rows = []
    for ln in lines[start + 1 :]:
        if not ln.startswith("  "):
            break
        rows.append(dict(zip(cols, next(csv.reader(io.StringIO(ln.strip()))), strict=True)))
    return rows


def block(out, name):
    """The `key: value` lines under a key, as a dict."""
    lines = out.splitlines()
    start = lines.index(f"{name}:")
    got = {}
    for ln in lines[start + 1 :]:
        if not ln.startswith("  "):
            break
        key, _, value = ln.strip().partition(": ")
        got[key] = value
    return got


@pytest.fixture
def extended(capsys, pinned_site, extension_site):
    code, out = run(capsys, "replicate", "moreira-muir", "--extend")
    assert code == 0
    return out


@pytest.fixture
def after_paper(capsys, pinned_site, extension_site):
    code, out = run(capsys, "replicate", "moreira-muir", "--extend", "--after-paper")
    assert code == 0
    return out


def test_output_is_labelled_and_has_no_pass_or_fail(capsys, extended):
    assert extended.startswith(f'extension: "{LABEL}.')
    assert "It has no pass or fail" in extended
    assert "\nexit:" not in extended and "\nresult:" not in extended and "cells[" not in extended
    assert "vintage: 202610\n" in extended
    assert "paper_sample_end: 2015-04\nlatest_month: 2017-12\n" in extended
    assert "\nlook_ahead: " in extended and "\nreading_rule: " in extended


def test_counts_are_those_of_the_real_replication(capsys, extended):
    code, plain = run(capsys, "replicate", "moreira-muir", "--full")
    assert code == 5
    summary = block(plain, "summary")
    shown = block(extended, "replication")
    assert (shown["cells"], shown["computable"]) == (summary["cells"], summary["computed"])
    assert shown["match"] == summary["passed"] and shown["differ"] == summary["failed"]
    assert shown["not_replicable"] == summary["not_replicable"]
    for word in (summary["passed"], summary["failed"], summary["not_replicable"]):
        assert word in shown["note"]


def test_results_cover_every_factor_and_the_two_periods(extended):
    rows = toon_table(extended, "results")
    assert len(rows) == 18 and "alpha_vs_paper_t" not in rows[0]
    assert {r["factor"] for r in rows} == set(replicate.FACTORS)
    assert {(r["period"], r["scaling"]) for r in rows} == {
        ("paper", "full_sample_c"),
        ("full", "full_sample_c"),
        ("full", "expanding_c"),
    }
    for r in rows:
        assert r["look_ahead"] == ("true" if r["scaling"] == "full_sample_c" else "false")
        assert r["short_sample"] == "false"
        t = float(r["alpha_t"])
        assert (abs(t) < 1.96) == (r["alpha_reading"] == "not distinguishable from zero"), r
    for column in ("N", "alpha", "alpha_se", "beta", "R2", "sharpe_original", "sharpe_managed"):
        assert all(r[column] not in ("", "null") for r in rows)
    for f in replicate.FACTORS:
        paper = next(r for r in rows if (r["factor"], r["period"]) == (f, "paper"))
        full = next(
            r
            for r in rows
            if r["factor"] == f and r["scaling"] == "full_sample_c" and r["period"] == "full"
        )
        assert full["first"] == paper["first"] and full["last"] == "2017-12"
        assert int(full["N"]) > int(paper["N"])


def test_nothing_after_the_paper_only_is_in_the_default_output(extended):
    shown = extended[: extended.index("\nhelp")]  # the help ends with one line naming the option
    for word in ("after_paper", "after-paper", "alpha_vs_paper_t", "fixed_c_paper_end"):
        assert word not in shown
    assert extended.count("--after-paper") == 1
    assert not re.search(r"\d of \d factors", extended)
    assert "for the other" not in extended
    assert "months after the paper" not in extended.split("findings[")[1].split("inputs[")[0]


def test_findings_are_the_full_period_with_the_change_from_the_papers_months(extended):
    items = [ln[4:].strip('"') for ln in extended.splitlines() if ln.startswith("  - ")]
    start = next(i for i, ln in enumerate(items) if ln.startswith("Full period"))
    texts = items[start : start + 7]
    assert "not an independent test of the paper" in texts[0] and "before trading costs" in texts[0]
    rows = {(r["factor"], r["period"], r["scaling"]): r for r in toon_table(extended, "results")}
    for text, f in zip(texts[1:], replicate.FACTORS, strict=True):
        assert text.startswith(f"{f}: over the full period (")
        full, paper = rows[f, "full", "full_sample_c"], rows[f, "paper", "full_sample_c"]
        exp = rows[f, "full", "expanding_c"]
        for r in (full, paper, exp):
            assert (
                f"alpha {float(r['alpha']):.2f} percent a year (s.e. {float(r['alpha_se']):.2f}, t {float(r['alpha_t']):.2f})"
                in text
            )
            assert f"N {r['N']}" in text
        assert "Change from the paper's period to the full period: alpha " in text
        d = float(full["alpha"]) - float(paper["alpha"])
        shown = float(re.search(r"alpha ([+-]\d+\.\d+) percent a year, Sharpe", text).group(1))
        assert shown == pytest.approx(d, abs=0.0101)  # the table is rounded, the text is not
        assert (
            f"Sharpe ratio, original against managed: {float(full['sharpe_original']):.2f} against"
            in text
        )


def test_the_after_paper_option_adds_those_months_and_changes_nothing_else(extended, after_paper):
    rows = toon_table(after_paper, "results")
    assert len(rows) == 36
    base_rows = toon_table(extended, "results")
    got = {(r["factor"], r["period"], r["scaling"]): r for r in rows}
    for r in base_rows:
        mine = got[r["factor"], r["period"], r["scaling"]]
        assert all(mine[k] == v for k, v in r.items())
    for r in rows:
        assert r["look_ahead"] == ("true" if r["scaling"] == "full_sample_c" else "false")
        assert (r["short_sample"] == "true") == (r["period"] == "after_paper")
        assert (r["alpha_vs_paper_t"] != "null") == (
            (r["period"], r["scaling"]) == ("after_paper", "full_sample_c")
        )
    assert "periods:\n" in after_paper and "after_paper:" in after_paper
    assert "fixed_c_paper_end" in after_paper
    text = "\n".join(
        ln for ln in after_paper.splitlines() if ln.startswith("  - ") and "alpha" in ln
    )
    assert "short sample" in text and re.search(r"After the paper, \d of 6 factors", text)
    assert "--after-paper" not in toon_block_help(after_paper)


def toon_block_help(out):
    return out[out.index("\nhelp") :]


def test_after_paper_needs_extend(capsys, tmp_path, monkeypatch):
    monkeypatch.setenv("FF_AXI_CACHE_DIR", str(tmp_path / "cache"))
    for more in (("--table", "I"), ()):
        code, out = run(capsys, "replicate", "moreira-muir", "--after-paper", *more)
        assert code == 2 and "\ncode: usage\n" in out and "--after-paper needs --extend" in out
    code, out = run(
        capsys, "replicate", "moreira-muir", "--table", "I", "--vintages", "201509", "--after-paper"
    )
    assert code == 2 and "--after-paper" in out
    assert not (tmp_path / "cache").exists()


def test_paper_period_is_next_to_the_published_values(extended):
    rows = toon_table(extended, "paper_period_vs_published")
    assert len(rows) == 42
    targets = {
        (t.column, t.statistic): t.published
        for t in replicate.read_targets()
        if (t.table, t.panel) == ("I", "A")
    }
    for r in rows:
        assert float(r["published"]) == float(targets[r["factor"], r["statistic"]])
        assert r["replication_status"] in ("PASS", "FAIL")


def test_factors_without_a_current_source_stay_out_with_a_reason(extended):
    rows = {r["factor"]: r for r in toon_table(extended, "not_extended")}
    assert set(rows) == {"BAB", "FX", "ROE", "IA"}
    assert rows["BAB"]["reason"] == "not covered: its data is not from the French library"
    assert all(r["reason"] for r in rows.values())
    assert not {"BAB", "FX", "ROE", "IA"} & {r["factor"] for r in toon_table(extended, "results")}


def test_inputs_carry_release_and_file_hashes(extended, extension_site):
    rows = toon_table(extended, "inputs")
    current = [r for r in rows if r["role"] == "current"]
    assert len(current) == 6 and {r["vintage"] for r in current} == {"202610"}
    for r in current:
        name = r["url"].rsplit("/", 1)[-1]
        assert r["sha256"] == hashlib.sha256((extension_site / name).read_bytes()).hexdigest()
    assert {r["role"] for r in rows} == {"current", "pinned"} and len(rows) == 12


def test_findings_never_call_an_indistinct_alpha_present_or_gone(extended):
    text = "\n".join(ln for ln in extended.splitlines() if ln.startswith("  - ") and "alpha" in ln)
    assert "not distinguishable from zero" in text
    for word in (" gone", "disappear", "still works", "stopped working", "no longer works"):
        assert word not in text


def test_help_and_usage_say_extension_not_replication(capsys):
    with pytest.raises(SystemExit):
        cli.main(["replicate", "--help"])
    help_text = " ".join(capsys.readouterr().out.split())
    assert "extension, not a replication" in help_text and "no pass or fail" in help_text
    assert "not built" not in help_text and "gate_not_passed" not in help_text
    assert "--after-paper" in help_text and "full period" in help_text


@pytest.mark.parametrize(
    "more",
    [
        ("--table", "I"),
        ("--vintage", "current"),
        ("--vintage", "pinned"),
        ("--report",),
        ("--report-dir", "x"),
    ],
)
def test_extend_does_not_combine_with_other_modes(capsys, tmp_path, monkeypatch, more):
    monkeypatch.setenv("FF_AXI_CACHE_DIR", str(tmp_path / "cache"))
    code, out = run(capsys, "replicate", "moreira-muir", "--extend", *more)
    assert code == 2 and "\ncode: usage\n" in out and more[0] in out
    assert not (tmp_path / "cache").exists()


def test_a_missing_current_file_is_an_error_and_never_a_fallback(
    capsys, pinned_site, extension_site
):
    (extension_site / "F-F_Momentum_Factor_daily_CSV.zip").unlink()
    code, out = run(capsys, "replicate", "moreira-muir", "--extend")
    assert code == 4 and "\ncode: download_failed\n" in out and "results[" not in out


# ------------------------------------------------------------------------------- chart


def test_chart_numbers_and_drawing(capsys, pinned_site, extension_site):
    ext = extension.build(replicate.compute(None))
    series = extension.chart_series(ext)
    full, expanding = (
        ext.get("Mkt", "full", "full_sample_c").run,
        ext.get("Mkt", "full", "expanding_c").run,
    )
    np.testing.assert_array_equal(series["months"], expanding.months)
    assert series["original"][-1] == pytest.approx(np.prod(1 + expanding.raw / 100))
    assert series["managed_expanding_c"][-1] == pytest.approx(np.prod(1 + expanding.managed / 100))
    keep = np.isin(full.months, expanding.months)
    assert series["managed_full_c"][-1] == pytest.approx(np.prod(1 + full.managed[keep] / 100))
    svg = extension.chart_svg(series)
    assert svg.count("<polyline") == 3 and svg.count("stroke-dasharray") == 1
    assert "end of the paper's sample, 2015-04" in svg and "http" not in svg
    marks = [r[0] for r in extension.chart_table(series).rows]
    assert "2015-04" in marks and marks[-1] == month_label(LAST) and marks == sorted(marks)


# ------------------------------------------------------------------------------ report


def test_report_has_the_labelled_section_with_findings_and_chart(capsys, report_site, tmp_path):
    code, out = run(capsys, "replicate", "moreira-muir", "--report", "--report-dir", str(tmp_path))
    assert code == 5
    summary = block(out, "summary")
    md, page = ((tmp_path / n).read_text("utf-8") for n in ("REPORT.md", "REPORT.html"))
    counts = (
        f"{summary['passed']} of {summary['computed']} computable cells; {summary['failed']} differ"
    )
    for text in (md, page):
        assert EXTENSION_HEADING in text and LABEL in text and counts in text
        assert "What the data say, in plain language" in text
        assert "not distinguishable from zero" in text
    for text in (md, page):
        section = text[text.index(EXTENSION_HEADING) :]
        assert "after_paper" not in section and "fixed_c_paper_end" not in section
        assert (
            "not an independent test of the paper" in section and "before trading costs" in section
        )
        assert "Full period, from the start of the paper" in section
        assert not re.search(r"\d of \d factors", section)
    assert "<svg" in page and "end of the paper's sample, 2015-04" in page
    assert "<svg" not in md and "see REPORT.html" in md
    after = md[md.index(EXTENSION_HEADING) :]
    assert after.index("| factor | period |") < after.index("## What to know before reading")


# ---------------------------------------------------------------------------- real files

CURRENT = [data.DATASETS[k] for k in ("ff3", "ff3-daily", "mom", "mom-daily", "ff5", "ff5-daily")]
needs_current_files = pytest.mark.skipif(
    not all(data.zip_path(i).exists() for i in CURRENT),
    reason="current French files not cached; run `ff-axi replicate moreira-muir --vintage current`",
)


@needs_real_files
def test_readme_counts_are_the_real_ones():
    s = replicate.summarize(replicate.compute(None).cells)
    counts = f"{s['passed']} match, {s['failed']} differ, {s['not_replicable']} not replicable"
    readme = (replicate.targets_path().parents[2] / "README.md").read_text("utf-8")
    assert counts in readme and "extension, not a replication" in readme


@needs_real_files
@needs_current_files
def test_real_extension_equals_the_independent_script(capsys, tmp_path):
    code, out = run(capsys, "replicate", "moreira-muir", "--extend")
    assert code == 0
    for r in toon_table(out, "paper_period_vs_published"):
        if r["statistic"] == "N":
            assert r["latest"] == r["published"] == r["replication_201509"].removesuffix(".0")
    (tmp_path / "extend.txt").write_text(out)
    done = subprocess.run(
        [sys.executable, "-I", str(CHECK), str(data.cache_dir()), str(tmp_path / "extend.txt")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert re.search(r"mismatches: 0\b", done.stdout)
