"""Volatility-managed factor returns (Moreira-Muir style, monthly data).

The managed return in month t is

    managed_t = w_t * raw_t,   w_t = c_t / var_t

where var_t is the sample variance of the factor over the `window` months
t-window .. t-1 (strictly before t, so there is no look-ahead in the weight)
and c_t is a scaling constant that makes the managed series have the same
volatility as the raw series:

    expanding (default): c_t = std(raw_s) / std(raw_s / var_s) over months s < t
    full:                c   = the same ratio over every month (looks ahead)

Only months with a defined weight and at least `min_months` calibration
months are evaluated, so raw and managed are always compared on the same
months. A leverage cap limits w_t from above after scaling.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class VolManaged:
    variance: np.ndarray  # trailing realized variance used at month t (NaN if undefined)
    constant: np.ndarray  # scaling constant c_t (NaN until calibrated)
    weight: np.ndarray  # w_t after the leverage cap (NaN if undefined)
    capped: np.ndarray  # True where the cap bound
    managed: np.ndarray  # w_t * raw_t, percent (NaN if not evaluated)
    evaluated: np.ndarray  # True where a managed return exists


def trailing_variance(r: np.ndarray, window: int) -> np.ndarray:
    """Variance of r[t-window:t] for each t (excludes r[t]); NaN if incomplete."""
    n = r.size
    out = np.full(n, np.nan)
    for t in range(window, n):
        seg = r[t - window : t]
        if not np.isnan(seg).any():
            out[t] = seg.var(ddof=1)
    return out


def volmanage(
    raw: np.ndarray,
    window: int = 12,
    scaling: str = "expanding",
    max_leverage: float | None = None,
    min_months: int = 36,
) -> VolManaged:
    if scaling not in ("expanding", "full"):
        raise ValueError(f"unknown scaling {scaling!r}")
    r = np.asarray(raw, dtype=float)
    n = r.size
    var = trailing_variance(r, window)
    with np.errstate(divide="ignore", invalid="ignore"):
        inv = np.where(var > 0, 1.0 / var, np.nan)
    unscaled = inv * r
    usable = ~np.isnan(unscaled)  # month has a weight and a return

    # Expanding constant: uses only months strictly before t.
    expanding = np.full(n, np.nan)
    for t in range(n):
        sel = usable[:t]
        if sel.sum() >= min_months:
            expanding[t] = r[:t][sel].std(ddof=1) / unscaled[:t][sel].std(ddof=1)

    if scaling == "expanding":
        constant = expanding
    else:
        constant = np.full(n, np.nan)
        if usable.sum() >= 2:
            c_full = r[usable].std(ddof=1) / unscaled[usable].std(ddof=1)
            # same months as the expanding rule, so the two modes are comparable
            constant = np.where(np.isnan(expanding), np.nan, c_full)

    weight = constant * inv
    capped = np.zeros(n, dtype=bool)
    if max_leverage is not None:
        capped = weight > max_leverage
        weight = np.minimum(weight, max_leverage)
    managed = weight * r
    evaluated = ~np.isnan(managed)
    return VolManaged(var, constant, weight, capped, managed, evaluated)
