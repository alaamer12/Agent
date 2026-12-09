"""shorthands/notations.py : SHORTHAND. Generic number notations (compact, ordinal, timer, signed
percent). Reusable by ANY product; knows nothing about profiles, scenarios or fallback policy
(those are BUSINESS decisions, see business/metrics/metric.py).

Contracts: compact rolls over at the unit boundary (999,950 at 1 decimal is "1M", never "1000K");
timer floors fractional seconds and clamps negatives to 0; ordinals are English; signed percent takes
a RATIO and never prints a sign on a value that rounds to zero.
Layer rule: may import conventions and primitives only.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, localcontext

from bugfree_ref.conventions.placeholder import UNKNOWN
from bugfree_ref.primitives.number_format import fixed, format_decimal

_UNITS = ("", "K", "M", "B", "T")


def _round_plain(x: Decimal, places: int) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = 80
        return x.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _trim_zeros(s: str) -> str:
    return s.rstrip("0").rstrip(".") if "." in s else s


def format_compact(n: float, decimals: int) -> str:
    absd = Decimal(repr(abs(n)))
    k = 0
    while k < 4 and absd >= Decimal(1000) ** (k + 1):
        k += 1
    r = _round_plain(absd.scaleb(-3 * k), decimals)
    if r >= 1000 and k < 4:
        k += 1
        r = _round_plain(absd.scaleb(-3 * k), decimals)
    body = fixed(float(r), decimals) if k == 4 else format(r, f".{decimals}f")
    return f"{'-' if n < 0 and r != 0 else ''}{_trim_zeros(body)}{_UNITS[k]}"


def format_ordinal(n: float) -> str:
    if n != int(n) or n < 1:
        return UNKNOWN
    i = int(n)
    last2, last1 = i % 100, i % 10
    suffix = "th" if 11 <= last2 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(last1, "th")
    return f"{format_decimal(i, 0)}{suffix}"


def format_timer(seconds: float) -> str:
    s = max(0, int(seconds // 1))
    h, m, r = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{r:02d}" if h > 0 else f"{m}:{r:02d}"


def format_signed_percent(ratio: float, decimals: int) -> str:
    s = format_decimal(ratio * 100, decimals)
    if s.startswith("-") or _trim_zeros(s) == "0":
        return f"{s}%"
    return f"+{s}%"
