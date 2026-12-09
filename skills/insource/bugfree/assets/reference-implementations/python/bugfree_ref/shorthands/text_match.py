"""shorthands/text_match.py : SHORTHAND. Matching rule built from the text primitive.

Needle and haystack ALWAYS go through the same normalization. A blank needle matches everything.
Layer rule: may import conventions and primitives only.
"""
from bugfree_ref.primitives.text import normalize_text


def text_includes(haystack: object, needle: object) -> bool:
    n = normalize_text(needle)
    return True if n == "" else n in normalize_text(haystack)
