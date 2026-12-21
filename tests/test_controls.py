"""Tables VI and VII: formulas by hand, look-ahead, the offline pipeline and golden records."""

import csv
import json
from dataclasses import replace

import numpy as np
import pytest
from conftest import run_cli as run
from test_integrity import needs_real_files, previous_month, read_rows, robust_ols

from ff_axi import common_volatility, moreira_muir, mve, replicate, report, risk_parity
from ff_axi.common_volatility import CommonConvention, first_component, variance_weights
from ff_axi.data import DailyTable, Table, month_index
from ff_axi.replicate import (
    load_families,
    pins_for_tables,
    read_targets,
    round_to,
    table_one_pins,
)
from ff_axi.risk_parity import RiskParityConvention, parity_weights

COMPUTED = {"VI": tuple(mve.PORTFOLIOS), "VII": tuple(moreira_muir.FACTORS)}
STATISTICS = ("alpha", "alpha_se", "N", "R2", "RMSE")


def golden(table: str) -> dict:
    return json.loads(
        replicate.targets_path().with_name(f"golden_table_{table}.json").read_text("utf-8")
    )


def cell_rows(out: str, table: str) -> list[list[str]]:
    return list(csv.reader(ln.strip() for ln in out.splitlines() if ln.startswith(f"  {table},")))


# ------------------------------------------------------------- formulas


def members(monthly: np.ndarray) -> mve.Members:
    """Two factors from 2000-01; three trading days a month, scaled copies of the month."""
    n = len(monthly)
    labels = [(2000 + i // 12) * 100 + i % 12 + 1 for i in range(n)]
    dates = np.array([ym * 100 + d for ym in labels for d in (3, 4, 5)])
    daily = np.vstack([row * k for row in monthly for k in (-1.0, 0.0, 1.0)])
    return mve.Members(
        DailyTable("201509", "CRSP", ("a", "b"), dates, daily),
        Table("201509", "CRSP", ("a", "b"), month_index(2000, 1), monthly),
    )


def test_inverse_volatility_weights_hand_checked():
    # 1/2, 1/4, 1/4 sum to one already; a common scale does not matter.
    np.testing.assert_allclose(
        risk_parity.inverse_volatility_weights(np.array([2.0, 4.0, 4.0])), [0.5, 0.25, 0.25]
    )
    np.testing.assert_allclose(
        risk_parity.inverse_volatility_weights(np.array([[10.0, 30.0]])), [[0.75, 0.25]]
    )


def test_parity_window_is_the_36_months_before_t():
    # a alternates +-1. b alternates +-3, but +-1 in the last 36 of the first 40 months.
    sign = np.where(np.arange(60) % 2 == 0, 1.0, -1.0)
    size = np.where(np.arange(60) < 4, 100.0, 3.0)
    m = members(np.column_stack([sign, sign * size]))
    first = m.monthly.first_month
    w = parity_weights(m, np.array([first + 40, first + 39]))
    np.testing.assert_allclose(w[0], [0.75, 0.25])  # months 4 to 39: volatility ratio 1 to 3
    assert w[1, 1] < 0.1  # month 3, with size 100, is still in this window


def test_parity_start_rules():
    sign = np.where(np.arange(50) % 2 == 0, 1.0, -1.0)
    m = members(np.column_stack([sign, 3 * sign]))
    months = m.monthly.first_month + np.arange(50)

    def weight(start, volatility="monthly"):
        return parity_weights(m, months, RiskParityConvention(volatility, start))[:, 0]

    np.testing.assert_allclose(weight("expanding"), [0.5, 0.5] + [0.75] * 48)
    np.testing.assert_allclose(weight("equal"), [0.5] * 36 + [0.75] * 14)
    dropped = weight("drop")
    assert np.isnan(dropped[:36]).all()
    np.testing.assert_allclose(dropped[36:], 0.75)
    # One past month is enough for daily returns.
    np.testing.assert_allclose(weight("expanding", "daily"), [0.5] + [0.75] * 49)


@pytest.mark.parametrize("volatility", ["monthly", "daily"])
def test_returns_from_month_t_on_cannot_change_the_parity_weight_of_month_t(volatility):
    r = np.random.default_rng(7).normal(0, 3, (80, 2))
    shocked = r.copy()
    shocked[50:] = shocked[50:] * 9 + 5
    months = month_index(2000, 1) + np.arange(80)
    conv = RiskParityConvention(volatility)
    old, new = (parity_weights(members(x), months, conv) for x in (r, shocked))
    np.testing.assert_array_equal(new[:51], old[:51])
    shocked = r.copy()
    shocked[50, 0] *= 9
    assert parity_weights(members(shocked), months, conv)[51, 0] < old[51, 0]  # the test can fail


def test_two_regressor_ols_hand_checked():
    # Orthogonal +-1 regressors on four months, each twice: coefficients are plain averages.
    # y = 1 + 2 x + 3 z + e with e = +-0.5 within each pair, orthogonal to every regressor.
    x = np.array([1.0, 1, -1, -1] * 2)
    z = np.array([1.0, -1, 1, -1] * 2)
    e = np.array([0.5] * 4 + [-0.5] * 4)
    fit = moreira_muir.ols(1 + 2 * x + 3 * z + e, x, z)
    np.testing.assert_allclose(fit.coef, [1, 2, 3])
    # X'X = 8 I and sum e^2 x x' = 2 I, so each HC0 variance is 2 / 64.
    np.testing.assert_allclose(fit.se_hc0, (2 / 64) ** 0.5)
    np.testing.assert_allclose(fit.se_hc1, (2 / 64 * 8 / 5) ** 0.5)
    assert fit.rmse() == pytest.approx((2 / 5) ** 0.5)
    assert fit.r2 == pytest.approx(1 - 2 / (8 * 4 + 8 * 9 + 2))


def test_first_component_hand_checked():
    # Perfectly correlated columns, the second with twice the spread of the first.
    x = np.array([[1.0, 2.0], [2.0, 4.0], [3.0, 6.0]])
    v, share = first_component(x, "covariance")
    np.testing.assert_allclose(v, np.array([1, 2]) / 5**0.5)
    assert share == pytest.approx(1)
    v, _ = first_component(x, "correlation")
    np.testing.assert_allclose(v, np.array([1, 1]) / 2**0.5)
    np.testing.assert_allclose(variance_weights(x, CommonConvention()), [0.5, 0.5])
    standardized = variance_weights(x, CommonConvention(score="standardized"))
    np.testing.assert_allclose(standardized, [2 / 3, 1 / 3])  # divided by 1 and 2
    np.testing.assert_allclose(variance_weights(x, CommonConvention("covariance")), [1 / 3, 2 / 3])


def test_common_scaling_hand_checked():
    # Returns 2, 2, -2 over 1, 2, 1 give 2, 1, -2 before c, and c restores the volatility.
    f, scale = {10: 5.0, 11: 2.0, 12: 2.0, 13: -2.0}, {10: 1.0, 11: 2.0, 12: 1.0}
    m = moreira_muir.manage("x", f, scale, replace(moreira_muir.CHOSEN, end_month=13))
    assert m.months.tolist() == [11, 12, 13]
    np.testing.assert_allclose(m.managed / m.c, [2, 1, -2])
    assert m.c == pytest.approx(np.std([5, 2, 2, -2], ddof=1) / np.std([2, 1, -2], ddof=1))


# ------------------------------------------------------ offline pipeline


@pytest.mark.parametrize(("table", "computed", "no_data"), [("VI", 25, 15), ("VII", 30, 15)])
def test_table_output_shape(capsys, pinned_site, table, computed, no_data):
    code, out = run(capsys, "replicate", "moreira-muir", "--table", table, "--full")
    assert code == 5
    rows = cell_rows(out, table)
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
    for r in rows:
        assert r[9] == "null" or f"\n  {r[9]}," in out
        if r not in done:
            assert r[6] == r[7] == "null"
            assert r[8] == "NOT_REPLICABLE"
    passed = sum(r[8] == "PASS" for r in rows)
    assert f"  computed: {computed}\n  passed: {passed}\n  failed: {computed - passed}\n" in out
    assert len(rows) == computed + no_data
    assert f"  not_replicable: {no_data}\n  not_implemented: 0\n" in out
    assert f"method_table_{table}:" in out and f"look_ahead_table_{table}:" in out
    assert out.startswith("vintage: 201509\n") and "inputs[6]" in out
    assert all(r[8] == "PASS" for r in done if r[4] == "N")
    again = run(capsys, "replicate", "moreira-muir", "--table", table, "--full", "--refresh")
    assert again == (code, out)


def test_mkt_column_of_table_six_is_the_table_two_regression(pinned_site):
    """Mkt alone: the risk parity factor is the market, and the collinear control is left out."""
    data = load_families(table_one_pins())
    two = mve.table_two(data, {}, columns=("Mkt",))
    six = risk_parity.table_six(data, two)["Mkt"]
    assert six.cells == {s: two["Mkt"].cells["A", s] for s in STATISTICS}
    assert six.parity_beta is None and six.mean_weights.tolist() == [1]


def test_parity_column_against_explicit_loops(pinned_site):
    data = load_families(table_one_pins())
    two = mve.table_two(data, {}, columns=("FF5",))
    got = risk_parity.table_six(data, two)["FF5"]
    values = data["ff5"].monthly.values[:, :5].tolist()
    parity = []
    for i in range(1, 622):
        past = values[max(0, i - 36) : i]
        sigma = [np.std(column, ddof=1) if len(past) > 1 else 1 for column in zip(*past)]
        total = sum(1 / s for s in sigma)
        parity.append(sum(r / s / total for r, s in zip(values[i], sigma, strict=True)))
    managed = two["FF5"].managed
    x = [[1.0, 12 * f, 12 * p] for f, p in zip(managed.buy_hold, parity, strict=True)]
    b, se, r2, rmse = robust_ols((12 * managed.managed).tolist(), x)
    expected = dict(zip(STATISTICS, (b[0], se[0], 621, r2, rmse), strict=True))
    assert got.cells == pytest.approx(expected)
    assert got.parity_beta == pytest.approx(b[2]) and got.short_window_months == 35


def test_common_series_uses_past_variance_and_one_scale_for_all(pinned_site):
    data = load_families(table_one_pins())
    result = common_volatility.table_seven(data)
    assert result.series.first_month == month_index(1926, 11)
    assert (result.series.values > 0).all()
    starts = {n: f.start for n, f in result.factors.items()}
    assert starts == {
        **dict.fromkeys(("Mkt", "SMB", "HML"), month_index(1926, 12)),
        "Mom": month_index(1927, 1),
        **dict.fromkeys(("RMW", "CMA"), month_index(1963, 7)),
    }
    # Given the loadings, the score of a month is a weighted sum of that month's variances.
    t = month_index(1980, 5)
    own = [
        data[fam].realized_variance(col, "var_ddof1")[t]
        for fam, col in (moreira_muir.FACTORS[n] for n in result.series.members)
    ]
    score = result.series.values[t - result.series.first_month]
    assert score == pytest.approx(float(np.dot(own, result.series.weights)))
    with pytest.raises(common_volatility.NonPositiveScore):
        common_volatility.common_series(data, common=CommonConvention(score="centred"))


# ----------------------------------------------- real files, and the record


@needs_real_files
def test_real_tables_recomputed_independently(capsys):
    """FF3 of Table VI, Mkt and RMW of Table VII from the raw files, without package formulas."""
    names = ("Mkt-RF", "SMB", "HML")
    monthly = {f: read_rows(f, "monthly") for f in ("ff3", "mom", "ff5")}
    daily: dict[str, dict[str, list[list[float]]]] = {}
    for f, columns in (("ff3", names), ("mom", ("Mom",))):
        daily[f] = {}
        for day, row in read_rows(f, "daily").items():
            values = [row[c] if c in row else row["UMD"] for c in columns]
            daily[f].setdefault(day[:6], []).append(values)
    months = [m for m in sorted(monthly["ff3"]) if m <= "201504"]
    mine = {}

    def record(table, column, y, x):
        b, se, r2, rmse = robust_ols(y, x)
        mine[table, column] = dict(zip(STATISTICS, (b[0], se[0], len(y), r2, rmse), strict=True))

    returns = np.array([[monthly["ff3"][m][c] for c in names] for m in months])
    w = np.linalg.inv(np.cov(returns.T)) @ returns.mean(axis=0)
    static = returns @ (w / w.sum())
    unscaled, parity = [], []
    for i in range(1, len(months)):
        days = np.array(daily["ff3"][months[i - 1]]) @ (w / w.sum())
        unscaled.append(static[i] / np.var(days, ddof=1))
        past = returns[max(0, i - 36) : i]
        inverse = 1 / past.std(axis=0, ddof=1) if i > 1 else np.ones(3)
        parity.append(returns[i] @ inverse / inverse.sum())
    y = np.array(unscaled) * np.std(static, ddof=1) / np.std(unscaled, ddof=1)
    rows = [[1.0, 12 * f, 12 * p] for f, p in zip(static[1:], parity, strict=True)]
    record("VI", "FF3", (12 * y).tolist(), rows)

    common = [m for m in months if m in daily["mom"] and m < "201504"]
    rv = np.array(
        [
            [*np.var(daily["ff3"][m], axis=0, ddof=1), *np.var(daily["mom"][m], axis=0, ddof=1)]
            for m in common
        ]
    )
    v = np.linalg.svd((rv - rv.mean(axis=0)) / rv.std(axis=0))[2][0]
    score = dict(zip(common, rv @ np.abs(v), strict=True))
    for paper, family, column in (("Mkt", "ff3", "Mkt-RF"), ("RMW", "ff5", "RMW")):
        series = {m: r[column] for m, r in monthly[family].items() if m <= "201504"}
        used = [m for m in series if previous_month(m) in score]
        f = np.array([series[m] for m in used])
        u = f / [score[previous_month(m)] for m in used]
        y = 12 * u * np.std(list(series.values()), ddof=1) / np.std(u, ddof=1)
        record("VII", paper, y.tolist(), [[1.0, 12 * r] for r in f])

    outputs = {
        t: run(capsys, "replicate", "moreira-muir", "--table", t, "--full")[1] for t in COMPUTED
    }
    decimals = {(t.table, t.column, t.statistic): t.decimals for t in read_targets()}
    for (table, column), values in mine.items():
        cli = {r[4]: r for r in cell_rows(outputs[table], table) if r[3] == column}
        assert cli.keys() == values.keys()
        for s, value in values.items():
            rounded = round(float(value), decimals[table, column, s])
            assert rounded == float(cli[s][6]), (table, column, s)
            assert cli[s][8] == ("PASS" if rounded == float(cli[s][5]) else "FAIL")


@pytest.mark.parametrize("table", ["VI", "VII"])
def test_golden_record_is_consistent(table):
    g = golden(table)
    extra = (
        mve.MVE.describe() | risk_parity.RISK_PARITY.describe()
        if table == "VI"
        else common_volatility.COMMON.describe()
    )
    assert g["convention"] == moreira_muir.CHOSEN.describe() | extra
    assert g["inputs"] == {
        p.id: p.sha256 for pair in pins_for_tables((table,)).values() for p in pair
    }
    targets = [t for t in read_targets() if t.table == table and t.column in COMPUTED[table]]
    assert len(targets) == len(g["cells"])
    for t in targets:
        cell = g["cells"][f"{t.column}/{t.statistic}"]
        got = round_to(cell["value"], t.decimals)
        assert str(got) == cell["reproduced"]
        assert cell["status"] == ("PASS" if got == t.published else "FAIL")
    if table == "VI":
        two = golden("II")["cells"]
        assert all(g["cells"][f"Mkt/{s}"] == two[f"A/Mkt/{s}"] for s in STATISTICS)


@needs_real_files
@pytest.mark.parametrize("table", ["VI", "VII"])
def test_real_files_reproduce_the_golden_record(table):
    now, g = replicate.golden_record(table), golden(table)
    assert now["inputs"] == g["inputs"] and now["cells"].keys() == g["cells"].keys()
    for key, cell in g["cells"].items():
        assert now["cells"][key]["reproduced"] == cell["reproduced"], key
        assert now["cells"][key]["value"] == pytest.approx(cell["value"], abs=2e-6), key


# ---------------------------------------------- the 0.33 appraisal ratio


def test_appraisal_text_cites_cells_that_exist():
    """Table II prints 0.33; Table I has no appraisal ratio and only implies it."""
    at = {(t.table, t.panel, t.column, t.statistic): t for t in read_targets()}
    ratio = at["II", "A", "Mkt", "appraisal_ratio"]
    alpha, rmse = at["I", "A", "Mkt", "alpha"], at["I", "A", "Mkt", "RMSE"]
    printed = at["V", "A", "realized_variance", "appraisal_ratio"]
    assert not any(k[0] == "I" and k[3] == "appraisal_ratio" for k in at)
    implied = 12**0.5 * float(alpha.published) / float(rmse.published)
    assert round_to(implied, 2) == ratio.published != printed.published
    reason = replicate.REASONS["paper_appraisal_inconsistent"]
    assert f"Table II (p. {ratio.page}, Panel A, Mkt) prints an appraisal ratio of 0.33" in reason
    assert f"Table I (p. {alpha.page}) implies it: alpha 4.86 and RMSE 51.39" in reason
    assert "Table V prints 0.34" in reason
    assert [str(t.published) for t in (ratio, alpha, rmse, printed)] == [
        "0.33",
        "4.86",
        "51.39",
        "0.34",
    ]
    decision = report.FAIL_GROUPS["paper_appraisal_inconsistent"][2]
    assert "Table II prints 0.33" in decision and "Table I implies it" in decision
    method = replicate.targets_path().with_name("METHOD.md").read_text("utf-8")
    for text in (decision, reason, method):
        assert "Table I prints 0.33" not in text
    assert "the paper's Table II (p. 1622) prints 0.33 for the same ratio" in method


def test_figures_quoted_in_reasons_and_report_are_those_of_method_md():
    method = replicate.targets_path().with_name("METHOD.md").read_text("utf-8")
    for row in (
        "| 1 | 16 | 99 | correlation | raw | longest |",
        "| 4 | 12 | 125 | covariance | standardized | renormalized |",
        "| average of the four variances | 20 | 72 | 5 |",
        "| SMB | alpha | 0.24 | 0.3089 | 0.2658 |",
        "| Mom | alpha | 11.00 | 10.9247 | 11.0007 |",
        "| 5.0152 | 5.00 |",
        "| 1.0022 | 1.00 |",
        "| 0.2172 | 0.23 |",
        "| 34.4553 | 34.30 |",
    ):
        assert row in method
