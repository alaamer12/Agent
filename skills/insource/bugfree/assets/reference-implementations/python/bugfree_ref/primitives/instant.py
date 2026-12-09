"""primitives/instant.py : PRIMITIVE. Mechanics of ONE raw kind (points in time).

to_epoch_ms: ISO-8601 string, datetime or epoch-milliseconds number -> epoch ms, or None.
  An ISO datetime WITHOUT an offset is read as UTC (never machine-local time), in every language.
format_clock_time: "HH:MM" in UTC, or None (not the placeholder) so a caller can DROP a whole
  "as of ..." phrase instead of rendering "as of —".
Layer rule: may import conventions and other primitives only.
"""
from __future__ import annotations

from datetime import datetime, timezone

from bugfree_ref.primitives.number import to_number


def to_epoch_ms(v: object) -> float | None:
    if isinstance(v, datetime):
        d = v if v.tzinfo else v.replace(tzinfo=timezone.utc)
        return d.timestamp() * 1000
    if isinstance(v, str):
        try:
            d = datetime.fromisoformat(v.strip())
        except ValueError:
            return None
        d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        return d.timestamp() * 1000
    return to_number(v)


def format_clock_time(at: object) -> str | None:
    t = to_epoch_ms(at)
    if t is None:
        return None
    d = datetime.fromtimestamp(t / 1000, tz=timezone.utc)
    return f"{d.hour:02d}:{d.minute:02d}"
