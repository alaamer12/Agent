"""primitives/number_format.py : PRIMITIVE. Turns ONE raw kind (numbers) into text.

No product wording, no units, no thresholds: only rounding and grouping.
Rounding contract (matches Intl "halfExpand"): a decimal half rounds AWAY from zero, computed on
the shortest decimal representation (1.005 -> "1.01"; JS toFixed(2) gives "1.00", Python
round(1.005, 2) gives 1.0). A value that rounds to zero prints WITHOUT a sign ("0.00").
Layer rule: may import conventions and other primitives only.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, localcontext

from bugfree_ref.conventions.placeholder import UNKNOWN
from bugfree_ref.primitives.number import to_number


def fixed(n: float, places: int) -> str:
    """Thousands-grouped fixed decimals, half away from zero, no negative zero."""
    with localcontext() as ctx:
        ctx.prec = 80
        q = Decimal(repr(n)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    if q == 0:
        q = abs(q)
    return format(q, f",.{places}f")


def format_number(v: object) -> str:
    n = to_number(v)
    return UNKNOWN if n is None else fixed(n, 0)


def format_decimal(v: object, places: object) -> str:
    n = to_number(v)
    if n is None:
        return UNKNOWN
    p = min(10, max(0, places)) if isinstance(places, int) and not isinstance(places, bool) else 0
    return fixed(n, p)
