"""business/presentation/age_label.py : BUSINESS LAYER. Product wording and thresholds.

"just now", the m/h/d/mo suffixes and the 60s/60m/24h/30d steps are PRODUCT choices that a design
or product owner would tune. The mechanics (parsing an instant) live in primitives/instant.py;
this module owns only the labels and where they switch. `now` is injected. Future timestamps
(clock skew) clamp to "just now"; invalid input returns the placeholder.
Layer rule: may import any lower layer; nothing below imports this module.
"""
from __future__ import annotations

from bugfree_ref.conventions.placeholder import UNKNOWN
from bugfree_ref.primitives.instant import to_epoch_ms


def format_age(at: object, now: object) -> str:
    t, n = to_epoch_ms(at), to_epoch_ms(now)
    if t is None or n is None:
        return UNKNOWN
    sec = max(0, int((n - t) // 1000))
    if sec < 60:
        return "just now"
    mins = sec // 60
    if mins < 60:
        return f"{mins}m"
    hrs = mins // 60
    if hrs < 24:
        return f"{hrs}h"
    days = hrs // 24
    return f"{days}d" if days < 30 else f"{days // 30}mo"
