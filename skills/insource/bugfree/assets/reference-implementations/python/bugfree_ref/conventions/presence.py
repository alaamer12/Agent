"""conventions/presence.py : CONVENTION LAYER (names are examples; use what fits your business).

The ONLY module that decides what "nothing" means.
  absent : None.
  blank  : absent, or text that is only whitespace.
  empty  : absent, or "", [], {}, set() (no content). Whitespace-only text is NOT empty, it is blank.
  0 and False are values. NaN/inf are invalid numbers (see primitives/number.py), not absent.

Python trap this exists for: `if not x` collapses None, "", 0, False, [] and 0.0 together.
Layer rule: imports nothing from this package.
"""
from __future__ import annotations

from typing import TypeVar

T = TypeVar("T")


def is_absent(v: object) -> bool:
    return v is None


def is_blank(v: object) -> bool:
    return is_absent(v) or (isinstance(v, str) and v.strip() == "")


def is_empty(v: object) -> bool:
    if is_absent(v):
        return True
    if isinstance(v, (str, list, tuple, dict, set, frozenset)):
        return len(v) == 0
    return False


def or_default(v: T | None, fallback: T) -> T:
    return fallback if is_blank(v) else v  # type: ignore[return-value]
