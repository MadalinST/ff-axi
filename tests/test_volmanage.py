import numpy as np

from ff_axi.volmanage import trailing_variance, volmanage


def series(n=200, seed=0):
    rng = np.random.default_rng(seed)
    vol = np.where(np.arange(n) % 50 < 25, 2.0, 6.0)
    return rng.normal(0.5, vol)


def test_trailing_variance_excludes_current_month():
    r = np.arange(1.0, 21.0)
    v = trailing_variance(r, 12)
    assert np.isnan(v[11])
    assert np.isclose(v[12], r[0:12].var(ddof=1))


def test_changing_month_t_cannot_change_weight_used_in_month_t():
    r = series()
    base = volmanage(r, window=12, min_months=24)
    for t in (40, 80, 150):
        bumped = r.copy()
        bumped[t] += 25.0
        alt = volmanage(bumped, window=12, min_months=24)
        # weight, constant and variance at t depend only on months < t
        assert alt.weight[t] == base.weight[t]
        assert alt.constant[t] == base.constant[t]
        assert alt.variance[t] == base.variance[t]
        # everything before t is untouched
        np.testing.assert_array_equal(alt.weight[:t], base.weight[:t])
        # but the shock does feed into later weights (the test can fail)
        assert alt.weight[t + 1] != base.weight[t + 1]


def test_expanding_constant_uses_only_the_past():
    r = series()
    base = volmanage(r, window=12, min_months=24)
    future = r.copy()
    future[120:] += 50.0
    alt = volmanage(future, window=12, min_months=24)
    np.testing.assert_array_equal(alt.constant[:121], base.constant[:121])
    np.testing.assert_array_equal(alt.weight[:121], base.weight[:121])


def test_full_sample_constant_does_look_ahead_and_is_labelled_so():
    r = series()
    base = volmanage(r, scaling="full", min_months=24)
    future = r.copy()
    future[150:] += 50.0
    alt = volmanage(future, scaling="full", min_months=24)
    assert alt.constant[60] != base.constant[60]


def test_modes_evaluate_the_same_months_and_full_matches_volatility():
    r = series()
    exp = volmanage(r, scaling="expanding", min_months=24)
    full = volmanage(r, scaling="full", min_months=24)
    np.testing.assert_array_equal(exp.evaluated, full.evaluated)
    ev = full.evaluated
    # full-sample scaling matches raw vol exactly over the calibration set
    usable = ~np.isnan(full.variance) & ~np.isnan(r)
    assert np.isclose(full.managed[ev].std(ddof=1) / r[ev].std(ddof=1), 1.0, atol=0.15)
    assert usable.sum() >= ev.sum()


def test_min_months_and_window_define_the_first_managed_month():
    r = series()
    res = volmanage(r, window=12, min_months=24)
    first = int(np.flatnonzero(res.evaluated)[0])
    assert first == 12 + 24  # 12 months of history, then 24 calibration months


def test_leverage_cap_binds_and_is_counted():
    r = series()
    free = volmanage(r, min_months=24)
    capped = volmanage(r, min_months=24, max_leverage=1.0)
    assert np.nanmax(capped.weight) <= 1.0
    assert capped.capped.sum() > 0
    assert np.nanmax(free.weight) > 1.0
    np.testing.assert_array_equal(capped.evaluated, free.evaluated)


def test_missing_months_make_weights_undefined_until_window_clears():
    r = series()
    r[100] = np.nan
    res = volmanage(r, window=12, min_months=24)
    assert np.isnan(res.weight[101:113]).all()
    assert not np.isnan(res.weight[113])
    assert np.isnan(res.managed[100])
