"""Factor regressions and mean-variance frontier tests: pure functions.

OLS, White errors, R2 and RMSE come from moreira_muir.ols. This module adds
Newey-West (1987) errors, rolling regressions, the Gibbons, Ross and Shanken
(1989) test, the spanning tests of Huberman and Kandel (1987) and Kan and Zhou
(2012), and the F distribution they need. Arrays have one row per period.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .errors import EXIT_DATA, AxiError
from .moreira_muir import Fit, ols

PERFECT_FIT = 1e-12  # share of variance left, below which standard errors are rounding noise

# ------------------------------------------------------------ F distribution


def _beta_fraction(a: float, b: float, x: float) -> float:
    """Continued fraction of the incomplete beta function, by the modified Lentz method."""
    tiny = 1e-300
    c, d = 1.0, 1.0 / ((1.0 - (a + b) * x / (a + 1.0)) or tiny)
    h = d
    for m in range(1, 100_000):
        even = m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m))
        odd = -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))
        for step in (even, odd):
            d = 1.0 / ((1.0 + step * d) or tiny)
            c = (1.0 + step / c) or tiny
            h *= d * c
        if abs(d * c - 1.0) < 1e-15:
            return h
    raise ArithmeticError("the incomplete beta function did not converge")


def beta_cdf(x: float, a: float, b: float) -> float:
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    )
    if x < (a + 1) / (a + b + 2):
        return front * _beta_fraction(a, b, x) / a
    return 1.0 - front * _beta_fraction(b, a, 1.0 - x) / b


def f_pvalue(f: float, df1: float, df2: float) -> float:
    """P(F(df1, df2) > f)."""
    if f <= 0:
        return 1.0
    return beta_cdf(df2 / (df2 + df1 * f), df2 / 2, df1 / 2)


# ---------------------------------------------------------------- regression


def check_regressors(names: tuple[str, ...], *columns: np.ndarray) -> None:
    """A structured error when the regressors and the intercept are linearly dependent."""
    x = np.column_stack(columns)
    z = x - x.mean(axis=0)
    size = np.sqrt((z**2).sum(axis=0))
    flat = size <= 1e-12 * (1 + np.abs(x).max(axis=0))
    if flat.any() or np.linalg.matrix_rank(z / np.where(flat, 1, size), tol=1e-9) < x.shape[1]:
        raise AxiError(
            "collinear",
            f"{', '.join(names)}: constant or linearly dependent in this sample",
            EXIT_DATA,
            help=["drop one of them or use another window"],
        )


def newey_west_se(y: np.ndarray, x: np.ndarray, coef: np.ndarray, lags: int) -> np.ndarray:
    """Newey-West (1987) standard errors of OLS coefficients, intercept first.

    S = G_0 + sum_(l=1..L) (1 - l / (L + 1)) (G_l + G_l'), where G_l is the sum over t
    of e_t e_(t-l) x_t x_(t-l)'. The variance (X'X)^-1 S (X'X)^-1 is multiplied by
    n / (n - k), like HC1, so lag 0 gives exactly HC1 and, without the factor, HC0.
    """
    z = np.column_stack([np.ones(y.size), x])
    n, k = z.shape
    scores = z * (y - z @ coef)[:, None]
    s = scores.T @ scores
    for lag in range(1, lags + 1):
        g = scores[lag:].T @ scores[:-lag]
        s += (1 - lag / (lags + 1)) * (g + g.T)
    bread = np.linalg.inv(z.T @ z)
    return np.sqrt(np.diag(bread @ s @ bread) * n / (n - k))


def default_lags(n: int) -> int:
    """floor(4 (N / 100)^(2/9)), the usual rule of thumb for the Bartlett kernel."""
    return math.floor(4 * (n / 100) ** (2 / 9))


def is_perfect(fit: Fit) -> bool:
    """The residuals are zero up to rounding (or y is constant), so ratios to them mean nothing."""
    return not 1 - fit.r2 > PERFECT_FIT


@dataclass(frozen=True)
class RollingPath:
    ends: np.ndarray  # row number of the last observation of each window
    coef: np.ndarray  # one row per window, intercept first


def rolling_ols(y: np.ndarray, x: np.ndarray, window: int, names: tuple[str, ...]) -> RollingPath:
    """OLS on every run of `window` consecutive rows; row t uses t-window+1..t only.

    names are those of y and of the columns of x, for the error messages.
    """
    ends = np.arange(window - 1, y.size)
    rows = []
    for e in ends:
        left, right = y[e - window + 1 : e + 1], x[e - window + 1 : e + 1]
        check_regressors(names[:1], left)
        check_regressors(names[1:], right)
        rows.append(ols(left, *right.T).coef)
    return RollingPath(ends, np.array(rows))


# ------------------------------------------------------------ frontier tests


@dataclass(frozen=True)
class FTest:
    f: float
    df1: int
    df2: int

    @property
    def p(self) -> float:
        return f_pvalue(self.f, self.df1, self.df2)


def _residuals(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    return y - x @ np.linalg.lstsq(x, y, rcond=None)[0]


def _log_det_ssr(e: np.ndarray, y: np.ndarray) -> float:
    """log |E'E|; an error if the residuals are dependent, when the tests do not exist."""
    scale = np.sqrt(((y - y.mean(axis=0)) ** 2).sum(axis=0))
    if not (scale > 0).all() or (
        np.linalg.matrix_rank(e / scale, tol=math.sqrt(PERFECT_FIT)) < e.shape[1]
    ):
        raise AxiError(
            "collinear",
            "the test assets are linearly dependent, or explained exactly by the factors",
            EXIT_DATA,
            help=["drop one of the test assets or use another window"],
        )
    return float(np.linalg.slogdet(e.T @ e)[1])


def grs(test: np.ndarray, factors: np.ndarray) -> FTest:
    """Gibbons, Ross and Shanken (1989): are all intercepts of test on factors zero?

    F = (T - N - K) / N * a' S^-1 a / (1 + m' W^-1 m) ~ F(N, T - N - K), with a the
    intercepts, S the residual and W the factor covariance, both divided by T, and m the
    factor means. All columns are excess or zero-cost returns.
    """
    t, n, k = len(test), test.shape[1], factors.shape[1]
    x = np.column_stack([np.ones(t), factors])
    coef = np.linalg.lstsq(x, test, rcond=None)[0]
    e = test - x @ coef
    _log_det_ssr(e, test)
    alpha, mean = coef[0], factors.mean(axis=0)
    omega = (factors - mean).T @ (factors - mean) / t
    quad = alpha @ np.linalg.solve(e.T @ e / t, alpha)
    f = (t - n - k) / n * quad / (1 + mean @ np.linalg.solve(omega, mean))
    return FTest(float(f), n, t - n - k)


@dataclass(frozen=True)
class Spanning:
    joint: FTest  # alpha = 0 and the betas of every test asset sum to one
    alpha: FTest  # step-down F1: alpha = 0
    beta: FTest  # step-down F2: the betas sum to one, given alpha = 0
    intercepts: np.ndarray
    beta_sums: np.ndarray


def spanning(test: np.ndarray, bench: np.ndarray) -> Spanning:
    """Do the benchmark assets span the frontier of benchmark plus test assets?

    Columns are returns of fully invested assets (not excess returns). Each hypothesis
    compares |residual cross products| with and without its restriction, E'E:

        1/U   = |restricted on both| / |unrestricted|
        joint = (1/U - 1) (T-K-1) / 2            ~ F(2, T-K-1)        for one test asset
        joint = (1/sqrt(U) - 1) (T-K-N) / N      ~ F(2N, 2(T-K-N))    for two or more
        F1    = (|alpha = 0| / |unrestricted| - 1) (T-K-N) / N        ~ F(N, T-K-N)
        F2    = (|both| / |alpha = 0| - 1) (T-K-N+1) / N              ~ F(N, T-K-N+1)

    Kan and Zhou (2012) write the same ratios with the frontier constants.
    """
    t, n, k = len(test), test.shape[1], bench.shape[1]
    x = np.column_stack([np.ones(t), bench])
    coef = np.linalg.lstsq(x, test, rcond=None)[0]
    free = _log_det_ssr(test - x @ coef, test)
    no_alpha = _log_det_ssr(_residuals(test, bench), test)
    # Betas that sum to one and no intercept: regress y - x1 on the other x_k - x1.
    y = test - bench[:, :1]
    both = _log_det_ssr(_residuals(y, bench[:, 1:] - bench[:, :1]) if k > 1 else y, test)
    if n == 1:
        joint = FTest(math.expm1(both - free) * (t - k - 1) / 2, 2, t - k - 1)
    else:
        joint = FTest(
            math.expm1((both - free) / 2) * (t - k - n) / n,
            2 * n,
            2 * (t - k - n),
        )
    return Spanning(
        joint,
        FTest(math.expm1(no_alpha - free) * (t - k - n) / n, n, t - k - n),
        FTest(math.expm1(both - no_alpha) * (t - k - n + 1) / n, n, t - k - n + 1),
        coef[0],
        coef[1:].sum(axis=0),
    )
