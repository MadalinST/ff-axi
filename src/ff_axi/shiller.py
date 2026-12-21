"""Robert Shiller's cyclically adjusted price-earnings ratio (CAPE), from his ie_data.xls.

The series is used for Figure 5 of the replicated paper (p. 1632). The file is pinned like the
French files and never committed.
"""

from __future__ import annotations

from .data import month_index
from .errors import EXIT_DATA, AxiError
from .pinned import PINNED, PinnedFile, check_vintage, pinned_bytes
from .xls import read_numbers

CAPE_FILE = PINNED["shiller_cape_201505"]
SHEET = "Data"
DATE, PRICE, CAPE = 0, 1, 10  # columns A, B and K ("P/E10 or CAPE")
SOURCE = "Robert J. Shiller, online data (ie_data.xls), Wayback Machine capture"


def parse_cape(payload: bytes) -> dict[int, float]:
    """Month index -> CAPE. Dates are numbers such as 1926.07; 1926.1 is October."""
    cells = read_numbers(payload, SHEET)
    out: dict[int, float] = {}
    for (row, col), value in sorted(cells.items()):
        if col != DATE or not 1800 < value < 2200 or (row, CAPE) not in cells:
            continue
        year = int(value)
        month = round(100 * (value - year))
        if not 1 <= month <= 12:
            raise AxiError("parse_error", f"date {value} in row {row + 1}", EXIT_DATA)
        out[month_index(year, month)] = cells[row, CAPE]
    if not out or min(out.values()) <= 0:
        raise AxiError("parse_error", "no positive CAPE series found", EXIT_DATA)
    return out


def load_cape(pin: PinnedFile, refresh: bool = False) -> dict[int, float]:
    out = parse_cape(pinned_bytes(pin, refresh))
    last = max(out)
    check_vintage(pin, f"{last // 12}{last % 12 + 1:02d}")
    return out
