"""shorthands/dedup_key.py : SHORTHAND with a discriminated-union result (extension to the doctrine).

Trims ONCE, internally, and returns an outcome instead of a bogus value.
Layer rule: may import conventions and primitives only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from bugfree_ref.conventions.presence import is_blank
from bugfree_ref.primitives.text import normalize_text


@dataclass(frozen=True)
class DedupOk:
    key: str
    ok: Literal[True] = True


@dataclass(frozen=True)
class DedupFailed:
    reason: Literal["empty", "no-identity"]
    candidate: str
    ok: Literal[False] = False


DedupKeyOutcome = DedupOk | DedupFailed
_HAS_IDENTITY = re.compile(r"[^\W_]", re.UNICODE)  # any letter or digit


def dedup_key(candidate: object) -> DedupKeyOutcome:
    raw = candidate if isinstance(candidate, str) else ""
    if is_blank(raw):
        return DedupFailed("empty", raw)
    key = normalize_text(raw)
    if not _HAS_IDENTITY.search(key):
        return DedupFailed("no-identity", raw)
    return DedupOk(key)
