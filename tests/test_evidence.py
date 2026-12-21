"""The drafts, the arithmetic on printed numbers, and the extension of Tables IV and V."""

import numpy as np
import pytest
from conftest import run_cli as run
from test_extension import PAPER_END, needs_current_files, shocked, synthetic, toon_table
from test_integrity import needs_real_files
from test_report import Tables, markdown_tables, write

from ff_axi import evidence, replicate, report, report_sections
from ff_axi import extension_timing as xt
from ff_axi.figures import utility_figure
from ff_axi.moreira_muir import FamilyData, ols
from ff_axi.paper_volmanage import paper_volmanage
from ff_axi.timing import CAPS, STRATEGIES, fit_ar, forecast_variance, lag_matrix

# ------------------------------------------------------------ printed numbers


def test_printed_interval():
    i = evidence.printed("9.47")
    assert (i.low, i.high) == pytest.approx((9.465, 9.475))
    n = evidence.printed("996")
    assert (n.low, n.high) == (995.5, 996.5)


def test_printed_volatility_holds_for_a_real_regression():
    rng = np.random.default_rng(0)
    f = rng.normal(0.6, 5, 4000)
    y = f * rng.uniform(0.2, 2, f.size)
    y *= f.std(ddof=1) / y.std(ddof=1)
    fit = ols(12 * y, 12 * f)
    i = evidence.printed_volatility(f"{fit.rmse():.2f}", f"{fit.r2:.2f}")
    assert i.low <= np.sqrt(12) * f.std(ddof=1) <= i.high
    mean = evidence.printed_market_mean(
        f"{12 * y.mean():.2f}", f"{fit.coef[0]:.2f}", f"{fit.coef[1]:.2f}"
    )
    assert mean.low <= 12 * f.mean() <= mean.high


def test_the_contradictions_in_the_paper_are_proven_from_the_page():
    got = evidence.contradictions()
    assert len(got) == 3 and all(c.proven for c in got)
    # every number used is a published one
    published = {str(t.published) for t in replicate.read_targets()}
    assert {"51.39", "0.37", "9.47", "4.86", "0.61", "0.42", "0.52", "0.34"} <= published
    consistent = evidence.Contradiction("x", evidence.Interval(0.41, 0.43), "0.42", "")
    assert not consistent.proven


def test_paper_causes_name_failing_cells_with_a_group():
    for code in replicate.PAPER_CAUSES.values():
        assert code in replicate.REASONS and code in report.FAIL_GROUPS


@needs_real_files
def test_three_lags_give_the_authors_own_column():
    data = replicate.load_families({"ff3": replicate.table_one_pins()["ff3"]})["ff3"]
    three = evidence.forecast_statistics(data, "ar3_log_variance")
    one = evidence.forecast_statistics(data, "ar1_log_variance")
    for s, text in evidence.DRAFT_FORECAST.items():
        assert report_sections._rounded(three[s], text) == text, s
    assert [
        s for s, t in evidence.DRAFT_FORECAST.items() if report_sections._rounded(one[s], t) == t
    ] == ["beta_se"]


@needs_real_files
def test_full_sample_weights_cannot_give_the_printed_portfolios():
    r = replicate.compute(None)
    e = report_sections.build_evidence({k: v for k, v in r.data.items() if k != "bab"}, r)
    assert [row[0] for row in e.weights.rows] == ["FF3", "FF3 Mom", "FF5", "FF5 Mom"]
    assert {row[-1] for row in e.weights.rows} == {"no"}
    shown = {row[0]: row[1:4] for row in e.weights.rows}
    reason = replicate.REASONS["mve_weights_differ"]
    low, high = shown["FF3 Mom"][0].split(" to ")
    assert f"{low} to {high}" in " ".join(reason.split())
    assert all(v in reason for v in shown["FF3 Mom"][1:])
    reason = replicate.REASONS["mve_weights_from_last_subsample"]
    assert shown["FF3"][0] in " ".join(reason.split()) and shown["FF3"][1] in reason


# ------------------------------------------------------------ state of the replication


def test_state_table_counts_the_cells(capsys, report_site, tmp_path):
    _, _, md, page = write(capsys, tmp_path)
    r = replicate.compute(None)
    for tables in (markdown_tables(md), Tables(page).tables):
        ((_, grid),) = [(h, t) for h, t in tables if h == report.STATE_HEADING]
        header, *rows = grid
        assert header == report_sections.STATE_HEADER and len(rows) == 14
        certainty = {k: g[0] for k, g in report.FAIL_GROUPS.items()}
        for row, name in zip(rows, replicate.TABLES, strict=False):
            own = [c for c in r.cells if c.target.table == name]
            passed = sum(c.status == "PASS" for c in own)
            failed = [c for c in own if c.status == "FAIL"]
            assert row[0] == f"Table {name}"
            assert row[2:5] == [str(passed + len(failed)), str(passed), str(len(failed))]
            assert row[8:11] == [
                str(sum(certainty[c.reason] == k for c in failed))
                for k in ("proven", "likely", "unknown")
            ]
        assert [row[0] for row in rows[7:]] == [f"Figure {i}" for i in range(1, 8)]
        for row in rows[7:]:
            if row[2] != "by eye":
                assert int(row[3]) + int(row[4]) == int(row[2])
                assert sum(map(int, row[8:11])) == int(row[4])
    for text in (md, page):
        for heading in (report.FIGURES_HEADING, report.EVIDENCE_HEADING):
            assert heading in text or heading.replace("'", "&#x27;") in text
    assert page.count('role="img"') == 8  # six figures, Figure 4 extended, the growth chart


# ------------------------------------------------------------ extension of Tables IV and V


@pytest.fixture(scope="module")
def base():
    return synthetic()


@pytest.fixture(scope="module")
def extended(base):
    return xt.extend_timing(FamilyData(base[1], base[0]))


def test_rows_and_periods(extended):
    assert len(extended.rows) == 15 and len(extended.utility) == 3
    for name in STRATEGIES:
        paper = extended.get(name, "paper", "full_sample_c")
        assert paper.months[-1] == PAPER_END
        assert extended.get(name, "full", "full_sample_c").months[-1] > PAPER_END
        real = extended.get(name, "full", "expanding_c")
        assert (
            real.months[0] == extended.get("realized_variance", "full", "full_sample_c").months[36]
        )


def test_baseline_equals_the_table_one_construction(base, extended):
    for period, scaling, mode, end in (
        ("paper", "full_sample_c", "full", PAPER_END),
        ("full", "full_sample_c", "full", None),
        ("full", "expanding_c", "expanding", None),
    ):
        run_ = paper_volmanage("Mkt-RF", *base, mode, None, end)
        row = extended.get("realized_variance", period, scaling)
        np.testing.assert_array_equal(row.months, run_.months)
        assert row.performance["alpha"] == pytest.approx(run_.fit.coef[0])
        assert row.performance["alpha_se"] == pytest.approx(run_.fit.se_hc1[0])


def test_paper_rows_do_not_see_later_months(base, extended):
    changed = shocked(*base, PAPER_END + 1)
    again = xt.extend_timing(FamilyData(changed[1], changed[0]))
    for name in STRATEGIES:
        a, b = (x.get(name, "paper", "full_sample_c") for x in (extended, again))
        assert a.costs == b.costs and a.performance == b.performance and a.net_t == b.net_t


@pytest.mark.parametrize("t", [40, 200])
def test_expanding_weights_use_nothing_from_month_t_on(t):
    rng = np.random.default_rng(1)
    f, rv = rng.normal(0.5, 4, 260), np.exp(rng.normal(0, 0.7, 260))
    before = xt.expanding_weights(f, rv)
    f2, rv2 = f.copy(), rv.copy()
    f2[t:], rv2[t + 1 :] = 30.0, 50.0  # the return of t, and every variance after RV_(t-1)
    after = xt.expanding_weights(f2, rv2)
    assert before.keys() == STRATEGIES.keys()
    for name, w in before.items():
        assert np.isnan(w[:36]).all() and not np.isnan(w[36:]).any()
        np.testing.assert_array_equal(w[: t + 1], after[name][: t + 1])


def test_caps_and_three_lag_forecast():
    rng = np.random.default_rng(2)
    f, rv = rng.normal(0.5, 4, 120), np.exp(rng.normal(0, 0.7, 120))
    w = xt.expanding_weights(f, rv)
    for name, cap in CAPS.items():
        np.testing.assert_array_equal(w[name], np.minimum(w["realized_variance"], cap))
    months = np.arange(120)
    lags = lag_matrix({m - 1: v for m, v in enumerate(rv)}, months, 3)
    expected = forecast_variance(lags, fit_ar(rv, "ar3_log_variance"))
    np.testing.assert_allclose(xt.expected_variance(rv), expected)


def test_net_alpha_t():
    rng = np.random.default_rng(4)
    f, w = rng.normal(0.5, 4, 200), rng.uniform(0.2, 2, 200)
    free = ols(12 * w * f, 12 * f)
    assert xt.net_alpha_t(w, f, 0) == pytest.approx(free.coef[0] / free.se_hc1[0])
    net = w * f - 0.10 * np.abs(np.diff(w, prepend=w[0]))
    paid = ols(12 * net, 12 * f)
    assert xt.net_alpha_t(w, f, 10) == pytest.approx(paid.coef[0] / paid.se_hc1[0])


def verdict(costs, ts):
    row = xt.TimingRow(
        *("full", "expanding_c", "realized_variance", np.array([0])),
        {f"alpha_{b}bps": c for b, c in zip((1, 10, 14), costs, strict=True)}
        | {"breakeven_bps": 40.0},
        {"alpha": 4.0, "alpha_se": 1.0},
        dict(zip((1, 10, 14), ts, strict=True)),
    )
    return xt.cost_verdict(row)


def test_cost_verdict_follows_the_numbers():
    assert "it survives all three costs" in verdict((4, 3, 2), (3, 2.5, 2))
    assert "distinguishable from zero at 1 bps only" in verdict((4, 3, 2), (2.2, 1.8, 1.6))
    assert "at none of them" in verdict((1, 0.5, 0.1), (1, 0.5, 0.1))
    assert "it does not survive" in verdict((1, 0.1, -0.3), (2, 0.1, -0.3))


def test_extension_prints_the_tables(capsys, pinned_site, extension_site):
    code, out = run(capsys, "replicate", "moreira-muir", "--extend")
    assert code == 0
    for name, rows in (
        *(("table_IV_extended", 15), ("table_V_panel_A_extended", 15)),
        *(("figure_4_extended", 3), ("figure_4_gain_pct", 15)),
    ):
        got = toon_table(out, name)
        assert len(got) == rows
        for r in got:
            if "look_ahead" in r:
                assert r["look_ahead"] == str(r["scaling"] == "full_sample_c").lower()
    section = out[out.index("\ntable_IV_extended") :]
    assert "PASS" not in section and "FAIL" not in section


@needs_real_files
@needs_current_files
def test_real_paper_rows_stay_near_the_pinned_ones():
    """The paper's months on today's files against the replication on the archived ones."""
    r = replicate.compute("IV")
    from ff_axi import extension

    ext = extension.build(replicate.compute(None))
    for c in r.cells:
        row = ext.timing.get(c.target.column, "paper", "full_sample_c")
        now = row.costs[c.target.statistic]
        assert now == pytest.approx(float(c.reproduced), abs=0.06, rel=0.02), c.target


def test_utility_figure_takes_one_constant_per_month():
    f, rv = np.array([1.0, -2.0, 3.0, 2.0]), np.array([1.0, 2.0, 3.0, 4.0])
    c = np.array([2.0, 2.1, 2.2, 2.3])
    assert utility_figure(f, rv, c).relative["equal_volatility"] == pytest.approx(c / rv)
