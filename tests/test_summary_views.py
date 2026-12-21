"""One month or a date range of factor values, calendar-year returns, and the stated conventions."""

import numpy as np
import pytest
from conftest import make_csv, make_zip
from conftest import run_cli as run
from test_paper_volmanage import scalars, table

from ff_axi.data import DATASETS, load, load_daily


def _ff3():
    t = load(DATASETS["ff3"])
    assert t.first_month % 12 == 0 and t.n_months == 60  # 2000-01 to 2004-12
    return t.values


def test_one_month_prints_its_values_not_annualized_statistics(capsys, site):
    code, out = run(capsys, "summary", "ff3", "--start", "2000-03", "--end", "2000-03")
    assert code == 0
    rows = table(out, "series")
    assert [r[0] for r in rows] == ["2000-03"]
    assert [float(v) for v in rows[0][1:]] == pytest.approx(_ff3()[2], abs=1e-9)
    assert "stats[" not in out and "corr[" not in out
    assert scalars(out)["months"] == "1" and "one month" in out
    assert "series[1]{month,Mkt-RF,SMB,HML,RF}:" in out


def test_a_date_range_prints_every_month_with_series(capsys, site):
    code, out = run(capsys, "summary", "ff3", "--start", "2001-06", "--end", "2001-09", "--series")
    assert code == 0 and "stats[4]" in out  # the statistics stay
    rows = table(out, "series")
    assert [r[0] for r in rows] == ["2001-06", "2001-07", "2001-08", "2001-09"]
    assert [float(v) for v in rows[3][1:]] == pytest.approx(_ff3()[20], abs=1e-9)
    assert "percent per month, not annualized" in out


def test_a_long_series_is_cut_to_a_preview_and_full_prints_it_all(capsys, site):
    code, out = run(capsys, "summary", "ff3-daily", "--series")
    rows = table(out, "series")
    assert code == 0 and len(rows) == 10 and rows[0][0] == "2000-01-03"
    assert "series_shown: 10 of" in out and "--full" in out
    daily = load_daily(DATASETS["ff3-daily"])
    code, out = run(capsys, "summary", "ff3-daily", "--series", "--full")
    assert len(table(out, "series")) == daily.dates.size


def test_daily_values_of_one_month(capsys, site):
    argv = ("summary", "ff3-daily", "--start", "2000-02", "--end", "2000-02")
    code, out = run(capsys, *argv, "--series")
    daily = load_daily(DATASETS["ff3-daily"])
    keep = daily.months == daily.months[np.searchsorted(daily.dates, 20000201)]
    rows = table(out, "series")
    assert code == 0 and len(rows) == int(keep.sum()) and rows[0][0].startswith("2000-02-")
    assert "stats[" in out  # a month of days has statistics


def test_calendar_year_returns_are_compounded(capsys, site):
    code, out = run(capsys, "summary", "ff3", "--by-year")
    assert code == 0
    years = table(out, "years")
    assert [r[0] for r in years] == ["2000", "2001", "2002", "2003", "2004"]
    v = _ff3()
    for k, row in enumerate(years):
        want = (np.prod(1 + v[12 * k : 12 * k + 12] / 100, axis=0) - 1) * 100
        assert [float(x) for x in row[2:]] == pytest.approx(want, abs=6e-3)
        assert row[1] == "12"
    assert "years[5]{year,n,Mkt-RF,SMB,HML,RF}:" in out
    assert "compounded" in out and "stats[4]" in out


def test_a_partial_year_is_marked_by_its_count_and_left_out_of_the_extremes(capsys, site):
    code, out = run(capsys, "summary", "ff3", "--by-year", "--start", "2000-10", "--end", "2003-03")
    assert code == 0
    years = table(out, "years")
    assert [(r[0], r[1]) for r in years] == [
        ("2000", "3"),
        ("2001", "12"),
        ("2002", "12"),
        ("2003", "3"),
    ]
    best = {r[0]: r for r in table(out, "extremes")}
    assert set(best) == {"Mkt-RF", "SMB", "HML"}  # no RF
    for name, col in (("Mkt-RF", 2), ("SMB", 3), ("HML", 4)):
        pair = {y[0]: float(y[col]) for y in years if y[1] == "12"}
        assert best[name][1] == max(pair, key=pair.get) and best[name][3] == min(pair, key=pair.get)
        assert float(best[name][2]) == pytest.approx(max(pair.values()))


def test_calendar_years_of_a_daily_file_compound_the_days(capsys, site):
    _, out = run(
        capsys, "summary", "mom-daily", "--by-year", "--start", "2001-01", "--end", "2002-12"
    )
    mom = load_daily(DATASETS["mom-daily"])
    years = table(out, "years")
    assert [r[0] for r in years] == ["2001", "2002"]
    rows = mom.dates // 10000 == 2001
    want = (np.prod(1 + mom.values[rows, 0] / 100) - 1) * 100
    assert float(years[0][2]) == pytest.approx(want, abs=6e-3)
    assert years[0][1] == str(int(rows.sum()))


def test_a_missing_return_leaves_the_year_empty(capsys, site):
    rows = [((2000 + i // 12) * 100 + i % 12 + 1, [1.0, 2.0, 3.0, 0.1]) for i in range(24)]
    rows[5][1][1] = -99.99
    text = make_csv(["Mkt-RF", "SMB", "HML", "RF"], rows)
    (site / "F-F_Research_Data_Factors_CSV.zip").write_bytes(make_zip("x", text))
    code, out = run(capsys, "summary", "ff3", "--by-year", "--refresh")
    years = table(out, "years")
    assert code == 0 and years[0][3] == "null" and years[1][3] != "null"


def test_every_summary_states_its_conventions_in_one_line(capsys, site):
    _, out = run(capsys, "summary", "ff3")
    line = scalars(out)["conventions"]
    for fact in (
        "sample sd (n-1)",
        "x12",
        "sqrt12",
        "wealth that starts at 1",
        "RF is not subtracted",
    ):
        assert fact in line, fact
    _, out = run(capsys, "summary", "ff3-daily", "--start", "2000-01", "--end", "2000-06")
    assert "x252" in scalars(out)["conventions"] and "sqrt252" in scalars(out)["conventions"]
    _, out = run(capsys, "summary", "ff3", "--by-year")
    assert "compounded" in scalars(out)["conventions"]
    assert "units" not in scalars(out)


def test_the_help_line_points_to_the_values_and_the_years(capsys, site):
    _, out = run(capsys, "summary", "ff3", "--start", "2000-01", "--end", "2000-12")
    assert "--series" in out and "--by-year" in out
    _, out = run(capsys, "summary", "ff3", "--start", "2030-01")
    assert "status: empty" in out


def test_series_and_by_year_options_have_examples_in_help(capsys):
    from ff_axi import cli

    command = cli.build_parser().commands["summary"]
    assert any("--by-year" in line for line in command.epilog.splitlines())
    assert any("--series" in line for line in command.epilog.splitlines())


def test_one_month_with_by_year_still_prints_its_year(capsys, site):
    argv = ("summary", "ff3", "--start", "2000-03", "--end", "2000-03", "--by-year")
    code, out = run(capsys, *argv)
    assert code == 0 and table(out, "years")[0][:2] == ["2000", "1"]
    assert "extremes[" not in out  # one month is no complete year
