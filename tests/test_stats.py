import numpy as np

from ff_axi.stats import correlation, describe, max_drawdown


def test_describe_annualization_without_rf():
    r = np.array([1.0, 2.0, 3.0, 4.0])
    s = describe(r)
    assert s.n == 4
    assert np.isclose(s.mean, 2.5 * 12)
    assert np.isclose(s.vol, r.std(ddof=1) * np.sqrt(12))
    assert np.isclose(s.sharpe, s.mean / s.vol)


def test_no_sharpe_when_disabled():
    assert np.isnan(describe(np.array([1.0, 2.0, 3.0]), with_sharpe=False).sharpe)


def test_nan_months_are_skipped():
    s = describe(np.array([1.0, np.nan, 3.0]))
    assert s.n == 2
    assert np.isclose(s.mean, 2.0 * 12)


def test_max_drawdown_compounded():
    # +100% then -50% then -50%: peak 2.0, trough 0.5 -> -75%
    assert np.isclose(max_drawdown(np.array([100.0, -50.0, -50.0])), -75.0)
    assert max_drawdown(np.array([1.0, 2.0])) == 0.0


def test_correlation_pairwise_complete():
    a = np.array([1.0, 2.0, 3.0, 4.0, np.nan])
    b = np.array([2.0, 4.0, 6.0, 8.0, 1.0])
    c = correlation(np.column_stack([a, b]))
    assert np.isclose(c[0, 1], 1.0) and np.isclose(c[1, 0], 1.0)
    assert np.isclose(c[0, 0], 1.0)
