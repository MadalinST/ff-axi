"""Minimal TOON (token-oriented object notation) encoder.

Supports what ff-axi emits: scalars, flat nested objects, primitive lists
and uniform tables. Not a general-purpose encoder.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

_NUMBER = re.compile(r"^-?\d+(\.\d+)?([eE][+-]?\d+)?$")
_SPECIAL = re.compile(r'[,:"\\\[\]{}\n\r\t]')


@dataclass
class Table:
    columns: list[str]
    rows: list[list[Any]]


def scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return "null"
        text = f"{value:.12g}"
        return "0" if text in ("-0", "0") else text
    return _string(str(value))


def _string(text: str) -> str:
    needs_quotes = (
        text == ""
        or text != text.strip()
        or text in ("true", "false", "null")
        or _NUMBER.match(text) is not None
        or _SPECIAL.search(text) is not None
        or text.startswith("- ")
        or text == "-"
    )
    if not needs_quotes:
        return text
    escaped = (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'


def encode(items: list[tuple[str, Any]], indent: int = 0) -> str:
    """Encode ordered (key, value) pairs as TOON text (no trailing newline)."""
    pad = "  " * indent
    lines: list[str] = []
    for key, value in items:
        k = _string(key) if _SPECIAL.search(key) else key
        if isinstance(value, Table):
            cols = ",".join(_string(c) for c in value.columns)
            lines.append(f"{pad}{k}[{len(value.rows)}]{{{cols}}}:")
            for row in value.rows:
                lines.append(f"{pad}  " + ",".join(scalar(c) for c in row))
        elif isinstance(value, (list, tuple)):
            if not value:
                lines.append(f"{pad}{k}[0]:")
            else:
                lines.append(f"{pad}{k}[{len(value)}]:")
                for item in value:
                    lines.append(f"{pad}  - {scalar(item)}")
        elif isinstance(value, dict):
            lines.append(f"{pad}{k}:")
            sub = encode(list(value.items()), indent + 1)
            if sub:
                lines.append(sub)
        else:
            lines.append(f"{pad}{k}: {scalar(value)}")
    return "\n".join(lines)
