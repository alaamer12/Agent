"""business/metrics/metric.py : BUSINESS LAYER. Notation profiles: the scenario table, its
validation, the dispatch and the FALLBACK POLICY.

What lives here is policy: which scenarios exist, what a profile field means, when an unlocked exact
value falls back to compact. The generic renderers (compact, ordinal, timer, signed percent) live in
shorthands/notations.py and know nothing about profiles.

Names are EXAMPLES; name them for your business. Field reading (confirm with the profile owner):
  notation / decimals / typeface (UI hint, unused here) / precision_floor_locked (never degrade)
  / max_fallback_width (unlocked exact_grouped text longer than this falls back to compact).
Totality is for VALUES (bad value -> placeholder). Bad CONFIGURATION fails fast at load time.
Layer rule: may import any lower layer; nothing below imports this module.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Mapping

from bugfree_ref.conventions.placeholder import UNKNOWN
from bugfree_ref.primitives.number import to_number
from bugfree_ref.primitives.number_format import format_decimal
from bugfree_ref.shorthands.notations import (format_compact, format_ordinal, format_signed_percent,
                                              format_timer)

Notation = Literal["exact_grouped", "exact_ordinal", "compact", "signed_percent", "timer"]
_NOTATIONS = ("exact_grouped", "exact_ordinal", "compact", "signed_percent", "timer")


@dataclass(frozen=True)
class MetricProfile:
    notation: Notation
    decimals: int
    typeface: str
    precision_floor_locked: bool
    max_fallback_width: int | None


def _is_int(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def profile_from_json(key: str, raw: Mapping[str, object]) -> MetricProfile:
    def bad(why: str):
        raise ValueError(f'metric profile "{key}": {why}')

    if raw.get("notation") not in _NOTATIONS:
        bad(f'unknown notation "{raw.get("notation")}"')
    d = raw.get("decimals")
    if not _is_int(d) or not 0 <= d <= 10:
        bad("decimals must be an integer 0..10")
    if not isinstance(raw.get("typeface"), str) or raw["typeface"] == "":
        bad("typeface must be a non-empty string")
    if not isinstance(raw.get("precisionFloorLocked"), bool):
        bad("precisionFloorLocked must be boolean")
    w = raw.get("maxFallbackWidth")
    if w is not None and (not _is_int(w) or w < 1):
        bad("maxFallbackWidth must be null or an integer >= 1")
    return MetricProfile(raw["notation"], d, raw["typeface"], raw["precisionFloorLocked"], w)  # type: ignore[arg-type]


def load_profiles(path: Path) -> dict[str, MetricProfile]:
    table = json.loads(path.read_text(encoding="utf-8"))["profiles"]
    return {k: profile_from_json(k, v) for k, v in table.items()}


def render_metric(value: object, p: MetricProfile) -> str:
    n = to_number(value)
    if n is None:
        return UNKNOWN
    if p.notation == "exact_ordinal":
        return format_ordinal(n)
    if p.notation == "compact":
        return format_compact(n, p.decimals)
    if p.notation == "signed_percent":
        return format_signed_percent(n, p.decimals)
    if p.notation == "timer":
        return format_timer(n)
    exact = format_decimal(n, p.decimals)  # exact_grouped
    w = p.max_fallback_width
    if not p.precision_floor_locked and w is not None and len(exact) > w:  # fallback POLICY
        return format_compact(n, p.decimals)
    return exact


class MetricFormatter:
    def __init__(self, table: Mapping[str, MetricProfile]):
        self._table = dict(table)

    def profile(self, key: str) -> MetricProfile:  # for the UI layer
        try:
            return self._table[key]
        except KeyError:
            raise KeyError(f'unknown metric profile "{key}"') from None  # programmer error

    def format(self, value: object, key: str) -> str:
        return render_metric(value, self.profile(key))
