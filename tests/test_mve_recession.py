"""Tables II and III: formulas by hand, the offline pipeline, and the golden records."""

import csv
import json
import subprocess
import sys
from dataclasses import replace

import numpy as np
import pytest
from conftest import run_cli as run
from test_integrity import needs_real_files

from ff_axi import moreira_muir, mve, pinned, recession, replicate, timing
from ff_axi.data import month_index, month_label
from ff_axi.replicate import load_families, read_targets, round_to, table_one_pins

COMPUTED = {"II": tuple(mve.PORTFOLIOS), "III": recession.COLUMNS}


def golden(table: str) -> dict:
    path = replicate.targets_path().with_name(f"golden_table_{table}.json")
    return json.loads(path.read_text())


# ------------------------------------------------------------- formulas


def test_mve_weights_hand_checked():
    # Two uncorrelated factors with means 1 and 2 and sums of squares 4 and 16:
    # Sigma^-1 mu is proportional to (1/4, 2/16) = (2, 1) / 8, so b = (2/3, 1/3).
    r = np.array([[2.0, 4.0], [2.0, 0.0], [0.0, 4.0], [0.0, 0.0]])
    np.testing.assert_allclose(mve.mve_weights(r), [2 / 3, 1 / 3])
    np.testing.assert_allclose(mve.mve_weights(r, ddof=0), [2 / 3, 1 / 3])
    np.testing.assert_allclose(mve.mve_weights(r[:, :1]), [1])


def test_mve_weights_with_correlation_maximise_the_sharpe_ratio():
    # Sigma proportional to [[2, 1], [1, 2]], inverse to [[2, -1], [-1, 2]]; means 2 and 3
    # give (1, 4), so b = (0.2, 0.8).
    r = np.array([[1.0, 1.0], [1.0, -1.0], [-1.0, 0.0], [-1.0, 0.0]])
    r = r @ np.linalg.cholesky(np.linalg.inv(np.cov(r, rowvar=False))).astype(float)
    r = r @ np.linalg.cholesky(np.array([[2.0, 1.0], [1.0, 2.0]])).T + [2.0, 3.0]
    b = mve.mve_weights(r)
    np.testing.assert_allclose(b, [0.2, 0.8])

    def sharpe(w):
        p = r @ w
        return p.mean() / p.std(ddof=1)

    assert all(sharpe(b) > sharpe(b + d) for d in ([0.05, -0.05], [-0.05, 0.05]))


def test_weights_that_cannot_sum_to_one_are_refused():
    with pytest.raises(ValueError, match="sum to one"):
        mve.mve_weights(np.array([[-1.0], [-2.0], [-3.0]]))


def test_subsample_edges():
    def labels(edges):
        spans = mve.subsamples(edges, month_index(2015, 4))
        return [(month_label(lo) if lo else 0, month_label(hi)) for lo, hi in spans.values()]

    assert labels("as_labelled") == [
        (0, "1955-12"),
        ("1956-01", "1985-12"),
        ("1986-01", "2015-04"),
    ]
    assert labels("year_earlier") == [
        (0, "1954-12"),
        ("1955-01", "1984-12"),
        ("1985-01", "2015-04"),
    ]


def test_recession_dummy_starts_after_the_peak_and_includes_the_trough():
    months = np.arange(month_index(1980, 1), month_index(1980, 9))  # peak 1980-01, trough 1980-07
    assert recession.recession_dummy(months).tolist() == [0, 1, 1, 1, 1, 1, 1, 0]
    assert recession.recession_dummy(months, "peak_month").tolist() == [1, 1, 1, 1, 1, 1, 1, 0]
    # 2007-12 to 2009-06: 18 months after the peak
    assert recession.recession_dummy(np.arange(2007 * 12, 2010 * 12)).sum() == 18


def test_chronology_is_ordered():
    flat = [month_index(*pair) for c in recession.CHRONOLOGY for pair in (c[:2], c[2:])]
    assert flat == sorted(flat) and len(flat) == 30


def test_interaction_regression_hand_checked():
    # Exact line outside recessions: y = 1 + 2 f; inside: y = 4 + 0.5 f.
    f = np.array([0.0, 1.0, 2.0, 0.0, 2.0, 4.0])
    rec = np.array([0.0, 0.0, 0.0, 1.0, 1.0, 1.0])
    y = np.where(rec == 1, 4 + 0.5 * f, 1 + 2 * f)
    got = recession.interaction_cells(y, f, rec, "HC1")
    assert got["beta0"] == pytest.approx(2) and got["beta1_rec"] == pytest.approx(-1.5)
    assert got["R2"] == pytest.approx(1) and got["N"] == 6
    # A residual pattern (1, -2, 1) e in each group is orthogonal to its line, so the
    # coefficients stay and HC0 is the sandwich by hand. Centred f is (-1, 0, 1), with
    # sum of squares 2: var = (1 + 0 + 1) e^2 / 2^2. In recessions (-2, 0, 2) and 8:
    # var = 8 e^2 / 8^2. The difference of two independent slopes adds the variances.
    e = 0.1 * np.array([1, -2, 1, 1, -2, 1])
    got = recession.interaction_cells(y + e, f, rec, "HC0")
    assert got["beta0"] == pytest.approx(2) and got["beta1_rec"] == pytest.approx(-1.5)
    assert got["beta0_se"] == pytest.approx(0.1 * 0.5**0.5)
    assert got["beta1_rec_se"] == pytest.approx(0.1 * 0.625**0.5)
    hc1 = recession.interaction_cells(y + e, f, rec, "HC1")
    assert hc1["beta0_se"] == pytest.approx(0.1 * 0.5**0.5 * 3**0.5)  # n / (n - k) = 6 / 2


# ------------------------------------------------------ offline pipeline


@pytest.mark.parametrize(("table", "computed"), [("II", 66), ("III", 30)])
def test_table_output_shape(capsys, pinned_site, table, computed):
    code, out = run(capsys, "replicate", "moreira-muir", "--table", table, "--full")
    assert code == 5
    rows = list(csv.reader(ln.strip() for ln in out.splitlines() if ln.startswith(f"  {table},")))
    targets = [t for t in read_targets() if t.table == table]
    assert [tuple(r[:5]) for r in rows] == [
        (t.table, t.panel, str(t.page), t.column, t.statistic) for t in targets
    ]
    assert [float(r[5]) for r in rows] == [float(t.published) for t in targets]
    done = [r for r in rows if r[3] in COMPUTED[table]]
    assert len(done) == computed
    for r in done:
        assert r[8] == ("PASS" if float(r[5]) == float(r[6]) else "FAIL")
        assert float(r[7]) == pytest.approx(float(r[6]) - float(r[5]), abs=1e-9)
        assert (r[9] == "null") == (r[8] == "PASS")
        assert r[8] == "PASS" or f"\n  {r[9]}," in out
    for r in rows:
        if r not in done:
            assert r[6] == r[7] == "null" and r[8] == "NOT_REPLICABLE" and f"\n  {r[9]}," in out
    passed = sum(r[8] == "PASS" for r in rows)
    assert f"  computed: {computed}\n  passed: {passed}\n  failed: {computed - passed}\n" in out
    assert f"  not_replicable: {len(rows) - computed}\n  not_implemented: 0\n" in out
    assert "inputs[6]" in out and "look_ahead" in out
    if table == "III":
        assert recession.NBER_URL in out
    else:
        assert "look_ahead_table_II:" in out and "mve_weights[19]" in out
    again = run(capsys, "replicate", "moreira-muir", "--table", table, "--full", "--refresh")
    assert again == (code, out)


def test_mkt_column_of_table_two_is_table_one(pinned_site):
    data = load_families(table_one_pins())
    one = moreira_muir.table_one(data, columns=("Mkt",))["Mkt"].cells
    two = mve.table_two(data, {}, columns=("Mkt",))["Mkt"].cells
    for s in ("alpha", "alpha_se", "N", "R2", "RMSE"):
        assert two["A", s] == pytest.approx(one["A", s])


def test_ff3_mom_portfolio_against_explicit_loops(pinned_site):
    """Panel A and one subsample from the parsed files, with lstsq and plain loops."""
    data = load_families(table_one_pins())
    panel = "B 1956-1985"
    got = mve.table_two(data, {"FF3 Mom": (panel,)}, columns=("FF3 Mom",))["FF3 Mom"]
    ff3, mom = data["ff3"], data["mom"]
    months = range(1927 * 12, 2015 * 12 + 4)
    rows = np.array(
        [
            [*ff3.monthly.values[t - ff3.monthly.first_month, :3], mom.monthly.values[i, 0]]
            for i, t in enumerate(months)
        ]
    )
    b = np.linalg.inv(np.cov(rows.T)) @ rows.mean(axis=0)
    b = b / sum(b)
    np.testing.assert_allclose(got.weights, b)
    momentum = dict(zip(mom.daily.dates.tolist(), mom.daily.values[:, 0], strict=True))
    by_month: dict[int, list[float]] = {}
    for date, row in zip(ff3.daily.dates.tolist(), ff3.daily.values, strict=True):
        if date in momentum:
            r = sum(w * v for w, v in zip(b, [*row[:3], momentum[date]], strict=True))
            by_month.setdefault(date // 10000 * 12 + date // 100 % 100 - 1, []).append(r)
    f = rows @ b
    y = np.array([r / np.var(by_month[t - 1], ddof=1) for r, t in zip(f, months, strict=True)])
    y *= f.std() / y.std()

    def fit(keep):
        x = np.column_stack([np.ones(keep.sum()), 12 * f[keep]])
        return np.linalg.lstsq(x, 12 * y[keep], rcond=None)[0]

    everything = np.ones(f.size, dtype=bool)
    assert got.cells["A", "alpha"] == pytest.approx(fit(everything)[0])
    assert got.cells["A", "original_sharpe"] == pytest.approx(12**0.5 * f.mean() / f.std(ddof=1))
    assert got.cells["A", "managed_sharpe"] == pytest.approx(12**0.5 * y.mean() / y.std(ddof=1))
    t = np.array(months)
    middle = (t >= 1955 * 12) & (t < 1985 * 12)
    assert got.panel_b[panel].n == middle.sum() == 360
    assert got.cells[panel, "alpha"] == pytest.approx(fit(middle)[0])  # same b, same c


def test_five_factor_portfolio_takes_smb_from_the_five_factor_file(pinned_site):
    data = load_families(table_one_pins())
    got = mve.table_two(data, {}, columns=("FF5",))["FF5"]
    table = data["ff5"].monthly
    rows = table.values[: month_index(2015, 4) - table.first_month + 1, :5]
    np.testing.assert_allclose(got.weights, mve.mve_weights(rows))


def assert_bounds_every_portfolio(data):
    """No printed Sharpe ratio exceeds max_sharpe, and neither does any other weight."""
    results = mve.table_two(data, {})
    assert tuple(results) == tuple(mve.PORTFOLIOS)
    for name, r in results.items():
        assert r.max_sharpe >= r.cells["A", "original_sharpe"] - 1e-12, name
        m = mve.common_members(data, mve.PORTFOLIOS[name]).monthly
        rows = m.values[r.managed.months - m.first_month]
        for b in np.random.default_rng(0).normal(size=(50, rows.shape[1])):
            assert r.max_sharpe >= timing.sharpe_ratio(rows @ b) - 1e-12, name
        assert r.max_sharpe == pytest.approx(timing.sharpe_ratio(rows @ mve.mve_weights(rows)))


def test_max_sharpe_bounds_every_portfolio(pinned_site):
    assert_bounds_every_portfolio(load_families(table_one_pins()))


@needs_real_files
def test_max_sharpe_bounds_every_portfolio_on_real_data():
    assert_bounds_every_portfolio(load_families(table_one_pins()))


def test_max_sharpe_hand_checked():
    # Means 1 and 2, variances 4/3 and 16/3, no correlation: mu' Sigma^-1 mu = 3/4 + 3/4.
    r = np.array([[2.0, 4.0], [2.0, 0.0], [0.0, 4.0], [0.0, 0.0]])
    assert mve.max_sharpe(r) == pytest.approx((12 * 1.5) ** 0.5)


SEARCH = replicate.targets_path().with_name("search_conventions.py")


@pytest.mark.skipif(
    # The search never reads the 202406 files.
    not all(
        pinned.pinned_path(p).exists() for p in pinned.PINNED.values() if p.vintage != "202406"
    ),
    reason=f"pinned files of all 2014-2016 vintages not cached; run `python {SEARCH.name}` once",
)
def test_convention_search_reproduces_method_md():
    """Takes a few minutes: every ranking in METHOD.md, recomputed from the pinned files."""
    done = subprocess.run(
        [sys.executable, str(SEARCH), "--check"], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert "METHOD.md matches the search" in done.stdout


def test_return_of_month_t_cannot_change_portfolio_exposure_of_month_t(pinned_site):
    """Given b and c, the exposure in month t uses the portfolio's days to month t-1 only."""
    data = load_families(table_one_pins())
    members = mve.common_members(data, mve.PORTFOLIOS["FF3"])
    b = np.array([0.5, 0.2, 0.3])
    base = moreira_muir.build_managed(mve.portfolio(members, b), "MVE", moreira_muir.CHOSEN)
    t = 400
    days = members.daily.values.copy()
    days[members.daily.months == base.months[t]] *= 2
    shocked = mve.Members(replace(members.daily, values=days), members.monthly)
    new = moreira_muir.build_managed(mve.portfolio(shocked, b), "MVE", moreira_muir.CHOSEN)
    np.testing.assert_array_equal(new.lagged_rv[: t + 1], base.lagged_rv[: t + 1])
    assert new.lagged_rv[t + 1] == pytest.approx(4 * base.lagged_rv[t + 1])  # the test can fail


# --------------------------------------------------------- golden records


@pytest.mark.parametrize("table", ["II", "III"])
def test_golden_record_is_consistent(table):
    g = golden(table)
    extra = mve.MVE.describe() if table == "II" else {"recession_start": recession.RECESSION_START}
    assert g["convention"] == moreira_muir.CHOSEN.describe() | extra
    assert g["inputs"] == {p.id: p.sha256 for pair in table_one_pins().values() for p in pair}
    targets = [t for t in read_targets() if t.table == table and t.column in COMPUTED[table]]
    assert len(targets) == len(g["cells"])
    for t in targets:
        cell = g["cells"]["/".join(filter(None, (t.panel, t.column, t.statistic)))]
        got = round_to(cell["value"], t.decimals)
        assert str(got) == cell["reproduced"]
        assert cell["status"] == ("PASS" if got == t.published else "FAIL")


def test_golden_mkt_values_agree_across_tables():
    one, two = golden("I")["cells"], golden("II")["cells"]
    for s in ("alpha", "alpha_se", "N", "R2", "RMSE"):
        assert two[f"A/Mkt/{s}"] == one[f"A/Mkt/{s}"] and two[f"A/Mkt/{s}"]["status"] == "PASS"


@pytest.mark.parametrize("table", ["II", "III"])
def test_real_files_reproduce_the_golden_record(table):
    if not all(pinned.pinned_path(p).exists() for pair in table_one_pins().values() for p in pair):
        pytest.skip(f"pinned files not cached; run `ff-axi replicate moreira-muir --table {table}`")
    now, g = replicate.golden_record(table), golden(table)
    assert now["inputs"] == g["inputs"] and now["cells"].keys() == g["cells"].keys()
    for key, cell in g["cells"].items():
        assert now["cells"][key]["reproduced"] == cell["reproduced"], key
        assert now["cells"][key]["value"] == pytest.approx(cell["value"], abs=2e-6), key
