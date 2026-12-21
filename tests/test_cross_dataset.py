"""Factors from different French datasets in one regression, merged by month or by day."""

import numpy as np
import pytest
from conftest import run_cli as run
from test_paper_volmanage import scalars, table

from ff_axi.data import DATASETS, load, load_daily
from ff_axi.moreira_muir import ols
from ff_axi.regression import grs

MOM_ON_FF3 = ("regress", "ff3", "--y", "Mom", "--x", "Mkt-RF,SMB,HML")


def _aligned():
    """Mom and the three factors, on the 60 months that ff3 and mom share."""
    ff3, mom = load(DATASETS["ff3"]), load(DATASETS["mom"])
    assert (ff3.first_month, ff3.n_months) == (mom.first_month, mom.n_months)
    return mom.values[:, 0], ff3.values[:, :3]


def test_mom_on_ff3_merges_the_two_files_by_month(capsys, site):
    code, out = run(capsys, *MOM_ON_FF3, "--nw-lags", "0")
    assert code == 0
    y, x = _aligned()
    fit = ols(y, *x.T)
    rows = table(out, "regression")
    assert [r[0] for r in rows] == ["alpha", "Mkt-RF", "SMB", "HML"]
    assert float(rows[0][1]) == pytest.approx(fit.coef[0] * 12, abs=6e-5)
    assert float(rows[1][1]) == pytest.approx(fit.coef[1], abs=6e-5)
    got = scalars(out)
    assert got["N"] == "60" and got["dataset"] == "ff3+mom" and got["y"] == "Mom"


def test_merged_output_names_every_input(capsys, site):
    _, out = run(capsys, *MOM_ON_FF3)
    inputs = table(out, "inputs")
    assert [r[0] for r in inputs] == ["ff3", "mom"]
    assert inputs[0][1] == "Mkt-RF/SMB/HML" and inputs[1][1] == "Mom"
    assert inputs[0][2] == inputs[1][2] == "202609"  # the vintage of each file
    assert out.startswith("vintage: 202609\nsource: CRSP\n")


def test_one_dataset_output_is_unchanged(capsys, site):
    _, out = run(capsys, "regress", "ff3", "--y", "HML", "--x", "Mkt-RF")
    assert "inputs[" not in out and "dataset: ff3\n" in out


def test_qualified_names_need_no_dataset_and_give_the_same_numbers(capsys, site):
    _, plain = run(capsys, *MOM_ON_FF3)
    qualified = ("--y", "mom:Mom", "--x", "ff3:Mkt-RF,ff3:SMB,ff3:HML")
    code, out = run(capsys, "regress", *qualified)
    assert code == 0 and table(out, "regression") == table(plain, "regression")
    code, out = run(capsys, "regress", "ff5", *qualified)  # a dataset does not hurt
    assert code == 0 and table(out, "regression") == table(plain, "regression")


def test_a_name_can_come_from_the_dataset_that_has_it_alone(capsys, site):
    """RMW is not in ff3, and only ff5 of the same region has it."""
    code, out = run(capsys, "regress", "ff3", "--y", "RMW", "--x", "Mkt-RF,HML")
    assert code == 0 and scalars(out)["dataset"] == "ff3+ff5" and scalars(out)["N"] == "60"


def test_the_sample_is_the_months_in_common(capsys, site):
    """ff5 has 120 months and mom has 60, so the regression has 60; --start narrows it."""
    code, out = run(capsys, "regress", "ff5", "--y", "Mom", "--x", "Mkt-RF,SMB")
    assert code == 0 and scalars(out)["N"] == "60"
    assert scalars(out)["window"] == "2000-01..2004-12"
    code, out = run(capsys, *MOM_ON_FF3, "--start", "2002-01", "--end", "2003-12")
    assert code == 0 and scalars(out)["N"] == "24"
    assert scalars(out)["window"] == "2002-01..2003-12"


def test_samples_that_do_not_overlap_are_a_clear_error(capsys, site):
    code, out = run(capsys, "regress", "europe5", "--y", "mom:Mom", "--x", "Mkt-RF")
    assert code == 4 and "code: no_overlap" in out
    assert "europe5 covers 2010-01..2013-12" in out and "mom covers 2000-01..2004-12" in out
    window = ("--start", "2008-01", "--end", "2012-12")  # ff5 ends in 2009, europe5 starts in 2010
    code, out = run(capsys, "regress", "europe5", "--y", "ff5:HML", "--x", "Mkt-RF", *window)
    assert code == 4 and "code: no_overlap" in out and "in the window 2008-01..2012-12" in out
    code, out = run(capsys, *MOM_ON_FF3, "--start", "2006-01")  # mom has ended: no data at all
    assert code == 4 and "code: insufficient_data" in out


def test_a_name_in_several_other_datasets_is_ambiguous(capsys, site):
    code, out = run(capsys, "regress", "mom", "--y", "Mom", "--x", "Mkt-RF")
    assert code == 2 and "code: ambiguous_factor" in out
    assert '- "ff3:Mkt-RF"' in out and '- "ff5:Mkt-RF"' in out
    code, out = run(capsys, "regress", "mom", "--y", "Mom", "--x", "ff3:Mkt-RF")
    assert code == 0


def test_other_regions_are_taken_only_when_named(capsys, site):
    code, out = run(capsys, "regress", "europe5", "--y", "Mom", "--x", "Mkt-RF")
    assert code == 3 and "code: unknown_factor" in out and "dataset:factor" in out
    code, out = run(capsys, "regress", "europe5", "--y", "mom:Mom", "--x", "Mkt-RF")
    assert code == 4 and "no_overlap" in out  # allowed, but these samples do not meet


def test_frequencies_are_not_mixed(capsys, site):
    code, out = run(capsys, "regress", "ff3", "--y", "mom-daily:Mom", "--x", "Mkt-RF")
    assert code == 2 and "code: mixed_frequency" in out
    assert "ff3 is monthly" in out and "mom-daily is daily" in out


def test_daily_files_merge_by_day(capsys, site):
    code, out = run(capsys, "regress", "ff3-daily", "--y", "Mom", "--x", "Mkt-RF,SMB")
    assert code == 0 and scalars(out)["dataset"] == "ff3-daily+mom-daily"
    mom, ff3 = load_daily(DATASETS["mom-daily"]), load_daily(DATASETS["ff3-daily"])
    n = int(np.intersect1d(mom.dates, ff3.dates).size)
    assert scalars(out)["N"] == str(n) and "x252" in out


def test_the_same_name_from_two_datasets_is_refused(capsys, site):
    code, out = run(capsys, "regress", "ff3", "--y", "ff5:SMB", "--x", "ff3:SMB")
    assert code == 2 and "code: bad_value" in out and "SMB" in out


def test_a_missing_dataset_and_a_bare_name_is_a_usage_error(capsys, site):
    code, out = run(capsys, "regress", "--y", "mom:Mom", "--x", "SMB")
    assert code == 2 and "code: usage" in out and "dataset:factor" in out
    code, out = run(capsys, "regress", "--y", "nope:Mom", "--x", "ff3:SMB")
    assert code == 3 and "code: unknown_dataset" in out


def test_rolling_beta_takes_factors_from_two_datasets(capsys, site):
    argv = ("rolling-beta", "ff3", "--y", "Mom", "--x", "Mkt-RF,SMB", "--window", "36")
    code, out = run(capsys, *argv, "--series")
    assert code == 0 and scalars(out)["windows"] == "25"
    y, x = _aligned()
    last = ols(y[-36:], x[-36:, 0], x[-36:, 1]).coef * [12, 1, 1]
    series = table(out, "series")
    assert [float(v) for v in series[-1][1:]] == pytest.approx(last, abs=6e-5)
    assert table(out, "inputs")[1][0] == "mom"


def test_grs_and_spanning_take_factors_from_two_datasets(capsys, site):
    y, x = _aligned()
    code, out = run(capsys, "grs", "ff3", "--test", "Mom", "--factors", "Mkt-RF,SMB,HML")
    assert code == 0
    assert float(table(out, "grs")[0][2]) == pytest.approx(grs(y[:, None], x).f, abs=6e-5)
    code, out = run(capsys, "spanning", "ff3", "--test", "Mom", "--factors", "Mkt-RF,SMB,HML")
    assert code == 0 and "RF is added" in out and scalars(out)["dataset"] == "ff3+mom"
    # RF comes from the dataset that has it, here the one named first
    code, out = run(capsys, "spanning", "mom", "--test", "Mom", "--factors", "ff3:Mkt-RF")
    assert code == 0
    code, out = run(capsys, "spanning", "mom", "--test", "Mom", "--factors", "ff3:Mkt-RF,ff3:HML")
    assert code == 0


def test_spanning_does_not_mix_frequencies(capsys, site):
    code, out = run(capsys, "spanning", "mom-daily", "--test", "Mom", "--factors", "ff3:Mkt-RF")
    assert code == 2 and "mixed_frequency" in out


def test_vintages_that_differ_are_shown(capsys, site, tmp_path):
    from conftest import make_csv, make_zip

    rows = [(200001 + i, [float(i % 5)]) for i in range(60)]
    text = make_csv(["Mom"], rows, vintage="202610")
    (site / "F-F_Momentum_Factor_CSV.zip").write_bytes(make_zip("m", text))
    code, out = run(capsys, *MOM_ON_FF3, "--refresh")
    assert code == 0 and "vintage: 202609/202610\n" in out
    assert "refresh" in out
