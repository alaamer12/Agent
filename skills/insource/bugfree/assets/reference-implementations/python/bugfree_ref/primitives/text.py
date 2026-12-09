"""primitives/text.py : PRIMITIVE. Mechanics of ONE raw kind (text); no product opinion.

trim_text      : for STORING/DISPLAYING. Light cleanup.
normalize_text : for MATCHING/SEARCH/DEDUP. Aggressive canonical form; never store it over the
                 user's original; apply to BOTH needle and haystack via this function.
Both are total: non-strings become "".
Every fold is a project decision; confirm each and record it in CONTRACTS.md.
Ta Marbuta is deliberately NOT folded.
Layer rule: may import conventions and other primitives only.
"""
from __future__ import annotations

import re
import unicodedata

_ZW_TATWEEL_TASHKEEL = re.compile("[\u200b-\u200d\u2060\ufeff\u0640\u064b-\u065f\u0670]")
_WS = re.compile(r"\s+")
_FOLD = {
    **{ord(c): "\u0627" for c in "\u0622\u0623\u0625\u0671"},  # Alef variants -> bare Alef
    ord("\u0649"): "\u064a",  # Alef Maqsura -> Ya
    **{0x0660 + i: str(i) for i in range(10)},  # Arabic-Indic digits
    **{0x06F0 + i: str(i) for i in range(10)},  # Extended Arabic-Indic digits
}


def trim_text(v: object) -> str:
    return unicodedata.normalize("NFC", v).strip() if isinstance(v, str) else ""


def normalize_text(v: object) -> str:
    if not isinstance(v, str):
        return ""
    s = unicodedata.normalize("NFC", v).strip().lower()
    s = _ZW_TATWEEL_TASHKEEL.sub("", s).translate(_FOLD)
    s = _WS.sub(" ", s).strip()
    return unicodedata.normalize("NFC", s)
