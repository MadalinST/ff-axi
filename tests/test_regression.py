"""Newey-West, rolling betas, GRS, spanning and the F distribution, hand-checked."""

import math

import numpy as np
import pytest
from conftest import make_csv, make_zip
from conftest import run_cli as run
from test_paper_volmanage import scalars, table

from ff_axi.data import DATASETS, load
from ff_axi.errors import AxiError
from ff_axi.moreira_muir import ols
from ff_axi.regression import (
    default_lags,
    f_pvalue,
    grs,
    newey_west_se,
    rolling_ols,
    spanning,
)

# e1 and e2 sum to zero, are orthogonal to each other and to F, and have 4 = sum of squares.
F = np.array([0.0, 2.0, 0.0, 2.0])
E1 = np.array([1.0, 1.0, -1.0, -1.0])
E2 = np.array([1.0, -1.0, -1.0, 1.0])


# -------------------------------------------------------------- formulas


@pytest.mark.parametrize(
    ("f", "df1", "df2", "p"),
    [(4.9646, 1, 10, 0.05), (4.1028, 2, 10, 0.05), (2.7109, 5, 20, 0.05), (4.5097, 3, 30, 0.01)],
)
def test_f_pvalue_against_printed_tables(f, df1, df2, p):
    assert f_pvalue(f, df1, df2) == pytest.approx(p, abs=2e-6)


@pytest.mark.parametrize(("f", "df2"), [(0.1, 3), (1.0, 7), (3.5, 750), (12.0, 26358)])
def test_f_pvalue_closed_form_for_two_restrictions(f, df2):
    assert f_pvalue(f, 2, df2) == pytest.approx((1 + 2 * f / df2) ** (-df2 / 2), rel=1e-9)
    assert f_pvalue(1 / f, df2, 2) == pytest.approx(1 - f_pvalue(f, 2, df2), abs=1e-12)


def test_f_pvalue_limits():
    assert f_pvalue(0, 3, 10) == 1
    assert 0 <= f_pvalue(1e6, 2, 26000) < 1e-300


def test_newey_west_hand_checked():
    """X'X = 4 I, G_0 = 4 I and G_1 + G_1' = diag(2, -2), so S = diag(5, 3) with one lag."""
    x = F - 1
    y = 2 + 3 * x + E1
    fit = ols(y, x)
    np.testing.assert_allclose(fit.coef, [2, 3])
    got = newey_west_se(y, x[:, None], fit.coef, 1)
    np.testing.assert_allclose(got**2, np.array([5, 3]) / 16 * 4 / 2)


def test_newey_west_against_explicit_double_sum():
    rng = np.random.default_rng(0)
    x, n = rng.normal(size=(50, 2)), 50
    y = 1 + x @ [0.5, -1] + np.convolve(rng.normal(size=52), [1, 1, 1], "valid")
    fit = ols(y, *x.T)
    z = np.column_stack([np.ones(n), x])
    e = y - z @ fit.coef
    s = np.zeros((3, 3))
    for i in range(n):
        for j in range(n):
            s += max(0, 1 - abs(i - j) / 5) * e[i] * e[j] * np.outer(z[i], z[j])
    b = np.linalg.inv(z.T @ z)
    expected = np.sqrt(np.diag(b @ s @ b) * n / (n - 3))
    np.testing.assert_allclose(newey_west_se(y, x, fit.coef, 4), expected)
    lag0 = newey_west_se(y, x, fit.coef, 0)
    np.testing.assert_allclose(lag0, fit.se_hc1)
    np.testing.assert_allclose(lag0 * np.sqrt((n - 3) / n), fit.se_hc0)  # White's own form


def test_default_lags():
    assert [default_lags(n) for n in (100, 760, 26360)] == [4, 6, 13]


def test_rolling_ols_hand_checked():
    x = np.array([0.0, 1, 2, 3, 4])
    y = np.array([1.0, 3, 5, 4, 3])  # slope 2 for three rows, then -1
    path = rolling_ols(y, x[:, None], 3, ("Y", "X"))
    assert path.ends.tolist() == [2, 3, 4]
    np.testing.assert_allclose(path.coef, [[1, 2], [3, 0.5], [7, -1]], atol=1e-12)
    changed = rolling_ols(np.array([1.0, 3, 5, 4, 99]), x[:, None], 3, ("Y", "X"))
    np.testing.assert_array_equal(changed.coef[:2], path.coef[:2])  # trailing windows only


def test_grs_hand_checked():
    one = grs((2 + 3 * F + E1)[:, None], F[:, None])
    # (4-1-1)/1 x 2^2 / 1 / (1 + 1^2 / 1) = 4, and t(2) = 2 has p = 1 - 2 / sqrt(6)
    assert (one.f, one.df1, one.df2) == (pytest.approx(4), 1, 2)
    assert one.p == pytest.approx(1 - 2 / math.sqrt(6))
    two = grs(np.column_stack([2 + 3 * F + E1, 1 - F + E2]), F[:, None])
    assert (two.f, two.df1, two.df2) == (pytest.approx(1 / 2 * 5 / 2), 2, 1)


def _random(n: int, k: int, t: int = 120) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(8)
    bench = rng.normal(0.6, 3, (t, k))
    test = 0.2 + bench @ rng.normal(0.4, 0.3, (k, n)) + rng.normal(0, 2, (t, n))
    return test, bench


def test_grs_equals_the_sharpe_ratio_form():
    """F = (T-N-K)/N (q - q1) / (1 + q1), q the squared maximum Sharpe ratio with and without."""
    test, factors = _random(3, 2)

    def q(r):
        s = np.cov(r, rowvar=False, ddof=0)
        return r.mean(axis=0) @ np.linalg.inv(s) @ r.mean(axis=0)

    q1, every = q(factors), q(np.column_stack([factors, test]))
    got = grs(test, factors)
    assert got.f == pytest.approx((120 - 3 - 2) / 3 * (every - q1) / (1 + q1))


def test_spanning_one_asset_hand_checked():
    """Residual sums of squares: 4 unrestricted, 12 with alpha = 0, 84 with beta = 1 too."""
    r = spanning((2 + 3 * F + E1)[:, None], F[:, None])
    assert (r.joint.f, r.joint.df1, r.joint.df2) == (pytest.approx((84 / 4 - 1) * 2 / 2), 2, 2)
    assert (r.alpha.f, r.alpha.df1, r.alpha.df2) == (pytest.approx((12 / 4 - 1) * 2), 1, 2)
    assert (r.beta.f, r.beta.df1, r.beta.df2) == (pytest.approx((84 / 12 - 1) * 3), 1, 3)
    np.testing.assert_allclose([r.intercepts[0], r.beta_sums[0]], [2, 3])


def test_spanning_two_assets_hand_checked():
    """The second asset F + E2 is spanned: determinants 16, 48 and 336."""
    r = spanning(np.column_stack([2 + 3 * F + E1, F + E2]), F[:, None])
    assert (r.joint.df1, r.joint.df2) == (4, 2)
    assert r.joint.f == pytest.approx((math.sqrt(336 / 16) - 1) * 1 / 2)
    assert (r.alpha.f, r.alpha.df1, r.alpha.df2) == (pytest.approx((48 / 16 - 1) / 2), 2, 1)
    assert (r.beta.f, r.beta.df1, r.beta.df2) == (pytest.approx((336 / 48 - 1) * 2 / 2), 2, 2)


@pytest.mark.parametrize("n", [1, 3])
def test_spanning_equals_the_frontier_constants_of_kan_and_zhou(n):
    test, bench = _random(n, 2)
    t, k = len(test), 2

    def constants(r):
        mu, v = r.mean(axis=0), np.atleast_2d(np.cov(r, rowvar=False, ddof=0))
        one, inv = np.ones(mu.size), np.linalg.inv(v)
        a, b, c = mu @ inv @ mu, mu @ inv @ one, one @ inv @ one
        return a, c, a * c - b * b

    a, c, d = constants(np.column_stack([bench, test]))
    a1, c1, d1 = constants(bench)
    u = (c1 + d1) / (c + d)
    r = spanning(test, bench)
    joint = (1 / u - 1) * (t - k - 1) / 2 if n == 1 else (u**-0.5 - 1) * (t - k - n) / n
    assert r.joint.f == pytest.approx(joint)
    assert r.alpha.f == pytest.approx((t - k - n) / n * (a - a1) / (1 + a1))
    f2 = (t - k - n + 1) / n * ((c + d) / (c1 + d1) * (1 + a1) / (1 + a) - 1)
    assert r.beta.f == pytest.approx(f2)


def test_dependent_assets_are_an_error():
    test, bench = _random(2, 2)
    for bad in (np.column_stack([test, test.sum(axis=1)]), bench[:, :1] * 2):
        for fn in (grs, spanning):
            with pytest.raises(AxiError) as e:
                fn(bad, bench)
            assert e.value.code == "collinear"


# --------------------------------------------------------------- commands


@pytest.mark.parametrize("dataset", ["ff5", "ff3-daily"])
def test_regress_command(capsys, site, dataset):
    code, out = run(capsys, "regress", dataset, "--y", "HML", "--x", "Mkt-RF,SMB", "--nw-lags", "3")
    assert code == 0 and out.startswith("vintage: 202609\nsource: CRSP\n")
    from ff_axi.frames import load_frame

    frame = load_frame(DATASETS[dataset], None, None, False)
    k = 252 if dataset == "ff3-daily" else 12
    v, n = frame.values, len(frame.values)
    z = np.column_stack([np.ones(n), v[:, 0], v[:, 1]])
    coef = np.linalg.lstsq(z, v[:, 2], rcond=None)[0]
    e = v[:, 2] - z @ coef
    b = np.linalg.inv(z.T @ z)
    s = {}
    for lags in (0, 3):
        w = sum(
            (1 - abs(d) / (lags + 1))
            * sum(
                np.outer(z[i] * e[i], z[i - d] * e[i - d]) for i in range(max(d, 0), min(n, n + d))
            )
            for d in range(-lags, lags + 1)
        )
        s[lags] = np.sqrt(np.diag(b @ w @ b) * n / (n - 3))
    scale = [k, 1, 1]
    rows = table(out, "regression")
    assert [r[0] for r in rows] == ["alpha", "Mkt-RF", "SMB"]
    for i, r in enumerate(rows):
        got = [float(x) for x in r[1:]]
        assert got[0] == pytest.approx(coef[i] * scale[i], abs=6e-5)
        assert got[1] == pytest.approx(s[0][i] * scale[i], abs=6e-5)
        assert got[2] == pytest.approx(coef[i] / s[0][i], abs=6e-3)
        assert got[3] == pytest.approx(s[3][i] * scale[i], abs=6e-5)
        assert got[4] == pytest.approx(coef[i] / s[3][i], abs=6e-3)
    got, vol = scalars(out), np.sqrt(e @ e / (n - 3) * k)
    assert got["N"] == str(n) and got["nw_lags"] == "3"
    assert float(got["residual_vol_pct"]) == pytest.approx(vol, abs=6e-5)
    assert float(got["appraisal_ratio"]) == pytest.approx(coef[0] * k / vol, abs=6e-5)
    assert float(got["R2"]) == pytest.approx(1 - e @ e / (n * v[:, 2].var()), abs=6e-5)


def test_regress_default_lag_and_lag_zero(capsys, site):
    argv = ("regress", "ff5", "--y", "HML", "--x", "SMB")
    _, out = run(capsys, *argv)
    assert scalars(out)["nw_lags"] == "4" and "default, floor(4" in out  # 120 months
    _, out = run(capsys, *argv, "--nw-lags", "0")
    assert all(r[2:4] == r[4:6] for r in table(out, "regression"))


def test_rolling_beta_command(capsys, site):
    argv = ("rolling-beta", "ff5", "--y", "HML", "--x", "Mkt-RF,SMB", "--window", "36")
    code, out = run(capsys, *argv)
    assert code == 0 and "series[" not in out and "source: CRSP" in out
    assert scalars(out)["windows"] == "85" and "window_ends: 2002-12..2009-12" in out
    _, full = run(capsys, *argv, "--series")
    series = table(full, "series")
    assert series[0][0] == "2002-12" and series[-1][0] == "2009-12" and len(series) == 85
    v = load(DATASETS["ff5"]).values
    last = ols(v[-36:, 2], v[-36:, 0], v[-36:, 1]).coef * [12, 1, 1]
    assert [float(x) for x in series[-1][1:]] == pytest.approx(last, abs=6e-5)
    path = np.array([[float(x) for x in r[1:]] for r in series])
    for j, r in enumerate(table(out, "paths")):
        c = path[:, j]
        want = [c[0], c[-1], c.mean(), c.min(), c.max()]
        got = [float(x) for x in (*r[1:5], r[6])]  # min_end and max_end are months
        assert got == pytest.approx(want, abs=1.1e-4)
        assert (r[5], r[7]) == (series[int(c.argmin())][0], series[int(c.argmax())][0])
    code, out = run(capsys, "rolling-beta", "mom-daily", "--y", "Mom", "--x", "SMB")
    assert code == 2 and "ambiguous_factor" in out  # ff3-daily and ff5-daily both have SMB
    code, out = run(capsys, "rolling-beta", "mom-daily", "--y", "Mom", "--x", "NOPE")
    assert code == 3 and "unknown_factor" in out
    code, out = run(capsys, "rolling-beta", "ff3-daily", "--y", "HML", "--x", "SMB")
    assert code == 0 and "rolling_window: 252 days" in out


def test_grs_and_spanning_commands(capsys, site):
    v = load(DATASETS["ff5"]).values
    sets = ("--test", "HML,RMW", "--factors", "Mkt-RF,SMB")
    code, out = run(capsys, "grs", "ff5", *sets)
    want = grs(v[:, 2:4], v[:, :2])
    row = table(out, "grs")[0]
    assert code == 0 and "vintage: 202609" in out and row[3:5] == ["2", "116"]
    assert float(row[2]) == pytest.approx(want.f, abs=6e-5)
    assert float(row[5]) == pytest.approx(want.p, rel=1e-3)
    assert float(table(out, "alphas")[0][1]) == pytest.approx(
        12 * ols(v[:, 2], v[:, 0], v[:, 1]).coef[0], abs=6e-5
    )
    code, out = run(capsys, "spanning", "ff5", *sets)
    want = spanning(v[:, 2:4] + v[:, 5:], v[:, :2] + v[:, 5:])
    assert code == 0 and "RF is added to every factor" in out and "Wilks form" in out
    for row, t in zip(table(out, "tests"), (want.joint, want.alpha, want.beta), strict=True):
        assert float(row[2]) == pytest.approx(t.f, abs=6e-5)
        assert row[3:5] == [str(t.df1), str(t.df2)]
    _, out = run(capsys, "spanning", "ff3-daily", "--test", "HML", "--factors", "Mkt-RF,SMB")
    assert "exact F for one test asset" in out and "x252" in out


REG = ("regress", "ff5", "--y")
ROLL = ("rolling-beta", "ff5", "--y", "HML", "--x", "SMB")


@pytest.mark.parametrize(
    ("argv", "exit_code", "code"),
    [
        ((*REG, "NOPE", "--x", "SMB"), 3, "unknown_factor"),
        ((*REG, "HML", "--x", "SMB,NOPE"), 3, "unknown_factor"),
        ((*REG, "RF", "--x", "SMB"), 3, "unknown_factor"),
        (("regress", "ff9", "--y", "HML", "--x", "SMB"), 3, "unknown_dataset"),
        ((*REG, "HML", "--x", "SMB,HML"), 2, "bad_value"),
        ((*REG, "HML", "--x", "SMB,SMB"), 2, "bad_value"),
        ((*REG, "HML", "--x", "SMB,"), 2, "bad_value"),
        ((*REG, "HML", "--x", "SMB", "--nw-lags", "-1"), 2, "bad_value"),
        ((*REG, "HML", "--x", "SMB", "--nw-lags", "120"), 2, "bad_value"),
        ((*REG, "HML", "--x", "SMB", "--nw-lags", "x"), 2, "usage"),
        ((*REG, "HML"), 2, "usage"),
        ((*REG, "HML", "--x", "SMB", "--start", "2009-11"), 4, "insufficient_data"),
        ((*REG, "HML", "--x", "SMB", "--start", "2030-01"), 4, "insufficient_data"),
        ((*ROLL, "--window", "1"), 2, "bad_value"),
        ((*ROLL, "--window", "0"), 2, "bad_value"),
        ((*ROLL, "--window", "121"), 4, "insufficient_data"),
        (("grs", "ff5", "--test", "HML", "--factors", "HML"), 2, "bad_value"),
        (("grs", "ff5", "--test", "HML,HML", "--factors", "SMB"), 2, "bad_value"),
        (
            ("grs", "ff5", "--test", "HML,CMA", "--factors", "SMB", "--start", "2009-10"),
            4,
            "insufficient_data",
        ),
        (("spanning", "mom", "--test", "Mom", "--factors", "SMB"), 2, "ambiguous_factor"),
        (("spanning", "ff5", "--test", "HML", "--factors", "X"), 3, "unknown_factor"),
    ],
)
def test_structured_errors(capsys, site, argv, exit_code, code):
    got, out = run(capsys, *argv)
    assert got == exit_code and f"\ncode: {code}\nexit: {exit_code}" in out


def _replace_ff3(site, values):
    rows = [(200001 + i, list(v)) for i, v in enumerate(values)]
    text = make_csv(["Mkt-RF", "SMB", "HML", "RF"], rows)
    (site / "F-F_Research_Data_Factors_CSV.zip").write_bytes(make_zip("x", text))


def test_collinear_constant_and_missing_data(capsys, site):
    rng = np.random.default_rng(2)
    v = np.round(rng.normal(size=(12, 4)), 2)
    argv = ("regress", "ff3", "--y", "HML", "--x", "Mkt-RF,SMB", "--refresh")
    for at, value in ((1, 2 * v[:, 0]), (1, 1.5), (2, 0.3), (2, v[:, 0] + v[:, 1])):
        bad = v.copy()
        bad[:, at] = value
        _replace_ff3(site, bad)
        code, out = run(capsys, *argv)
        assert code == 4 and "code: collinear" in out
    gap = v.copy()
    gap[0, 2] = gap[6, 1] = -99.99
    _replace_ff3(site, gap)
    code, out = run(capsys, *argv)
    assert code == 4 and "code: missing_data" in out and "2000-07" in out
    code, out = run(capsys, *argv, "--end", "2000-06")  # a leading gap only shortens the sample
    assert code == 0 and "window: 2000-02..2000-06" in out and "N: 5" in out
