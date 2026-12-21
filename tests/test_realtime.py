"""`voltarget` and `oos`, offline."""

import numpy as np
import pytest
from conftest import run_cli as run
from test_paper_volmanage import pair, scalars, synthetic, table

from ff_axi.moreira_muir import CHOSEN, build_managed
from ff_axi.paper_volmanage import MIN_HISTORY, managed_sample
from ff_axi.realtime import (
    AR_MODEL,
    certainty_equivalent,
    mean_variance,
    performance,
    real_time,
    scaled_weights,
    timing_variants,
)
from ff_axi.replicate import load_families, table_one_pins
from ff_axi.timing import TimingConvention, market_timing

# -------------------------------------------------------------- formulas


def test_mean_variance_and_certainty_equivalent_hand_checked():
    r = np.array([1.0, 3.0])  # mean 2%, variance 2 (%^2)
    assert mean_variance(r[:, None], 5) == pytest.approx([0.02 / 0.0002 / 5])
    assert certainty_equivalent(r, 5) == pytest.approx(12 * (2 - 5 / 2 * 0.02))
    # uncorrelated, means 1 and 2 %, variances 4/3 and 16/3 (%^2)
    two = np.array([[2.0, 4.0], [0.0, 4.0], [2.0, 0.0], [0.0, 0.0]])
    want = [0.01 / (4 / 3 * 1e-4) / 2, 0.02 / (16 / 3 * 1e-4) / 2]
    np.testing.assert_allclose(mean_variance(two, 2), want)


def test_full_sample_weights_hand_checked():
    f, rv = np.array([2.0, -2.0, 2.0, -2.0]), np.array([4.0, 4.0, 1.0, 1.0])
    w = scaled_weights(f, rv, np.sqrt)
    c = np.std(f, ddof=1) / np.std([1, -1, 2, -2], ddof=1)
    np.testing.assert_allclose(w, c / np.array([2, 2, 1, 1]))


def test_performance_hand_checked():
    f, w = np.array([1.0, -1.0, 1.0, -1.0]), np.array([2.0, 1.0, 2.0, 1.0])
    r = performance(f, w, (10,))  # managed 2, -1, 2, -1 = 0.5 + 1.5 f exactly
    assert r.alpha == pytest.approx(6) and r.abs_dw == 1 and r.appraisal is None
    assert r.net_alpha[10] == pytest.approx(6 - 12 * 0.1)
    assert r.breakeven == pytest.approx(50)  # 12 x 50 bps x 1 = 6%
    constant = performance(f + 0.1, np.full(4, 1.5), (1,))
    assert constant.breakeven is None and constant.appraisal is None


def _lagged(f, d):
    m, _ = managed_sample("F", *pair(f, d), "full")
    return m.buy_hold, m.lagged_rv


def test_expanding_weights_repeat_the_full_estimation_on_the_past():
    f, rv = _lagged(*synthetic())
    got = timing_variants(f, rv, min_history=MIN_HISTORY)
    for t in (MIN_HISTORY, 60):
        x = np.log(rv[: t + 1])  # RV up to month t-1
        b = np.cov(x[:-1], x[1:])[0, 1] / np.var(x[:-1], ddof=1)
        a = x[1:].mean() - b * x[:-1].mean()
        s = np.exp(a + b * x)
        c = np.std(f[:t], ddof=1) / np.std(f[:t] / s[:t], ddof=1)
        assert got["expected_variance"][t] == pytest.approx(c / s[t])
        c = np.std(f[:t], ddof=1) / np.std(f[:t] / rv[:t] ** 0.5, ddof=1)
        assert got["realized_vol"][t] == pytest.approx(c / rv[t] ** 0.5)
    assert np.isnan(got["no_leverage"][:MIN_HISTORY]).all()


def test_a_cap_does_not_change_c():
    f, rv = _lagged(*synthetic())
    w = timing_variants(f, rv, max_leverage=0.7)
    for name, cap in (("no_leverage", 1), ("leverage_1.5", 1.5), ("leverage_0.7", 0.7)):
        np.testing.assert_array_equal(w[name], np.minimum(w["realized_variance"], cap))
    assert len(timing_variants(f, rv, max_leverage=1.5)) == 5  # already there


def test_full_variants_equal_the_replication_code(pinned_site):
    """Same weights as Tables IV and V when those use the AR(1) that the paper names."""
    ff3 = load_families(table_one_pins())["ff3"]
    want = market_timing(ff3, timing=TimingConvention(forecast_model=AR_MODEL)).weights
    m = build_managed(ff3, "Mkt-RF", CHOSEN)
    got = timing_variants(m.buy_hold, m.lagged_rv, m.c_reference)
    assert list(got) == list(want)
    for name in want:
        np.testing.assert_allclose(got[name], want[name])


# --------------------------------------------------------- no look-ahead


def _changed_from(t):
    """Returns of month t and later, monthly and daily, replaced by others."""
    f, d = synthetic()
    f2, d2 = f.copy(), d.copy()
    f2[t:] = -3 * f2[t:] + 5
    d2[t:] = d2[t:] * 5 + np.arange(5)
    return _lagged(f, d), _lagged(f2, d2), t - 1  # the first managed month is month 1


@pytest.mark.parametrize("t", [38, 50, 78])
def test_voltarget_weight_of_month_t_ignores_month_t_and_later(t):
    old, new, i = _changed_from(t)
    a, b = (timing_variants(*x, min_history=MIN_HISTORY, max_leverage=3) for x in (old, new))
    for name in a:
        np.testing.assert_array_equal(a[name][: i + 1], b[name][: i + 1])
        assert not np.isnan(a[name][i])
    assert a["expected_variance"][i + 1] != b["expected_variance"][i + 1]  # the test can fail
    full = [timing_variants(*x)["expected_variance"][0] for x in (old, new)]
    assert full[0] != full[1]  # the full mode does look ahead


@pytest.mark.parametrize("t", [26, 50, 78])
def test_oos_position_of_month_t_ignores_month_t_and_later(t):
    old, new, i = _changed_from(t)
    a, b = (real_time(*x, 24) for x in (old, new))
    for name in ("combination", "raw_only", "managed"):
        x, y = getattr(a, name), getattr(b, name)
        np.testing.assert_array_equal(x[: i - 24 + 1], y[: i - 24 + 1])
        assert x[i - 24 + 1] != y[i - 24 + 1]


def test_real_time_positions_against_explicit_estimation():
    f, rv = _lagged(*synthetic())
    rt = real_time(f, rv, 30, gamma=4, bound=0.5)
    for t in (30, 66):
        g = f[:t] / rv[:t]
        c = np.std(f[:t], ddof=1) / np.std(g, ddof=1)
        r = np.column_stack([f[:t], c * g]) / 100
        x = np.linalg.inv(np.cov(r.T)) @ r.mean(axis=0) / 4
        want = float(np.clip(x[0] + x[1] * c / rv[t], -0.5, 0.5))
        assert rt.combination[t - 30] == pytest.approx(want)
        raw = f[:t].mean() / 100 / (f[:t].var(ddof=1) / 1e4) / 4
        assert rt.raw_only[t - 30] == pytest.approx(min(raw, 0.5))
        assert rt.managed[t - 30] == pytest.approx(c / rv[t])
    assert np.abs(rt.combination).max() <= 0.5 and rt.bounded["combination"] > 0


# --------------------------------------------------------------- commands


@pytest.mark.parametrize("c", ["full", "expanding"])
def test_voltarget_agrees_with_volmanage(capsys, site, c):
    window = ("--start", "2000-06", "--end", "2004-10")
    if c == "expanding":
        window = ("--start", "2003-04")
    code, out = run(capsys, "voltarget", "ff3", "--factor", "SMB", "--c", c, *window)
    assert code == 0 and "vintage: 202609" in out and "source: CRSP" in out
    _, paper = run(
        capsys,
        *("volmanage", "ff3", "--factor", "SMB", "--method", "moreira-muir", "--c", c, *window),
    )
    rows = {r[0]: r for r in table(out, "variants")}
    assert len(rows) == 5
    got, want = rows["realized_variance"], scalars(paper)
    assert got[1:3] == table(paper, "regression")[0][1:3]
    assert got[3:5] == [want["managed_sharpe"], want["appraisal_ratio"]]
    assert [scalars(out)[k] for k in ("window", "N")] == [want["window"], want["N"]]
    assert ("looks ahead" in out) == (c == "full") and ("no look-ahead" in out) == (c != "full")
    for r in rows.values():
        alpha, dw, net = float(r[1]), float(r[5]), float(r[8])
        assert net == pytest.approx(alpha - 12 * 0.14 * dw, abs=3e-4)
        assert (r[9] == "null") == (alpha <= 0)


def test_voltarget_extra_cap(capsys, site):
    argv = ("voltarget", "ff3-daily", "--factor", "SMB", "--max-leverage", "0.8")
    _, out = run(capsys, *argv)
    assert table(out, "variants")[-1][0] == "leverage_0.8"
    assert table(out, "weights")[-1][1] == "min(c / RV_(t-1), 0.8)"
    # a cap that always binds is the factor itself at constant size: no alpha, no trading
    _, out = run(capsys, *argv[:-1], "0.001")
    row = table(out, "variants")[-1]
    assert row[1] == "0" and row[4:6] == ["null", "0"] and row[9] == "null"


def test_oos_command(capsys, site):
    code, out = run(capsys, "oos", "ff3", "--factor", "SMB", "--initial-months", "30")
    got = scalars(out)
    assert code == 0 and got["evaluation_window"] == "2002-08..2004-12" and got["N"] == "29"
    assert got["risk_aversion"] == "5" and got["leverage_bound"] == "5"
    assert "in the spirit of" in got["method"] and "not a replication" in got["method"]
    assert got["real_time_detail"].startswith('"no look-ahead')
    assert got["in_sample_detail"].startswith('"looks ahead')
    rows = {r[0]: r for r in table(out, "real_time")}
    assert list(rows) == [
        *("real_time_combination", "real_time_raw_only"),
        *("raw_factor", "expanding_c_managed"),
    ]
    paper = ("volmanage", "ff3", "--factor", "SMB", "--method", "moreira-muir")
    whole, part = table(out, "in_sample")
    for row, window in ((whole, ()), (part, ("--start", "2002-08", "--end", "2004-12"))):
        _, text = run(capsys, *paper, *window)
        assert row[3:5] == table(text, "regression")[0][1:3]
        assert row[6:8] == [scalars(text)[k] for k in ("raw_sharpe", "managed_sharpe")]
        assert float(row[8]) >= max(abs(float(row[6])), abs(float(row[7]))) - 1e-4
    assert rows["raw_factor"][1] == part[6]
    _, text = run(capsys, "oos", "ff3", "--factor", "SMB", "--initial-months", "36")
    _, expanding = run(capsys, *paper, "--c", "expanding")
    assert table(text, "real_time")[3][1] == scalars(expanding)["managed_sharpe"]


@pytest.mark.parametrize(
    ("argv", "exit_code", "code"),
    [
        (("voltarget", "europe5", "--factor", "SMB"), 3, "no_daily_data"),
        (("oos", "europe5", "--factor", "Mkt-RF"), 3, "no_daily_data"),
        (("voltarget", "ff3", "--factor", "X"), 3, "unknown_factor"),
        (("oos", "ff3", "--factor", "RF"), 3, "unknown_factor"),
        (("voltarget", "ff3", "--factor", "SMB", "--max-leverage", "0"), 2, "bad_value"),
        (("voltarget", "ff3", "--factor", "SMB", "--max-leverage", "nan"), 2, "bad_value"),
        (("voltarget", "ff3", "--factor", "SMB", "--c", "x"), 2, "usage"),
        (("voltarget", "ff3", "--factor", "SMB", "--start", "2004-06"), 4, "insufficient_data"),
        (
            ("voltarget", "ff3", "--factor", "SMB", "--c", "expanding", "--end", "2002-12"),
            4,
            "insufficient_data",
        ),
        (("oos", "ff3", "--factor", "SMB"), 4, "insufficient_data"),  # 59 months in all
        (("oos", "ff3", "--factor", "SMB", "--initial-months", "0"), 2, "bad_value"),
        (("oos", "ff3", "--factor", "SMB", "--start", "2030-01"), 4, "insufficient_data"),
        (
            ("oos", "ff3", "--factor", "SMB", "--start", "2004-02", "--end", "2004-01"),
            2,
            "bad_window",
        ),
    ],
)
def test_structured_errors(capsys, site, argv, exit_code, code):
    got, out = run(capsys, *argv)
    assert got == exit_code and f"\ncode: {code}\nexit: {exit_code}" in out
