"""Daily datasets and `volmanage --method moreira-muir`, offline."""

import csv
from dataclasses import replace

import numpy as np
import pytest
from conftest import daily_csv, make_csv, make_zip
from conftest import run_cli as run

from ff_axi import moreira_muir
from ff_axi.data import DATASETS, DailyTable, Table, load, load_daily, month_index
from ff_axi.errors import AxiError
from ff_axi.paper_volmanage import MIN_HISTORY, expanding_constants, paper_volmanage
from ff_axi.replicate import load_families, table_one_pins

FIRST = month_index(2000, 1)
PAPER = ("--method", "moreira-muir")


def scalars(out: str) -> dict[str, str]:
    return dict(ln.split(": ", 1) for ln in out.splitlines() if ": " in ln and ln[0] != " ")


def table(out: str, name: str) -> list[list[str]]:
    lines = out.splitlines()
    at = next(i for i, ln in enumerate(lines) if ln.startswith(f"{name}["))
    n = int(lines[at].split("[")[1].split("]")[0])
    return list(csv.reader(ln.strip() for ln in lines[at + 1 : at + 1 + n]))


def pair(monthly: np.ndarray, daily: np.ndarray) -> tuple[Table, DailyTable]:
    """One factor from 2000-01; daily has one row of returns per month."""
    n, k = daily.shape
    dates = [
        ((2000 + i // 12) * 100 + i % 12 + 1) * 100 + d for i in range(n) for d in range(3, 3 + k)
    ]
    return (
        Table("202609", "CRSP", ("F",), FIRST, monthly[:, None]),
        DailyTable("202609", "CRSP", ("F",), np.array(dates), daily.reshape(-1, 1)),
    )


def synthetic(n: int = 80, seed: int = 4) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    size = rng.uniform(0.3, 2, (n, 1))
    return rng.normal(0.6, 4, n), rng.normal(0, 1, (n, 5)) * size


# ------------------------------------------------------- daily datasets


def test_list_shows_daily_datasets(capsys, site):
    code, out = run(capsys, "list", "--full")
    assert code == 0
    assert "id,region,factors,start,end,months,vintage,status,frequency,days,source" in out
    rows = {r[0]: r for r in table(out, "datasets")}
    assert list(rows) == list(DATASETS)
    f3 = rows["ff3-daily"]
    assert f3[3:9] == ["2000-01-03", "2004-12-31", "60", "202609", "ok", "daily"]
    assert f3[9:] == [str(np.busday_count("2000-01-01", "2005-01-01")), "CRSP"]
    assert rows["ff3"][8:] == ["monthly", "null", "CRSP"]


def test_unavailable_daily_file_is_reported(capsys, site):
    (site / "F-F_Momentum_Factor_daily_CSV.zip").unlink()
    code, out = run(capsys, "list", "--full")
    assert code == 4 and "mom-daily,US,Mom,null,null,null,null,unavailable,daily,null,null" in out


def test_daily_summary_annualizes_with_252_days(capsys, site):
    days = [20200131, 20200203, 20200204, 20200302]
    text = daily_csv(["Mom"], list(zip(days, [[9.0], [1.0], [3.0], [-9.0]], strict=True)))
    (site / "F-F_Momentum_Factor_daily_CSV.zip").write_bytes(make_zip("m", text))
    code, out = run(
        capsys, "summary", "mom-daily", "--start", "2020-02", "--end", "2020-02", "--refresh"
    )
    assert code == 0
    # returns 1 and 3: mean 2 x 252 = 504; standard deviation sqrt(2) x sqrt(252) = 22.45
    assert table(out, "stats") == [["Mom", "2", "504", "22.45", "22.45", "0"]]
    got = scalars(out)
    assert got["window"] == "2020-02-03..2020-02-04" and got["days"] == "2"
    assert "mean x252 and vol x sqrt252" in got["conventions"] and "source" in got


def test_daily_summary_empty_window_and_errors(capsys, site):
    code, out = run(capsys, "summary", "ff3-daily", "--start", "2030-01")
    assert code == 0 and "status: empty" in out and "covers 2000-01-03..2004-12-31" in out
    code, out = run(capsys, "summary", "ff3-daily", "--start", "2004-02", "--end", "2004-01")
    assert code == 2 and "code: bad_window" in out
    code, out = run(capsys, "summary", "F-F_Momentum_Factor_daily")
    assert code == 0 and "dataset: mom-daily" in out


# -------------------------------------------------------------- formulas


def test_managed_return_hand_checked():
    """Monthly returns 5, 2, 2, -2 over daily variances 2, 4, 2 of the months before."""
    daily = np.array([[1.0, -1.0], [2**0.5, -(2**0.5)], [0.0, 2.0], [7.0, 7.0]])
    monthly, days = pair(np.array([5.0, 2.0, 2.0, -2.0]), daily)
    res = paper_volmanage("F", monthly, days)
    unscaled = np.array([2 / 2, 2 / 4, -2 / 2])
    c = np.std([5, 2, 2, -2], ddof=1) / np.std(unscaled, ddof=1)
    assert res.months.tolist() == [FIRST + 1, FIRST + 2, FIRST + 3]
    np.testing.assert_allclose(res.weight, [c / 2, c / 4, c / 2])
    np.testing.assert_allclose(res.managed, c * unscaled)
    assert res.fit.n == 3


def test_expanding_constant_hand_checked():
    f = np.where(np.arange(40) % 2 == 0, 1.0, -1.0)
    rv = np.full(40, 4.0)
    rv[38:] = 1e9  # only months from 38 on
    c = expanding_constants(f, rv)
    assert np.isnan(c[:MIN_HISTORY]).all()
    np.testing.assert_allclose(c[MIN_HISTORY : 38 + 1], 4)  # std(f) / std(f / 4)
    assert c[39] != pytest.approx(4)


@pytest.mark.parametrize("t", [36 + 1, 50, 78])
def test_month_t_cannot_change_the_expanding_weight_of_month_t(t):
    f, d = synthetic()
    f2, d2 = f.copy(), d.copy()
    f2[t] += 30
    d2[t] = d2[t] * 5 + 1
    old, new = (paper_volmanage("F", *pair(*x), "expanding") for x in ((f, d), (f2, d2)))
    i = int(np.flatnonzero(old.months == FIRST + t)[0])
    np.testing.assert_array_equal(new.weight[: i + 1], old.weight[: i + 1])
    np.testing.assert_array_equal(new.c[: i + 1], old.c[: i + 1])
    assert new.weight[i + 1] < old.weight[i + 1] * 0.5  # the test can fail
    assert new.c[i + 1] != old.c[i + 1]
    full = [paper_volmanage("F", *pair(*x)).c[0] for x in ((f, d), (f2, d2))]
    assert full[0] != full[1]  # the paper's c does look ahead


def test_window_rules():
    monthly, daily = pair(*synthetic())
    a, b = FIRST + 45, FIRST + 70
    every = paper_volmanage("F", monthly, daily, "expanding")
    part = paper_volmanage("F", monthly, daily, "expanding", a, b)
    assert every.months[0] == FIRST + 1 + MIN_HISTORY
    inside = (every.months >= a) & (every.months <= b)
    np.testing.assert_array_equal(part.weight, every.weight[inside])  # history is kept
    assert part.fit.n == 26
    part = paper_volmanage("F", monthly, daily, "full", a, b)
    u = monthly.values[45:71, 0] * part.weight / part.c
    assert part.c[0] == pytest.approx(np.std(monthly.values[45:71, 0], ddof=1) / np.std(u, ddof=1))
    with pytest.raises(AxiError) as e:
        paper_volmanage("F", monthly, daily, "full", a, a + 1)
    assert e.value.code == "insufficient_data"


def test_equals_the_replication_on_the_paper_sample(pinned_site):
    """Same files and window as Table I: the same numbers, so the same construction."""
    data = load_families(table_one_pins())
    one = moreira_muir.table_one(data, columns=("SMB",))["SMB"]
    monthly, daily = data["ff3"].monthly, data["ff3"].daily
    res = paper_volmanage("SMB", monthly, daily, end=moreira_muir.CHOSEN.end_month)
    assert res.c[0] == pytest.approx(one.c)
    assert res.fit.n == one.cells["A", "N"]
    assert res.fit.coef == pytest.approx([one.cells["A", "alpha"], one.cells["A", "beta"]])
    assert res.fit.rmse() == pytest.approx(one.cells["A", "RMSE"])


# --------------------------------------------------------------- command


@pytest.mark.parametrize("c", ["full", "expanding"])
def test_command_against_explicit_loops(capsys, site, c):
    argv = ("volmanage", "ff3", "--factor", "SMB", *PAPER, "--c", c, "--series")
    code, out = run(capsys, *argv)
    assert code == 0
    assert run(capsys, "volmanage", "ff3-daily", *argv[2:]) == (code, out)  # either id
    monthly, daily = load(DATASETS["ff3"]), load_daily(DATASETS["ff3-daily"])
    f = monthly.values[:, 1].tolist()
    days: dict[int, list[float]] = {}
    for m, v in zip(daily.months.tolist(), daily.values[:, 1].tolist(), strict=True):
        days.setdefault(m - monthly.first_month, []).append(v)
    u = [None] + [f[t] / np.var(days[t - 1], ddof=1) for t in range(1, 60)]
    x, y, constants = [], [], []
    for t in range(1 if c == "full" else 37, 60):
        if c == "full":
            k = np.std(f, ddof=1) / np.std(u[1:], ddof=1)
        else:
            k = np.std(f[1:t], ddof=1) / np.std(u[1:t], ddof=1)
        x.append(f[t])
        y.append(k * u[t])
        constants.append(k)
    beta = np.cov(x, y)[0, 1] / np.var(x, ddof=1)
    alpha = np.mean(y) - beta * np.mean(x)
    e = np.array(y) - alpha - beta * np.array(x)
    n, rmse = len(x), 12 * np.sqrt((e**2).sum() / (len(x) - 2))
    z = np.array(x) - np.mean(x)
    beta_se = np.sqrt((z**2 * e**2).sum()) / (z**2).sum() * np.sqrt(n / (n - 2))
    g = 1 / n - np.mean(x) * z / (z**2).sum()
    alpha_se = 12 * np.sqrt((g**2 * e**2).sum() * n / (n - 2))
    got = scalars(out)
    reg = {r[0]: [float(v) for v in r[1:]] for r in table(out, "regression")}
    assert reg["alpha"][:2] == pytest.approx([12 * alpha, alpha_se], abs=6e-5)
    assert reg["beta"][:2] == pytest.approx([beta, beta_se], abs=6e-5)
    assert reg["alpha"][2] == pytest.approx(12 * alpha / alpha_se, abs=6e-3)
    assert reg["beta"][2] == pytest.approx(beta / beta_se, abs=6e-3)
    expected = {
        "N": n,
        "R2": np.corrcoef(x, y)[0, 1] ** 2,
        "RMSE": rmse,
        "appraisal_ratio": 12 * alpha / rmse * 12**0.5,
        "raw_sharpe": np.mean(x) / np.std(x, ddof=1) * 12**0.5,
        "managed_sharpe": np.mean(y) / np.std(y, ddof=1) * 12**0.5,
        "c": constants[-1],
    }
    for key, value in expected.items():
        assert float(got[key]) == pytest.approx(value, abs=6e-5), key
    series = table(out, "series")
    assert [float(r[2]) for r in series] == pytest.approx(constants, abs=6e-7)
    assert [float(r[4]) for r in series] == pytest.approx(y, abs=6e-5)
    assert got["c_mode"] == c
    assert ("looks ahead" if c == "full" else "no look-ahead") in got["c_detail"]
    assert got["window"] == ("2000-02..2004-12" if c == "full" else "2003-02..2004-12")
    assert [r[:4] for r in table(out, "inputs")] == [
        ["ff3", "monthly", "202609", "CRSP"],
        ["ff3-daily", "daily", "202609", "CRSP"],
    ]


def test_full_is_the_default_c(capsys, site):
    argv = ("volmanage", "mom", "--factor", "Mom", *PAPER)
    assert run(capsys, *argv) == run(capsys, *argv, "--c", "full")


def test_vintage_mismatch_is_shown(capsys, site):
    run(capsys, "volmanage", "mom", "--factor", "Mom", *PAPER)
    _, out = run(capsys, "volmanage", "mom", "--factor", "Mom", *PAPER)
    assert "vintages_match: true" in out
    rows = [(200001 + i, [float(i % 3)]) for i in range(12)]
    (site / "F-F_Momentum_Factor_CSV.zip").write_bytes(
        make_zip("m", make_csv(["Mom"], rows, vintage="202612"))
    )
    (site.parent / "cache" / "F-F_Momentum_Factor_CSV.zip").unlink()
    _, out = run(capsys, "volmanage", "mom", "--factor", "Mom", *PAPER)
    assert "vintages_match: false" in out and "--refresh` to bring both files" in out


@pytest.mark.parametrize(
    ("argv", "exit_code", "code"),
    [
        (("ff3", "--factor", "SMB", *PAPER, "--window", "12"), 2, "usage"),
        (("ff3", "--factor", "SMB", *PAPER, "--scaling", "full"), 2, "usage"),
        (("ff3", "--factor", "SMB", *PAPER, "--max-leverage", "2"), 2, "usage"),
        (("ff3", "--factor", "SMB", *PAPER, "--min-months", "36"), 2, "usage"),
        (("ff3", "--factor", "SMB", "--c", "full"), 2, "usage"),
        (("ff3-daily", "--factor", "SMB"), 2, "usage"),
        (("ff3", "--factor", "SMB", "--method", "other"), 2, "usage"),
        (("ff3", "--factor", "SMB", *PAPER, "--start", "2004-2"), 2, "bad_value"),
        (
            ("ff3", "--factor", "SMB", *PAPER, "--start", "2004-02", "--end", "2004-01"),
            2,
            "bad_window",
        ),
        (("ff3", "--factor", "Nope", *PAPER), 3, "unknown_factor"),
        (("ff3", "--factor", "RF", *PAPER), 3, "unknown_factor"),
        (("europe5", "--factor", "SMB", *PAPER), 3, "no_daily_data"),
        (("ff9", "--factor", "SMB", *PAPER), 3, "unknown_dataset"),
        (("ff3", "--factor", "SMB", *PAPER, "--start", "2004-11"), 4, "insufficient_data"),
    ],
)
def test_structured_errors(capsys, site, argv, exit_code, code):
    got, out = run(capsys, "volmanage", *argv)
    assert got == exit_code and f"\ncode: {code}\nexit: {exit_code}" in out


def test_empty_window_is_explicit(capsys, site):
    argv = ("volmanage", "ff3", "--factor", "SMB", *PAPER, "--c", "expanding", "--end", "2002-12")
    code, out = run(capsys, *argv)
    assert code == 0 and "status: empty" in out and "from 2003-02 to 2004-12" in out


def test_gap_in_the_daily_file_is_an_error():
    monthly, daily = pair(*synthetic())
    keep = daily.months != FIRST + 20
    broken = replace(daily, dates=daily.dates[keep], values=daily.values[keep])
    with pytest.raises(AxiError) as e:
        paper_volmanage("F", monthly, broken)
    assert e.value.code == "missing_data"
