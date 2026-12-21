"""Small SVG line and bar charts in the style of the report. No dependency, no script."""

from __future__ import annotations

import html
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

GREY, BLUE, ORANGE, RED, LIGHT = "#444444", "#1f5fbf", "#d9730d", "#b00020", "#8a8a8a"
SERIES_COLORS = (GREY, BLUE, ORANGE, RED, "#2c7a4b", "#7a4fb5")
_LEFT, _RIGHT, _TOP, _BOTTOM = 64, 14, 30, 44


@dataclass(frozen=True)
class Line:
    name: str  # an empty name stays out of the legend
    x: np.ndarray
    y: np.ndarray  # NaN breaks the line
    color: str = GREY
    dash: str = ""
    width: float = 1.6


@dataclass(frozen=True)
class Panel:
    title: str
    x: tuple[float, float]
    y: tuple[float, float]
    x_ticks: dict[float, str]
    y_ticks: dict[float, str]
    x_label: str = ""
    lines: list[Line] = field(default_factory=list)
    bars: list[tuple[float, float]] = field(default_factory=list)  # (x centre, height)
    shaded: list[tuple[float, float]] = field(default_factory=list)  # x from, x to
    marks: list[tuple[float, str]] = field(default_factory=list)  # dashed vertical lines
    log: bool = False
    wide: bool = False  # takes a whole row


def ticks(values: list[float], text: str = "{:g}") -> dict[float, str]:
    return {v: text.format(v) for v in values}


def _segments(
    x: np.ndarray, y: np.ndarray, px: Callable[[float], float], py: Callable[[float], float]
) -> list[str]:
    out, points = [], []
    for a, b in zip(x, y, strict=True):
        if np.isfinite(b):
            points.append(f"{px(float(a)):.1f},{py(float(b)):.1f}")
        elif points:
            out.append(" ".join(points))
            points = []
    return [*out, " ".join(points)] if points else out


def _panel(p: Panel, x0: float, y0: float, w: float, h: float) -> list[str]:
    left, right, top, bottom = x0 + _LEFT, x0 + w - _RIGHT, y0 + _TOP, y0 + h - _BOTTOM
    scale = np.log10 if p.log else float
    lo, hi = scale(p.y[0]), scale(p.y[1])

    def px(v: float) -> float:
        return left + (v - p.x[0]) / (p.x[1] - p.x[0]) * (right - left)

    def py(v: float) -> float:
        return bottom - (scale(v) - lo) / (hi - lo) * (bottom - top)

    out = [
        (
            f'<text x="{(left + right) / 2:.1f}" y="{y0 + 18:.1f}" text-anchor="middle" '
            f'font-size="13" font-weight="600">{html.escape(p.title)}</text>'
        ),
    ]
    for a, b in p.shaded:
        a, b = max(a, p.x[0]), min(b, p.x[1])
        out.append(
            f'<rect x="{px(a):.1f}" y="{top:.1f}" width="{px(b) - px(a):.1f}" '
            f'height="{bottom - top:.1f}" fill="#ececec"/>'
        )
    for v, label in p.y_ticks.items():
        out += [
            f'<line x1="{left:.1f}" x2="{right:.1f}" y1="{py(v):.1f}" y2="{py(v):.1f}" stroke="#ddd"/>',
            f'<text x="{left - 6:.1f}" y="{py(v) + 4:.1f}" text-anchor="end">{html.escape(label)}</text>',
        ]
    for v, label in p.x_ticks.items():
        out.append(
            f'<text x="{px(v):.1f}" y="{bottom + 16:.1f}" text-anchor="middle">{html.escape(label)}</text>'
        )
    if p.x_label:
        out.append(
            f'<text x="{(left + right) / 2:.1f}" y="{bottom + 34:.1f}" text-anchor="middle" '
            f'fill="#555">{html.escape(p.x_label)}</text>'
        )
    # A nested drawing cuts off whatever leaves the plot area.
    box = f"{left:.1f} {top:.1f} {right - left:.1f} {bottom - top:.1f}"
    out.append(
        f'<svg x="{left:.1f}" y="{top:.1f}" width="{right - left:.1f}" '
        f'height="{bottom - top:.1f}" viewBox="{box}">'
    )
    if p.bars:
        half = 0.36
        for x, height in p.bars:
            top_y, base = py(max(height, 0.0)), py(0.0)
            out.append(
                f'<rect x="{px(x - half):.1f}" y="{top_y:.1f}" width="{px(x + half) - px(x - half):.1f}" '
                f'height="{base - top_y:.1f}" fill="{BLUE}"/>'
            )
    for line in p.lines:
        dash = f' stroke-dasharray="{line.dash}"' if line.dash else ""
        out += [
            f'<polyline points="{points}" fill="none" stroke="{line.color}" '
            f'stroke-width="{line.width:g}"{dash}/>'
            for points in _segments(line.x, line.y, px, py)
        ]
    out.append("</svg>")
    for v, label in p.marks:
        out += [
            (
                f'<line x1="{px(v):.1f}" x2="{px(v):.1f}" y1="{top:.1f}" y2="{bottom:.1f}" '
                f'stroke="{RED}" stroke-dasharray="5 4"/>'
            ),
            f'<text x="{px(v) - 5:.1f}" y="{top + 13:.1f}" text-anchor="end" fill="{RED}">{html.escape(label)}</text>',
        ]
    if p.bars:
        out += [
            f'<text x="{px(x):.1f}" y="{py(max(v, 0.0)) - 5:.1f}" text-anchor="middle">{v:.3g}</text>'
            for x, v in p.bars
        ]
    out.append(
        f'<rect x="{left:.1f}" y="{top:.1f}" width="{right - left:.1f}" '
        f'height="{bottom - top:.1f}" fill="none" stroke="#999"/>'
    )
    return out


def _legend(panels: list[Panel], width: float, y: float) -> tuple[list[str], float]:
    """One entry per distinct named line, in rows; returns the markup and its height."""
    named = {li.name: li for p in panels for li in p.lines if li.name}
    out, x, row = [], float(_LEFT), 0
    for name, li in named.items():
        need = 52 + 6.6 * len(name)
        if x + need > width - _RIGHT and x > _LEFT:
            x, row = float(_LEFT), row + 1
        at = y + 14 + 18 * row
        dash = f' stroke-dasharray="{li.dash}"' if li.dash else ""
        out += [
            (
                f'<line x1="{x:.1f}" x2="{x + 26:.1f}" y1="{at - 4:.1f}" y2="{at - 4:.1f}" '
                f'stroke="{li.color}" stroke-width="2.5"{dash}/>'
            ),
            f'<text x="{x + 32:.1f}" y="{at:.1f}">{html.escape(name)}</text>',
        ]
        x += need
    return out, (18.0 * (row + 1) + 6 if named else 0.0)


def figure_svg(
    name: str, title: str, panels: list[Panel], columns: int = 1, height: float = 260
) -> str:
    """A grid of panels with one legend on top. `name` makes the ids unique on a page."""
    width = 940.0
    legend, y = _legend(panels, width, 0)
    body: list[str] = []
    column = 0
    for p in panels:
        if p.wide and column:
            column, y = 0, y + height
        cell = width if p.wide else width / columns
        body += _panel(p, 0 if p.wide else column * cell, y, cell, height)
        column += columns if p.wide else 1
        if column >= columns:
            column, y = 0, y + height
    total = y + (height if column else 0)
    return "\n".join(
        [
            (
                f'<svg viewBox="0 0 {width:.0f} {total:.0f}" '
                f'role="img" aria-labelledby="{name}-title" font-family="system-ui, sans-serif" '
                'font-size="12">'
            ),
            f'<title id="{name}-title">{html.escape(title)}</title>',
            f'<rect width="{width:.0f}" height="{total:.0f}" fill="#fff"/>',
            *legend,
            *body,
            "</svg>",
        ]
    )


def standalone(svg: str) -> str:
    """The same drawing as a file of its own, which needs the SVG namespace."""
    return svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1) + "\n"
