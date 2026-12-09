"""primitives/number.py : PRIMITIVE. Mechanics of ONE raw kind (numbers); no product opinion.

to_number(v) -> finite float, or None.
  * bool is NOT a number (in Python `True` is an int; a classic leak).
  * str: trimmed, must match plain ASCII DECIMAL syntax. So "12.5abc", "", "0x10", "1_000",
    "inf", "nan" and non-ASCII digits are all None. Stricter than float() on purpose:
    float("1_000") == 1000.0, float("nan") is nan, float("\u0661\u0662") == 12.0, and JS
    Number("0x10") is 16. One shared grammar makes every language agree (see golden vectors).
Layer rule: may import conventions only.
"""
from __future__ import annotations

import math
import re

from bugfree_ref.conventions.presence import is_blank

_DECIMAL = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?", re.ASCII)


def to_number(v: object) -> float | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        try:
            f = float(v)
        except OverflowError:
            return None
        return f if math.isfinite(f) else None
    if isinstance(v, str) and not is_blank(v):
        t = v.strip()
        if not _DECIMAL.fullmatch(t):
            return None
        try:
            f = float(t)
        except (ValueError, OverflowError):
            return None
        return f if math.isfinite(f) else None
    return None


def clamp(v: object, lo: float, hi: float, fallback: float | None = None) -> float:
    """Clamp into [lo, hi]. Non-finite v -> fallback (default lo). Swapped bounds are fixed."""
    n = to_number(v)
    a, b = min(lo, hi), max(lo, hi)
    if n is None:
        return lo if fallback is None else fallback
    return min(b, max(a, n))
