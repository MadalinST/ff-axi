"""Figures 1 to 6 of Moreira and Muir (2017): the numbers behind each plot.

Pure functions on arrays first, then one builder per figure on the files of the Table I
replication. Returns are in percent a month unless a name says otherwise. The paper prints the
figures as plots without their data, so nothing here is compared with a plotted line; the numbers
the text prints are in replication/moreira-muir/figure_targets.csv. METHOD.md, "Figures", has the
choices the paper leaves open.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

import numpy as np

from .data import month_index
from .errors import EXIT_DATA, AxiError
from .moreira_muir import (
    CHOSEN,
    FACTORS,
    FamilyData,
    ManagedFactor,
    build_managed,
    column_values,
    ols,
    scale_constant,
)
from .mve import PORTFOLIOS, common_members, portfolio
from .recession import recession_dummy
from .stats import DAYS_PER_YEAR
from .timing import appraisal_ratio, sharpe_ratio

CAPS = {"unrestricted": np.inf, "leverage_1.5": 1.5, "no_leverage": 1.0}
DAYS_IN_MONTH = 22  # eq. 2, p. 1616: turns a variance per day into one per month


def market(data: dict[str, FamilyData]) -> ManagedFactor:
    """The market column of Table I: the input of Figures 1, 3, 4 and 6."""
    return build_managed(data["ff3"], "Mkt-RF", CHOSEN)


def monthly_column(data: FamilyData, name: str, months: np.ndarray) -> np.ndarray:
    return column_values(data.monthly, name)[months - data.monthly.first_month]


# ---------------------------------------------------------------- Figure 1


@dataclass(frozen=True)
class Bucket:
    n: int
    mean: float  # percent a year
    sd: float  # percent a year
    mean_over_variance: float  # both annual, as fractions
    recession: float  # share of months


def volatility_sorts(
    f: np.ndarray, lagged_rv: np.ndarray, recession: np.ndarray, groups: int = 5
) -> list[Bucket]:
    """Months in equal groups by the variance of the month before, lowest first."""
    order = np.argsort(lagged_rv, kind="stable")
    out = []
    for rows in np.array_split(order, groups):
        mean, var = 12 * f[rows].mean(), 12 * f[rows].var(ddof=1)
        out.append(
            Bucket(
                rows.size,
                float(mean),
                float(np.sqrt(var)),
                float(100 * mean / var),
                float(recession[rows].mean()),
            )
        )
    return out


def figure_one(data: dict[str, FamilyData]) -> list[Bucket]:
    m = market(data)
    return volatility_sorts(m.buy_hold, m.lagged_rv, recession_dummy(m.months))


# ---------------------------------------------------------------- Figure 2


def annualized_volatility(daily_variance: np.ndarray) -> np.ndarray:
    """Percent a year from the variance of a month's daily percent returns."""
    return np.sqrt(DAYS_PER_YEAR * daily_variance)


def figure_two(data: dict[str, FamilyData]) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Factor -> (months, annualized volatility) to the paper's last month."""
    out = {}
    for name, (family, column) in FACTORS.items():
        rv = data[family].realized_variance(column, CHOSEN.rv)
        months = np.array([m for m in sorted(rv) if m <= CHOSEN.end_month])
        values = np.array([rv[int(m)] for m in months])
        out[name] = (months, annualized_volatility(values))
    return out


# ---------------------------------------------------------------- Figure 3


@dataclass(frozen=True)
class Cumulative:
    months: np.ndarray
    wealth: dict[str, np.ndarray]  # value of 1 at the end of each month
    one_year: dict[str, np.ndarray]  # excess, mean of 12 months x 12, a fraction; NaN at first
    drawdown: dict[str, np.ndarray]  # value as a share of its highest value so far


def growth(returns: np.ndarray) -> np.ndarray:
    return np.cumprod(1 + returns / 100)


def rolling_year(returns: np.ndarray) -> np.ndarray:
    """Sum of 12 monthly returns, which is their mean times 12, as a fraction."""
    total = np.cumsum(np.concatenate([[0.0], returns])) / 100
    out = np.full(returns.size, np.nan)
    out[11:] = total[12:] - total[:-12]
    return out


def share_of_peak(wealth: np.ndarray) -> np.ndarray:
    """Wealth over its running maximum; the starting value of 1 counts as a peak."""
    return wealth / np.maximum(np.maximum.accumulate(wealth), 1.0)


def figure_three(data: dict[str, FamilyData]) -> Cumulative:
    """The cumulative returns are nominal (p. 1618), so the Treasury bill return is added.

    Only they are called nominal. The one-year returns stay excess returns, like the factors.
    """
    m = market(data)
    bill = monthly_column(data["ff3"], "RF", m.months)
    excess = {"buy_and_hold": m.buy_hold, "managed": m.managed}
    returns = {k: r + bill for k, r in excess.items()}
    wealth = {k: growth(r) for k, r in returns.items()}
    return Cumulative(
        m.months,
        wealth,
        {k: rolling_year(r) for k, r in excess.items()},
        {k: share_of_peak(w) for k, w in wealth.items()},
    )


# ---------------------------------------------------------------- Figure 4


def utility(returns: np.ndarray, gamma: float) -> float:
    """U = E[r] - gamma / 2 var(r) (Figure 4 note, p. 1628); returns as fractions a month."""
    return float(returns.mean() - gamma / 2 * returns.var(ddof=1))


def utility_gain(
    f: np.ndarray, relative_weight: np.ndarray, target: float, cap: float = np.inf
) -> float:
    """Percent gain in U from timing, U(min(w_t, cap)) / U(min(w, cap)) - 1.

    f is the excess return as a fraction a month. `target` is the buy-and-hold weight
    w = mu / (gamma sigma^2), which fixes gamma. w_t is `target` times relative_weight,
    which is sigma^2 / sigma_t^2.
    """
    gamma = float(f.mean() / f.var(ddof=1)) / target
    held = utility(min(target, cap) * f, gamma)
    timed = utility(np.minimum(target * relative_weight, cap) * f, gamma)
    return 100 * (timed / held - 1)


def sharpe_gain(old: float, other: float) -> float:
    """Percent gain (SR_new^2 - SR_old^2) / SR_old^2 (eq. 4, p. 1621).

    With SR_new^2 = SR_old^2 + AR^2 (p. 1620) it is (AR / SR_old)^2.
    """
    return 100 * (other / old) ** 2


def most_unrestricted_gain(f: np.ndarray, relative_weight: np.ndarray) -> float:
    """The largest unrestricted gain of any constant multiple of the timed weight, percent.

    max over k of U(k z) is mean(z)^2 / (2 gamma var(z)), so the bound is the squared ratio of
    the two Sharpe ratios less one, whatever gamma and the scale of sigma_t^2.
    """
    return 100 * ((sharpe_ratio(relative_weight * f) / sharpe_ratio(f)) ** 2 - 1)


def sharpe_ratio_bound(old: str, new: str) -> float:
    """The same bound from two printed Sharpe ratios, at the most favourable end of rounding."""
    half = Decimal(1).scaleb(Decimal(old).as_tuple().exponent) / 2
    return float(100 * (((Decimal(new) + half) / (Decimal(old) - half)) ** 2 - 1))


@dataclass(frozen=True)
class UtilityFigure:
    f: np.ndarray  # fractions a month
    relative: dict[str, np.ndarray]  # reading -> sigma^2 / sigma_t^2
    gamma_at_one: float  # risk aversion whose buy-and-hold weight is 100 percent
    sharpe: float
    appraisal: float

    def gain(self, reading: str, target: float, cap: str) -> float:
        return utility_gain(self.f, self.relative[reading], target, CAPS[cap])


READINGS = {
    "equal_volatility": (
        "sigma_t^2 is RV_(t-1) times the constant that gives the uncapped timed portfolio the "
        "volatility of buy and hold: w_t = w c / RV_(t-1) with the c of eq. 1. Footnote 13 "
        "(p. 1627): the investor holds only the volatility-managed portfolio"
    ),
    "raw_variance": (
        "sigma_t^2 is the realized variance itself, 22 times the variance of the month's daily "
        "returns, with no constant: the formula of the Figure 4 note taken literally"
    ),
}
READING = "equal_volatility"
TARGETS = tuple(round(0.05 * i, 2) for i in range(1, 31))


def utility_figure(
    buy_hold: np.ndarray, lagged_rv: np.ndarray, c: np.ndarray | float
) -> UtilityFigure:
    """Figure 4 on any sample; c is one constant or one per month (c from earlier months)."""
    f = buy_hold / 100
    scaled = c / lagged_rv
    fit = ols(12 * scaled * buy_hold, 12 * buy_hold)
    return UtilityFigure(
        f,
        {
            "equal_volatility": scaled,
            "raw_variance": f.var(ddof=1) / (DAYS_IN_MONTH * lagged_rv / 1e4),
        },
        float(f.mean() / f.var(ddof=1)),
        sharpe_ratio(buy_hold),
        appraisal_ratio(float(fit.coef[0]), fit.rmse()),
    )


def figure_four(data: dict[str, FamilyData]) -> UtilityFigure:
    m = market(data)
    return utility_figure(m.buy_hold, m.lagged_rv, m.c)


# ---------------------------------------------------------------- Figure 5

VAR_LAGS = 2  # Figure 5 note, p. 1632; the text (p. 1631) says one lag
VAR_MONTHS = 36
VAR_DRAWS = 1000
VAR_SEED = 2017


@dataclass(frozen=True)
class Var:
    """Arrays may have leading dimensions, one VAR for each bootstrap draw."""

    intercept: np.ndarray  # (..., k)
    lags: np.ndarray  # (..., p, k, k): lags[..., i, :, :] multiplies y_(t-1-i)
    residuals: np.ndarray  # (..., n, k)

    def companion(self) -> np.ndarray:
        *lead, p, k, _ = self.lags.shape
        top = np.concatenate([self.lags[..., i, :, :] for i in range(p)], axis=-1)
        down = np.broadcast_to(np.eye(k * (p - 1), k * p), (*lead, k * (p - 1), k * p))
        return np.concatenate([top, down], axis=-2)


def fit_var(y: np.ndarray, p: int) -> Var:
    """OLS, one equation per column; rows are consecutive months."""
    n, k = y.shape[-2:]
    ones = np.ones((*y.shape[:-2], n - p, 1))
    lagged = [y[..., p - i : n - i, :] for i in range(1, p + 1)]
    x, now = np.concatenate([ones, *lagged], axis=-1), y[..., p:, :]
    xt = np.swapaxes(x, -1, -2)
    b = np.linalg.solve(xt @ x, xt @ now)
    lags = np.stack(
        [np.swapaxes(b[..., 1 + k * i : 1 + k * (i + 1), :], -1, -2) for i in range(p)], axis=-3
    )
    return Var(b[..., 0, :], lags, now - x @ b)


def impulse(v: Var, horizon: int) -> np.ndarray:
    """Response of every variable 0..horizon months after a one-sd shock to the first one.

    The shock is the first column of the Cholesky factor, so it moves the later variables in
    the same month (the ordering of p. 1632). Shape (..., horizon + 1, k).
    """
    p, k = v.lags.shape[-3:-1]
    e = v.residuals
    sigma = np.swapaxes(e, -1, -2) @ e / (e.shape[-2] - k * p - 1)
    shock = np.linalg.cholesky(sigma)[..., 0]
    state = np.concatenate([shock, np.zeros((*shock.shape[:-1], k * (p - 1)))], axis=-1)
    a, out = v.companion(), [shock]
    for _ in range(horizon):
        state = (a @ state[..., None])[..., 0]
        out.append(state[..., :k])
    return np.stack(out, axis=-2)


@dataclass(frozen=True)
class RiskReturn:
    """One-month-ahead expectations 1..H months after the shock."""

    variance: np.ndarray  # expected variance less its average, 1 on impact
    mean: np.ndarray  # change of the expected return, a fraction a year
    weight: np.ndarray  # E[R] / Var relative to its average, less 1


def risk_return(response: np.ndarray, mu: float) -> RiskReturn:
    """response: log variance and excess return (fraction a month) in the first two columns."""
    ratio, mean = np.exp(response[..., 1:, 0]), response[..., 1:, 1]
    above = ratio - 1
    return RiskReturn(above / above[..., :1], 12 * mean, (mu + mean) / mu / ratio - 1)


def resample(v: Var, start: np.ndarray, draws: int, seed: int) -> np.ndarray:
    """Artificial histories from the fitted VAR and its residuals drawn by month: (draws, n, k)."""
    p, n = v.lags.shape[0], v.residuals.shape[0]
    rows = np.random.default_rng(seed).integers(0, n, (draws, n))
    y = np.empty((draws, n + p, v.residuals.shape[1]))
    y[:, :p] = start
    for t in range(n):
        lagged = sum(y[:, p + t - 1 - i] @ v.lags[i].T for i in range(p))
        y[:, p + t] = v.intercept + lagged + v.residuals[rows[:, t]]
    return y


def var_autocorrelation(v: Var, lag: int) -> float:
    """Autocorrelation of the first variable at `lag` that the VAR implies."""
    a, k = v.companion(), v.lags.shape[-1]
    q = np.zeros_like(a)
    q[:k, :k] = np.cov(v.residuals, rowvar=False)
    gamma = np.linalg.solve(np.eye(a.size) - np.kron(a, a), q.ravel()).reshape(a.shape)
    return float((np.linalg.matrix_power(a, lag) @ gamma)[0, 0] / gamma[0, 0])


def autocorrelation(x: np.ndarray, lag: int) -> float:
    d = x - x.mean()
    return float((d[lag:] @ d[:-lag]) / (d @ d))


def months_below(weight: np.ndarray) -> int:
    """Months after the shock before the weight is back at its average."""
    above = np.flatnonzero(weight >= 0)
    return int(above[0]) if above.size else weight.size


@dataclass(frozen=True)
class VarFigure:
    months: np.ndarray
    point: RiskReturn
    low: RiskReturn
    high: RiskReturn
    one_lag: RiskReturn
    var_autocorrelation_12: float
    sample_autocorrelation_12: float


def var_figure(
    y: np.ndarray, months: np.ndarray, draws: int = VAR_DRAWS, seed: int = VAR_SEED
) -> VarFigure:
    """Responses with residual-bootstrap 95 percent bands; y = log RV, return, log CAPE.

    The average return of the sample sets the average weight in every draw, so the bands
    show the uncertainty of the dynamics only.
    """
    mu = float(y[:, 1].mean())
    v = fit_var(y, VAR_LAGS)
    again = risk_return(
        impulse(fit_var(resample(v, y[:VAR_LAGS], draws, seed), VAR_LAGS), VAR_MONTHS), mu
    )
    low, high = (
        RiskReturn(
            *(np.percentile(x, q, axis=0) for x in (again.variance, again.mean, again.weight))
        )
        for q in (2.5, 97.5)
    )
    return VarFigure(
        months,
        risk_return(impulse(v, VAR_MONTHS), mu),
        low,
        high,
        risk_return(impulse(fit_var(y, 1), VAR_MONTHS), mu),
        var_autocorrelation(v, 12),
        autocorrelation(y[:, 0], 12),
    )


def figure_five(
    data: dict[str, FamilyData], cape: dict[int, float], draws: int = VAR_DRAWS
) -> VarFigure:
    """Every month with a market return, a realized variance and a CAPE, to the paper's end."""
    family = data["ff3"]
    rv = family.realized_variance("Mkt-RF", CHOSEN.rv)
    first = family.monthly.first_month
    months = np.array([m for m in range(first, CHOSEN.end_month + 1) if m in rv and m in cape])
    if months.size < VAR_MONTHS or (np.diff(months) != 1).any():
        raise AxiError("missing_data", "Figure 5 needs consecutive months of CAPE", EXIT_DATA)
    y = np.column_stack(
        [
            np.log([rv[int(m)] for m in months]),
            monthly_column(family, "Mkt-RF", months) / 100,
            np.log([cape[int(m)] for m in months]),
        ]
    )
    return var_figure(y, months, draws)


# ---------------------------------------------------------------- Figure 6

HORIZONS = (1, 2, 3, 4, 6, 9, 12, 15, 18, 21, 24, 27, 30)  # months between two rebalancings
Z_90 = 1.645
HORIZON_SETS = ("Mkt", "FF3", "FF3 Mom")


@dataclass(frozen=True)
class HorizonPoint:
    horizon: int
    n: int
    alpha: float  # percent a year
    alpha_se: float
    appraisal: float

    @property
    def significant(self) -> bool:
        return abs(self.alpha / self.alpha_se) >= Z_90


def hold(returns: np.ndarray, horizon: int) -> np.ndarray:
    """Compounded percent returns of consecutive blocks; an incomplete last block is dropped."""
    blocks = returns[: returns.size // horizon * horizon].reshape(-1, horizon)
    return 100 * (np.prod(1 + blocks / 100, axis=1) - 1)


def horizon_point(f: np.ndarray, lagged_rv: np.ndarray, horizon: int) -> HorizonPoint:
    """Eq. 6 (p. 1633): the weight is set from one month's variance and held for `horizon` months."""
    block = hold(f, horizon)
    unscaled = block / lagged_rv[::horizon][: block.size]
    managed = scale_constant(block, unscaled) * unscaled
    per_year = 12 / horizon
    fit = ols(per_year * managed, per_year * block)
    alpha = float(fit.coef[0])
    return HorizonPoint(
        horizon,
        fit.n,
        alpha,
        float(fit.se_hc1[0]),
        float(np.sqrt(per_year) * alpha / fit.rmse()),
    )


def significant_up_to(points: list[HorizonPoint]) -> int:
    """The last horizon before the first alpha that is not different from zero at 10 percent."""
    last = 0
    for p in points:
        if not (p.significant and p.alpha > 0):
            break
        last = p.horizon
    return last


COMMON_START = month_index(1927, 1)  # the first month that all three portfolios have


@dataclass(frozen=True)
class HorizonFigure:
    own: list[HorizonPoint]  # blocks from the portfolio's first month in Tables I and II
    common: list[HorizonPoint]  # blocks from 1927-01


def figure_six(
    data: dict[str, FamilyData], weights: dict[str, np.ndarray]
) -> dict[str, HorizonFigure]:
    """Market and the two MVE portfolios of Table II; `weights` are the Table II weights."""
    out = {}
    for name in HORIZON_SETS:
        family = portfolio(common_members(data, PORTFOLIOS[name]), weights[name])
        m = build_managed(family, "MVE", CHOSEN)
        late = m.months >= COMMON_START
        out[name] = HorizonFigure(
            [horizon_point(m.buy_hold, m.lagged_rv, h) for h in HORIZONS],
            [horizon_point(m.buy_hold[late], m.lagged_rv[late], h) for h in HORIZONS],
        )
    return out
