"""Tables IV and V Panel A and Figure 4 up to the latest month: part of `--extend`.

An extension, not a replication, without pass or fail. The periods and the two ways to set the
constants are those of extension.py, on the same current files:

paper, full_sample_c   the paper's months on the latest release, constants from those months
full, full_sample_c    every month to the latest one, constants from all of them; looks ahead
full, expanding_c      the same months less a start-up of 36, constants from earlier months only
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from .data import month_label
from .figure_report import CAP_LOOK, gain_panel, gain_values
from .figures import READING, UtilityFigure, most_unrestricted_gain, utility_figure
from .moreira_muir import CHOSEN, FamilyData, build_managed, ols
from .paper_volmanage import MIN_HISTORY
from .plot import figure_svg
from .realtime import scaled_weights
from .timing import (
    CAPS,
    COSTS_BPS,
    FORECAST_MODELS,
    STRATEGIES,
    TIMING,
    fit_ar,
    forecast_variance,
    market_timing,
    strategy_cells,
)
from .toon import Table as ToonTable

CRITICAL_T = 1.96
TARGET_WEIGHTS = tuple(round(0.1 * i, 1) for i in range(1, 16))


def expected_variance(lagged_rv: np.ndarray) -> np.ndarray:
    """The AR(3) forecast fitted on exactly the variances given; NaN until three exist."""
    model = TIMING.forecast_model
    p = FORECAST_MODELS[model].lags
    lags = np.full((lagged_rv.size, p), np.nan)
    for i in range(p):
        lags[i:, i] = lagged_rv[: lagged_rv.size - i]
    return forecast_variance(lags, fit_ar(lagged_rv, model))


SIGNALS = {
    "realized_variance": lambda rv: rv,
    "realized_vol": np.sqrt,
    "expected_variance": expected_variance,
}


def expanding_weights(f: np.ndarray, lagged_rv: np.ndarray) -> dict[str, np.ndarray]:
    """The five weights with c and the autoregression estimated again every month."""
    w = {
        k: scaled_weights(f, lagged_rv, signal, min_history=MIN_HISTORY)
        for k, signal in SIGNALS.items()
    }
    return w | {k: np.minimum(w["realized_variance"], cap) for k, cap in CAPS.items()}


@dataclass(frozen=True)
class TimingRow:
    """One strategy over one period."""

    period: str
    scaling: str
    strategy: str
    months: np.ndarray
    costs: dict[str, float]  # the Table IV statistics
    performance: dict[str, float]  # the Table V Panel A statistics
    net_t: dict[int, float]  # t-statistic of the alpha of the returns after costs

    @property
    def alpha_t(self) -> float:
        return self.performance["alpha"] / self.performance["alpha_se"]


def net_alpha_t(w: np.ndarray, f: np.ndarray, bps: float) -> float:
    """t of the alpha of w f - cost x |change of w|; the first position costs nothing here."""
    paid = bps / 100 * np.abs(np.diff(w, prepend=w[0]))
    fit = ols(12 * (w * f - paid), 12 * f)
    return float(fit.coef[0] / fit.se_hc1[0])


def timing_rows(
    period: str, scaling: str, months: np.ndarray, f: np.ndarray, weights: dict[str, np.ndarray]
) -> list[TimingRow]:
    out = []
    for name in STRATEGIES:
        has = ~np.isnan(weights[name])
        w, held = weights[name][has], f[has]
        four, five = strategy_cells(w, held)
        net = {b: net_alpha_t(w, held, b) for b in COSTS_BPS}
        out.append(TimingRow(period, scaling, name, months[has], four, five, net))
    return out


@dataclass(frozen=True)
class UtilityRow:
    period: str
    scaling: str
    months: np.ndarray
    figure: UtilityFigure


@dataclass(frozen=True)
class TimingExtension:
    rows: list[TimingRow]
    utility: list[UtilityRow]

    def get(self, strategy: str, period: str, scaling: str) -> TimingRow:
        key = (strategy, period, scaling)
        return next(r for r in self.rows if (r.strategy, r.period, r.scaling) == key)


def extend_timing(data: FamilyData) -> TimingExtension:
    """`data` is the current market family, cut to start with the paper's first month."""
    rows: list[TimingRow] = []
    utility: list[UtilityRow] = []
    last = data.monthly.last_month
    for period, end in (("paper", CHOSEN.end_month), ("full", last)):
        conv = replace(CHOSEN, end_month=end)
        m = build_managed(data, "Mkt-RF", conv)
        weights = market_timing(data, conv).weights
        rows += timing_rows(period, "full_sample_c", m.months, m.buy_hold, weights)
        figure = utility_figure(m.buy_hold, m.lagged_rv, m.c)
        utility.append(UtilityRow(period, "full_sample_c", m.months, figure))
    weights = expanding_weights(m.buy_hold, m.lagged_rv)
    rows += timing_rows("full", "expanding_c", m.months, m.buy_hold, weights)
    keep = ~np.isnan(weights["realized_variance"])
    f, rv = m.buy_hold[keep], m.lagged_rv[keep]
    figure = utility_figure(f, rv, weights["realized_variance"][keep] * rv)
    utility.append(UtilityRow("full", "expanding_c", m.months[keep], figure))
    return TimingExtension(rows, utility)


# ---------------------------------------------------------------------------- output


def _head(r: TimingRow | UtilityRow) -> list[Any]:
    months = [month_label(int(r.months[i])) for i in (0, -1)]
    return [r.period, r.scaling, r.scaling == "full_sample_c", *months, r.months.size]


_HEAD = ["period", "scaling", "look_ahead", "first", "last", "N"]


def costs_table(x: TimingExtension) -> ToonTable:
    """Table IV over the three rows, with the t-statistic after costs."""
    names = list(x.rows[0].costs)
    return ToonTable(
        ["strategy", *_HEAD, *names, "alpha_t", *(f"alpha_{b}bps_t" for b in COSTS_BPS)],
        [
            [
                *(r.strategy, *_head(r), *(round(r.costs[n], 2) for n in names)),
                *(round(r.alpha_t, 2), *(round(r.net_t[b], 2) for b in COSTS_BPS)),
            ]
            for name in STRATEGIES
            for r in x.rows
            if r.strategy == name
        ],
    )


def performance_table(x: TimingExtension) -> ToonTable:
    """Table V Panel A over the three rows."""
    names = list(x.rows[0].performance)
    return ToonTable(
        ["strategy", *_HEAD, *names],
        [
            [r.strategy, *_head(r), *(round(r.performance[n], 2) for n in names)]
            for name in STRATEGIES
            for r in x.rows
            if r.strategy == name
        ],
    )


def utility_table(x: TimingExtension) -> ToonTable:
    """The quantities of Figure 4 that the paper's text prints, over the three rows."""
    names = list(gain_values(x.utility[0].figure))
    return ToonTable(
        [*_HEAD, "sharpe_original", "appraisal_ratio", *names, "highest_possible_unrestricted"],
        [
            [
                *(*_head(r), round(r.figure.sharpe, 3), round(r.figure.appraisal, 3)),
                *(round(v, 2) for v in gain_values(r.figure).values()),
                round(most_unrestricted_gain(r.figure.f, r.figure.relative[READING]), 2),
            ]
            for r in x.utility
        ],
    )


def utility_curves(x: TimingExtension) -> ToonTable:
    """The lines of Figure 4: percent gain by target weight."""
    return ToonTable(
        [
            "target_weight",
            *(f"{r.period}_{r.scaling}__{cap}" for r in x.utility for cap in CAP_LOOK),
        ],
        [
            [t, *(round(r.figure.gain(READING, t, cap), 1) for r in x.utility for cap in CAP_LOOK)]
            for t in TARGET_WEIGHTS
        ],
    )


_PANEL_TITLES = {
    ("paper", "full_sample_c"): "Paper's months",
    ("full", "full_sample_c"): "Full period (c looks ahead)",
    ("full", "expanding_c"): "Full period (c from earlier months)",
}


def utility_svg(x: TimingExtension) -> str:
    return figure_svg(
        "figure-4-extended",
        "Percentage utility gain from volatility timing, the paper's months and the full period",
        [
            gain_panel(r.figure, READING, _PANEL_TITLES[r.period, r.scaling], short_label=True)
            for r in x.utility
        ],
        columns=3,
        height=320,
    )


LOOK_AHEAD = [
    (
        "full_sample_c rows look ahead: c of every strategy, the three autoregression coefficients of "
        "the expected variance and the caps that rest on that c come from all months of the period"
    ),
    (
        f"expanding_c rows do not: c and the autoregression are estimated again for each month from "
        f"earlier months, {MIN_HISTORY} needed, so a real investor could have traded them"
    ),
    (
        "Figure 4: in every row the risk aversion that belongs to a target weight, gamma = mu / (w "
        "sigma^2), uses the mean and variance of the evaluated months. In the expanding_c row it "
        "only values the result; the traded weight is the target weight times c / RV_(t-1)"
    ),
    (
        "alpha after costs is alpha - 12 x cost x |dw| as in Table IV; its t-statistic is from the "
        "regression of the returns after costs. The first position is not charged"
    ),
]


def cost_verdict(r: TimingRow) -> str:
    """Whether one alpha survives the paper's three costs, in words that follow the t-statistics."""
    alphas = ", ".join(
        f"{r.costs[f'alpha_{b}bps']:.2f} (t {r.net_t[b]:.2f}) after {b} bps" for b in COSTS_BPS
    )
    clear = [b for b in COSTS_BPS if r.net_t[b] >= CRITICAL_T]
    positive = [b for b in COSTS_BPS if r.costs[f"alpha_{b}bps"] > 0]
    if len(clear) == len(COSTS_BPS):
        verdict = "it survives all three costs: positive and distinguishable from zero each time"
    elif len(positive) == len(COSTS_BPS):
        named = f" at {', '.join(map(str, clear))} bps" if clear else " at none of them"
        verdict = (
            f"it stays positive at all three costs, and is distinguishable from zero{named}"
            + (" only" if clear else "")
        )
    else:
        verdict = "it does not survive: at some cost it is zero or negative"
    return (
        f"alpha {r.performance['alpha']:.2f} percent a year (t {r.alpha_t:.2f}), {alphas}; "
        f"break-even {r.costs['breakeven_bps']:.0f} bps, so {verdict}"
    )


def timing_findings(x: TimingExtension) -> list[str]:
    """Plain sentences, all from the rows."""
    base = "realized_variance"
    out = [
        (
            "Costs, the paper's own strategy with c from earlier months only, "
            f"{month_label(int(x.get(base, 'full', 'expanding_c').months[0]))} to "
            f"{month_label(int(x.get(base, 'full', 'expanding_c').months[-1]))}: "
            f"{cost_verdict(x.get(base, 'full', 'expanding_c'))}."
        ),
        (
            "The same with the paper's constant over the full period, which looks ahead: "
            f"{cost_verdict(x.get(base, 'full', 'full_sample_c'))}."
        ),
        (
            "The same in the paper's own months on the latest files: "
            f"{cost_verdict(x.get(base, 'paper', 'full_sample_c'))}."
        ),
    ]
    rows = {n: x.get(n, "full", "expanding_c") for n in STRATEGIES}
    best = max(COSTS_BPS)
    survive = [n for n, r in rows.items() if r.net_t[best] >= CRITICAL_T]
    rest = [n for n in rows if n not in survive]
    out.append(
        f"At the highest cost of {best} bps and with constants from earlier months, the alpha is "
        f"positive and distinguishable from zero for {', '.join(survive) if survive else 'no strategy'}"
        f"{' and not for ' + ', '.join(rest) if survive and rest else ''}."
    )
    paper, full, real = (gain_values(r.figure) for r in x.utility)
    keys = ("gain_unrestricted", "gain_cap_1.5_target_1.0", "gain_cap_1_target_0.6")
    text = [
        f"{v[keys[0]]:.0f} percent without a limit, {v[keys[1]]:.0f} at a target of 100 percent with the "
        f"1.5 limit and {v[keys[2]]:.0f} at a target of 60 percent without leverage"
        for v in (paper, full, real)
    ]
    out.append(
        f"Utility gain of Figure 4. Paper's months: {text[0]}. Full period: {text[1]}. Full period with "
        f"c from earlier months only: {text[2]}."
    )
    return out
