"""Figures 1 to 6: every formula on small data, the commands offline, and the real numbers."""

import csv
import importlib.util
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from decimal import Decimal

import numpy as np
import pytest
from conftest import make_xls, xls_number
from conftest import run_cli as run
from test_extension import needs_current_files, toon_table
from test_integrity import needs_real_files

from ff_axi import data, pinned, replicate, shiller, xls
from ff_axi import figure_report as fr
from ff_axi import figures as fig
from ff_axi.data import month_index
from ff_axi.errors import AxiError
from ff_axi.moreira_muir import ols, scale_constant
from ff_axi.timing import sharpe_ratio

SCRIPT = replicate.targets_path().with_name("check_figures.py")
_spec = importlib.util.spec_from_file_location("check_figures", SCRIPT)
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)

CAPE = pinned.PINNED["shiller_cape_201505"]
needs_cape = pytest.mark.skipif(
    not pinned.pinned_path(CAPE).exists(),
    reason="CAPE file not cached; run `ff-axi replicate moreira-muir --figure 5`",
)


@pytest.fixture(scope="module")
def sample():
    """Returns in percent and the variance of the month before, with a persistent variance."""
    rng = np.random.default_rng(3)
    log_rv = np.zeros(480)
    for t in range(1, log_rv.size):
        log_rv[t] = 0.7 * log_rv[t - 1] + rng.normal(0, 0.6)
    rv = np.exp(log_rv)
    return 0.7 + rng.normal(0, 1, rv.size) * 4 * np.sqrt(rv) ** 0.8, rv


# ------------------------------------------------------------------ .xls and CAPE


def test_xls_reads_every_number_record():
    rk_integer = (-7 << 2) & 0xFFFFFFFF | 2
    rk_hundredth = 1234 << 2 | 3
    rk_double = struct.unpack("<II", struct.pack("<d", 1.5))[1]
    formula = struct.pack("<HHHd", 4, 10, 0, 26.965) + bytes(8)
    text_result = struct.pack("<HHH", 5, 10, 0) + b"\0" * 6 + b"\xff\xff" + bytes(8)
    inside_chart = [(0x0809, bytes(16)), xls_number(99, 0, 1.0), (0x000A, b"")]
    blob = make_xls(
        [
            xls_number(0, 0, 1926.07),
            (0x027E, struct.pack("<HHHI", 1, 2, 0, rk_integer)),
            (0x00BD, struct.pack("<HHHIHIH", 2, 3, 0, rk_hundredth, 0, rk_double, 4)),
            *inside_chart,
            (0x0006, formula),
            (0x0006, text_result),
        ]
    )
    assert xls.read_numbers(blob, "Data") == {
        (0, 0): 1926.07,
        (1, 2): -7.0,
        (2, 3): 12.34,
        (2, 4): 1.5,
        (4, 10): 26.965,
    }


@pytest.mark.parametrize("blob", [b"", b"PK\x03\x04 a zip file", make_xls([])[:700]])
def test_a_broken_workbook_is_a_structured_error(blob):
    with pytest.raises(AxiError) as err:
        xls.read_numbers(blob, "Data")
    assert err.value.code == "bad_archive"


def test_a_missing_sheet_is_named():
    with pytest.raises(AxiError, match="no worksheet 'Data', found"):
        xls.read_numbers(make_xls([], "Other"), "Data")


def test_cape_dates_and_vintage(tmp_path, monkeypatch):
    rows = [(1926.09, 11.0), (1926.1, 12.0), (1926.11, 13.0)]
    cells = [
        c for i, (d, v) in enumerate(rows) for c in (xls_number(i, 0, d), xls_number(i, 10, v))
    ]
    blob = make_xls([*cells, xls_number(9, 0, 1926.12)])  # a month without a CAPE is left out
    got = shiller.parse_cape(blob)
    assert got == {month_index(1926, m): v for m, v in ((9, 11.0), (10, 12.0), (11, 13.0))}
    with pytest.raises(AxiError, match="date 1926.13"):
        shiller.parse_cape(make_xls([xls_number(0, 0, 1926.13), xls_number(0, 10, 9.0)]))
    with pytest.raises(AxiError, match="no positive CAPE"):
        shiller.parse_cape(make_xls([xls_number(0, 0, 5.0)]))


# ------------------------------------------------------------------ Figures 1 to 3


def test_volatility_sorts_by_hand():
    f = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 9.0])
    rv = np.array([6.0, 1.0, 5.0, 2.0, 4.0, 3.0])
    rec = np.array([1.0, 0.0, 0.0, 0.0, 1.0, 0.0])
    low, high = fig.volatility_sorts(f, rv, rec, groups=2)
    assert (low.n, high.n) == (3, 3)
    assert low.mean == pytest.approx(12 * 5) and high.mean == pytest.approx(12 * 3)
    assert high.sd == pytest.approx(np.sqrt(12) * 2)
    assert high.mean_over_variance == pytest.approx(0.36 / (12 * 0.02**2))
    assert (low.recession, high.recession) == (0, pytest.approx(2 / 3))


def test_growth_rolling_year_and_drawdown():
    r = np.array([10.0, -50.0, 20.0] + [0.0] * 10)
    w = fig.growth(r)
    assert w[:3] == pytest.approx([1.1, 0.55, 0.66])
    year = fig.rolling_year(r)
    assert np.isnan(year[:11]).all()
    assert year[11:] == pytest.approx([-0.2, -0.3])
    assert fig.share_of_peak(w)[:3] == pytest.approx([1, 0.5, 0.6])
    assert fig.share_of_peak(np.array([0.9, 0.8])) == pytest.approx([0.9, 0.8])


def test_annualized_volatility():
    assert fig.annualized_volatility(np.array([1.0]))[0] == pytest.approx(np.sqrt(252))


# --------------------------------------------------------------------- Figure 4


def test_utility_is_the_formula_of_the_note():
    r = np.array([0.01, 0.03])
    assert fig.utility(r, 4) == pytest.approx(0.02 - 2 * 0.0002)


def test_unrestricted_gain_does_not_depend_on_risk_aversion(sample):
    f, rv = sample
    u = fig.utility_figure(f, rv, scale_constant(f, f / rv))
    gains = [u.gain("equal_volatility", t, "unrestricted") for t in (0.05, 0.6, 1.0, 1.5)]
    assert gains == pytest.approx([gains[0]] * 4)
    # at equal volatility the gain is twice the relative gain in the mean
    timed = u.relative["equal_volatility"] * f
    assert timed.std(ddof=1) == pytest.approx(f.std(ddof=1))
    assert gains[0] == pytest.approx(200 * (timed.mean() / f.mean() - 1))


def test_no_scale_beats_the_bound_and_one_reaches_it(sample):
    f, rv = sample[0] / 100, sample[1]
    bound = fig.most_unrestricted_gain(f, 1 / rv)
    gains = [fig.utility_gain(f, k / rv, 1.0) for k in np.geomspace(0.01, 100, 4001)]
    assert max(gains) <= bound + 1e-9
    assert max(gains) == pytest.approx(bound, abs=1e-3)
    z = f / rv
    best = (z.mean() / z.var(ddof=1)) / (f.mean() / f.var(ddof=1))
    assert fig.utility_gain(f, best / rv, 1.0) == pytest.approx(bound)


def test_caps_bind_both_weights(sample):
    f, rv = sample
    u = fig.utility_figure(f, rv, scale_constant(f, f / rv))
    r, target, gamma = f / 100, 1.3, u.gamma_at_one / 1.3
    w = np.array([min(target * v, 1.0) for v in u.relative["equal_volatility"]])
    by_hand = 100 * (fig.utility(w * r, gamma) / fig.utility(1.0 * r, gamma) - 1)
    assert u.gain("equal_volatility", target, "no_leverage") == pytest.approx(by_hand)
    # an almost risk-neutral investor is always at the limit and times nothing
    assert u.gain("equal_volatility", 1e6, "no_leverage") == pytest.approx(0, abs=1e-6)
    # a very risk-averse one never reaches it
    assert u.gain("equal_volatility", 1e-4, "no_leverage") == pytest.approx(
        u.gain("equal_volatility", 1.0, "unrestricted")
    )


def test_raw_variance_reading_is_monthly_variance(sample):
    f, rv = sample
    u = fig.utility_figure(f, rv, 1.0)
    assert u.relative["raw_variance"] == pytest.approx(f.var(ddof=1) / (22 * rv))


def test_gain_from_sharpe_ratios_is_equation_four():
    old, appraisal = 0.42, 0.34
    new = np.hypot(old, appraisal)
    assert fig.sharpe_gain(old, appraisal) == pytest.approx(100 * (new**2 - old**2) / old**2)
    assert round(fig.sharpe_gain(old, appraisal), 1) == 65.5
    assert fig.sharpe_ratio_bound("0.42", "0.51") == pytest.approx(100 * ((0.515 / 0.415) ** 2 - 1))


# --------------------------------------------------------------------- Figure 5


def var_data(n=4000, seed=5):
    rng = np.random.default_rng(seed)
    a1 = np.array([[0.5, 0.0, 0.1], [0.1, 0.1, 0.0], [0.0, 0.0, 0.9]])
    a2 = np.array([[0.2, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.1, 0.0]])
    y = np.zeros((n, 3))
    for t in range(2, n):
        y[t] = [0.1, 0.2, 0.3] + a1 @ y[t - 1] + a2 @ y[t - 2] + rng.normal(0, [0.5, 0.2, 0.1])
    return y, a1, a2


def test_var_recovers_its_coefficients_and_equals_ols():
    y, a1, a2 = var_data()
    v = fig.fit_var(y, 2)
    assert v.lags[0] == pytest.approx(a1, abs=0.08) and v.lags[1] == pytest.approx(a2, abs=0.08)
    one = ols(y[2:, 0], *y[1:-1].T, *y[:-2].T)
    assert np.r_[v.intercept[0], v.lags[0, 0], v.lags[1, 0]] == pytest.approx(one.coef)


def test_impulse_is_the_recursion_from_the_cholesky_column():
    y, *_ = var_data(600)
    v = fig.fit_var(y, 2)
    got = fig.impulse(v, 4)
    sigma = v.residuals.T @ v.residuals / (v.residuals.shape[0] - 7)
    shock = sigma[:, 0] / np.sqrt(sigma[0, 0])  # the first Cholesky column
    path = [np.zeros(3), shock]
    for _ in range(4):
        path.append(v.lags[0] @ path[-1] + v.lags[1] @ path[-2])
    assert got == pytest.approx(np.array(path[1:]))


def test_batched_var_equals_one_at_a_time():
    v = fig.fit_var(var_data(300)[0], 2)
    many = fig.resample(v, np.zeros((2, 3)), 3, seed=1)
    assert many.shape == (3, 300, 3)
    together = fig.impulse(fig.fit_var(many, 2), 6)
    for i in range(3):
        assert together[i] == pytest.approx(fig.impulse(fig.fit_var(many[i], 2), 6))


def test_risk_return_weight_and_normalization():
    response = np.array([[0.7, 0.0], [np.log(2), 0.001], [np.log(1.5), 0.0], [0.0, 0.002]])
    r = fig.risk_return(response, mu=0.005)
    assert r.variance == pytest.approx([1, 0.5, 0])
    assert r.mean == pytest.approx([0.012, 0, 0.024])
    assert r.weight == pytest.approx([1.2 / 2 - 1, 1 / 1.5 - 1, 0.4])
    assert fig.months_below(r.weight) == 2
    assert fig.months_below(np.array([-0.1, -0.2])) == 2


def test_autocorrelations():
    phi = 0.8
    v = fig.Var(np.zeros(1), np.array([[[phi]]]), np.random.default_rng(0).normal(size=(50, 1)))
    assert fig.var_autocorrelation(v, 12) == pytest.approx(phi**12)
    x = np.array([1.0, -1.0] * 50)
    assert fig.autocorrelation(x, 1) == pytest.approx(-0.99)


# --------------------------------------------------------------------- Figure 6


def test_hold_compounds_and_drops_an_incomplete_block():
    assert fig.hold(np.array([10.0, 10.0, -50.0, 100.0, 7.0]), 2) == pytest.approx([21, 0])


def test_one_month_horizon_is_the_table_one_regression(sample):
    f, rv = sample
    p = fig.horizon_point(f, rv, 1)
    managed = scale_constant(f, f / rv) * f / rv
    fit = ols(12 * managed, 12 * f)
    assert (p.alpha, p.alpha_se) == pytest.approx((fit.coef[0], fit.se_hc1[0]))
    assert p.appraisal == pytest.approx(np.sqrt(12) * fit.coef[0] / fit.rmse())


def test_horizon_weight_is_the_variance_before_the_block():
    f = np.array([1.0, 2.0, 3.0, -1.0, 4.0, 0.5, 2.0, 2.0])
    rv = np.array([1.0, 99.0, 2.0, 99.0, 4.0, 99.0, 3.0, 99.0])
    changed = rv.copy()
    changed[1::2] = 5.0  # the variances inside the blocks
    assert fig.horizon_point(f, rv, 2) == fig.horizon_point(f, changed, 2)
    block = fig.hold(f, 2)
    y = scale_constant(block, block / rv[::2]) * block / rv[::2]
    fit = ols(6 * y, 6 * block)
    assert fig.horizon_point(f, rv, 2).alpha == pytest.approx(fit.coef[0])


def test_significant_up_to_stops_at_the_first_gap():
    def point(h, t):
        return fig.HorizonPoint(h, 50, t, 1.0, 0.1)

    assert fig.significant_up_to([point(1, 3), point(2, 1.7), point(3, 1.6), point(6, 2)]) == 2
    assert fig.significant_up_to([point(1, 1.0)]) == 0
    assert fig.significant_up_to([point(1, -3.0)]) == 0


# ---------------------------------------------------------------- numbers in the text


def text_check(published, decimals, value, relation="="):
    return fr.TextCheck(
        fr.TextTarget("3", 1, "q", "about", Decimal(published), decimals, relation), value
    )


@pytest.mark.parametrize(
    ("published", "decimals", "value", "passed", "coarse"),
    [
        ("4000", 0, 4344.2, False, True),
        ("20000", 0, 21497.0, False, True),
        ("20000", 0, 25001.0, False, False),
        ("60", 0, 60.4, True, True),
        ("60", 0, 46.3, False, False),
        ("45", 0, 45.6, False, False),
        ("2.2", 1, 2.234, True, True),
    ],
)
def test_text_numbers_pass_only_when_equal(published, decimals, value, passed, coarse):
    c = text_check(published, decimals, value)
    assert (c.passed, c.same_round_number) == (passed, coarse)


def test_larger_than():
    assert text_check("0.2", 1, 0.201, ">").passed and not text_check("0.2", 1, 0.2, ">").passed


def test_figure_targets_are_complete():
    targets = fr.read_figure_targets()
    assert len({(t.figure, t.quantity) for t in targets}) == len(targets) == 11
    for t in targets:
        assert 1611 <= t.page <= 1644 and t.relation in "=>"
        assert str(t.published).split(".")[0] in t.printed.replace(",", "")
        assert max(-t.published.as_tuple().exponent, 0) == t.decimals


# -------------------------------------------------------------------- the command


@pytest.mark.parametrize("id", fr.FIGURES)
def test_every_figure_prints_and_draws(capsys, pinned_site, tmp_path, id):
    path = tmp_path / "figure.svg"
    argv = ("replicate", "moreira-muir", "--figure", id)
    if id == "7":
        code, out = run(capsys, *argv, "--svg", str(path))
        assert code == 2 and "not built" in out and not path.exists()
        code, out = run(capsys, *argv)
        assert code == 0 and "what_it_would_take[" in out
        return
    code, out = run(capsys, *argv, "--svg", str(path))
    rows = toon_table(out, "text_numbers") if "text_numbers[" in out else []
    wanted = [t for t in fr.read_figure_targets() if t.figure == id]
    assert [r["quantity"] for r in rows] == [t.quantity for t in wanted]
    assert code == (5 if any(r["status"] == "FAIL" for r in rows) else 0)
    assert f"\npage: {fr.PAGES[id]}\n" in out and "by eye only" in out
    root = ET.fromstring(path.read_text("utf-8"))
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert "nan" not in path.read_text("utf-8") and "http" not in path.read_text()[80:]
    if id in "23":
        _, every = run(capsys, *argv, "--series", "--full")
        assert re.search(r"^series\[10\d\d\]\{month,", every, re.MULTILINE)
        _, cut = run(capsys, *argv, "--series")
        assert re.search(r"^series\[10\]\{month,", cut, re.MULTILINE)


def test_figure_usage_errors(capsys, tmp_path, monkeypatch):
    monkeypatch.setenv("FF_AXI_CACHE_DIR", str(tmp_path / "cache"))
    base = ("replicate", "moreira-muir")
    for more in (
        ("--table", "I"),
        ("--report",),
        ("--extend",),
        ("--vintage", "current"),
        ("--vintages", "201509"),
        ("--svg", ""),
    ):
        code, out = run(capsys, *base, "--figure", "4", *more)
        assert code == 2 and more[0] in out
    for more in (("--svg", "x.svg"), ("--series",)):
        code, out = run(capsys, *base, *more)
        assert code == 2 and "needs --figure" in out
    assert run(capsys, *base, "--figure", "8")[0] == 2
    assert not (tmp_path / "cache").exists()


def test_series_only_where_there_is_one(capsys, pinned_site):
    code, out = run(capsys, "replicate", "moreira-muir", "--figure", "1", "--series")
    assert code == 2 and "--figure 2 or --figure 3" in out


def test_unwritable_svg_is_a_structured_error(capsys, pinned_site, tmp_path):
    argv = ("replicate", "moreira-muir", "--figure", "1", "--svg", str(tmp_path))
    code, out = run(capsys, *argv)
    assert code == 4 and "code: svg_not_writable" in out


# --------------------------------------------------------------------- real files


def real_rows(capsys, id, name):
    _, out = run(capsys, "replicate", "moreira-muir", "--figure", id)
    return toon_table(out, name)


@needs_real_files
def test_real_text_numbers(capsys):
    got = {
        r["quantity"]: (r["reproduced"], r["status"], r["same_round_number"])
        for id in "346"
        for r in real_rows(capsys, id, "text_numbers")
    }
    assert got == {
        "buy_and_hold_end_value": ("4344", "FAIL", "true"),
        "managed_end_value": ("21497", "FAIL", "true"),
        "gain_unrestricted": ("46", "FAIL", "false"),
        "gamma_at_target_1.0": ("2.2", "PASS", "true"),
        "gain_cap_1.5_target_1.0": ("31", "FAIL", "false"),
        "gain_cap_1_target_0.6": ("36", "FAIL", "false"),
        "gain_from_sharpe_ratios": ("62", "FAIL", "false"),
        "market_alpha_significant_up_to_months": ("2", "FAIL", "false"),
    }


@needs_real_files
def test_neither_reading_of_figure_four_gains_a_pass(capsys):
    printed = {t.quantity: t.published for t in fr.read_figure_targets() if t.figure == "4"}
    for row in real_rows(capsys, "4", "readings"):
        for reading in fig.READINGS:
            assert round(float(row[reading])) != printed[row["quantity"]]


@needs_real_files
@needs_cape
def test_real_figure_five(capsys):
    got = {r["quantity"]: r for r in real_rows(capsys, "5", "text_numbers")}
    assert got["weight_fall_on_impact"]["reproduced"] == "44"
    assert got["months_weight_below_average"]["reproduced"] == "13"
    assert got["sample_autocorrelation_12_months"]["status"] == "PASS"
    first = real_rows(capsys, "5", "responses")[0]
    assert float(first["weight_one_lag"]) == pytest.approx(-0.499, abs=5e-4)


@needs_real_files
def test_real_figure_six_starts_at_tables_one_and_two(capsys):
    rows = [r for r in real_rows(capsys, "6", "horizons") if r["blocks_from"] == "first month"]
    one = {r["portfolio"]: r for r in rows if r["months_held"] == "1"}
    assert {k: r["N"] for k, r in one.items()} == {"Mkt": "1065", "FF3": "1065", "FF3 Mom": "1060"}
    cells = {
        (c.target.column, c.target.statistic): c.reproduced
        for c in replicate.compute("II").cells
        if c.target.panel == "A" and c.target.column in one
    }
    for k, r in one.items():
        assert float(r["alpha"]) == pytest.approx(float(cells[k, "alpha"]), abs=0.02)
        assert round(float(r["appraisal_ratio"]), 2) == float(cells[k, "appraisal_ratio"])


@needs_real_files
@needs_current_files
def test_figure_four_equals_the_independent_script(capsys, tmp_path):
    for name, more in (("figure", ("--figure", "4")), ("extend", ("--extend",))):
        _, out = run(capsys, "replicate", "moreira-muir", *more)
        (tmp_path / f"{name}.txt").write_text(out)
    files = [str(tmp_path / f"{n}.txt") for n in ("figure", "extend")]
    done = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), str(data.cache_dir()), *files],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert re.search(r"values compared: [3-9]\d\d\b", done.stdout)
    assert re.search(r"mismatches: 0\b", done.stdout)


def test_independent_script_finds_a_wrong_number():
    compare = check.Compare()
    compare("a", "46.30", 46.3028)
    compare("b", "46.31", 46.3028)
    assert (compare.checked, len(compare.bad)) == (2, 1)
    f, rv = [1.0, 2.0, -1.0, 3.0, 0.5], [1.0, 2.0, 1.5, 0.7, 1.1]
    u = fig.utility_figure(np.array(f), np.array(rv), 1.3)
    mine = check.quantities(f, [1.3 / v for v in rv])
    assert mine["sharpe_original"] == pytest.approx(sharpe_ratio(np.array(f)))
    for k, v in fr.gain_values(u).items():
        assert mine[k] == pytest.approx(v)


def test_figure_targets_file_lists_no_table_cell():
    """targets.csv keeps its 404 cells; the numbers of the figures have a file of their own."""
    with fr.figure_targets_path().open(newline="") as fh:
        assert next(iter(csv.DictReader(fh))).keys() >= {"figure", "printed", "relation"}
    assert len(replicate.read_targets()) == 404
