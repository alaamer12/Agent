"""business/funds/nav.py : BUSINESS LAYER. An ILLUSTRATIVE example domain ("a numeric value with a freshness
rule"): swap NAV for invoices, prices, inventory counts, whatever your business has. The choices
below are reasonable defaults that make the example concrete, not requirements.

Layer rule: may import any lower layer; nothing below imports this module.
Contract used by this example:
  * NAV displays with NAV_PLACES decimals.
  * MISSING: absent/invalid/unparseable value, or invalid as_of.
  * STALE: as_of earlier than the latest expected NAV day = most recent weekday in MARKET_TZ
    relative to the injected `now`. Holidays NOT modelled (swap in a trading calendar).
  * "empty" = missing or stale. Zero is a legal NAV. Missing is never shown as 0.
  * as_of datetimes without an offset are read as UTC (primitives/instant.py).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from bugfree_ref.primitives.number_format import format_decimal
from bugfree_ref.primitives.number import to_number
from bugfree_ref.primitives.instant import to_epoch_ms

NAV_PLACES = 4
MARKET_TZ = ZoneInfo("America/New_York")
_DATE_ONLY = re.compile(r"\d{4}-\d{2}-\d{2}")


@dataclass(frozen=True)
class NavMissing:
    kind: Literal["missing"] = "missing"


@dataclass(frozen=True)
class NavStale:
    value: float
    as_of: str
    kind: Literal["stale"] = "stale"


@dataclass(frozen=True)
class NavFresh:
    value: float
    as_of: str
    kind: Literal["fresh"] = "fresh"


NavState = NavMissing | NavStale | NavFresh


def to_market_day(v: object) -> str | None:
    if not isinstance(v, str) or v.strip() == "":
        return None
    s = v.strip()
    if _DATE_ONLY.fullmatch(s):
        return s  # already a calendar day; never run it through a timezone
    ms = to_epoch_ms(s)
    if ms is None:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).astimezone(MARKET_TZ).date().isoformat()


def latest_expected_nav_day(now: datetime) -> str:
    d: date = now.astimezone(MARKET_TZ).date()
    while d.weekday() >= 5:  # Sat=5, Sun=6
        d -= timedelta(days=1)
    return d.isoformat()


def nav_state(nav: object, as_of: object, now: datetime) -> NavState:
    value, day = to_number(nav), to_market_day(as_of)
    if value is None or day is None:
        return NavMissing()
    if day >= latest_expected_nav_day(now):
        return NavFresh(value, day)
    return NavStale(value, day)


def empty_nav(nav: object, as_of: object, now: datetime) -> bool:
    return nav_state(nav, as_of, now).kind != "fresh"


def format_nav(nav: object) -> str:
    return format_decimal(nav, NAV_PLACES)
