"""shorthands/number_labels.py : SHORTHAND. Composes primitives into a reusable rule that is
independent of any product or domain. No thresholds or wording a product team would tune.
Layer rule: may import conventions and primitives only.
"""
from __future__ import annotations

from bugfree_ref.conventions.placeholder import UNKNOWN
from bugfree_ref.primitives.number import to_number
from bugfree_ref.primitives.number_format import fixed, format_number


def format_percent(ratio: object) -> str:
    """Input is a RATIO (0.256 -> '25.6%'). Up to 1 decimal, trailing zeros trimmed."""
    n = to_number(ratio)
    if n is None:
        return UNKNOWN
    s = fixed(n * 100, 1)
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return f"{s}%"


def format_floor(value: object, more: bool) -> str:
    """'20+' only when the value is known AND the scan was truncated. Never '—+'."""
    n = format_number(value)
    return n if n == UNKNOWN or more is not True else f"{n}+"


def plural(count: object, word: str, plural_word: str | None = None) -> str:
    many = plural_word if plural_word is not None else f"{word}s"
    n = to_number(count)
    if n is None:
        return f"{UNKNOWN} {many}"
    return f"{format_number(n)} {word if n == 1 else many}"
