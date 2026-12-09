"""Golden vectors shared with every other implementation."""
import json
import math
import unittest
from pathlib import Path

from bugfree_ref.primitives.number import to_number
from bugfree_ref.primitives.number_format import format_decimal, format_number
from bugfree_ref.primitives.text import normalize_text
from bugfree_ref.shorthands.number_labels import format_floor, format_percent, plural

NaN, INF = float("nan"), float("inf")


def _decode(v):
    if isinstance(v, dict) and "$" in v:
        return {"undefined": None, "nan": NaN, "infinity": INF, "-infinity": -INF, "-0": -0.0}[v["$"]]
    return v


class Golden(unittest.TestCase):
    """Same JSON the TypeScript runner uses. Note: 'undefined' decodes to None here."""

    def test_vectors(self):
        path = Path(__file__).parent.parent.parent.parent / "fixtures" / "golden-vectors.json"
        impl = {"normalizeText": normalize_text, "toNumber": to_number, "formatNumber": format_number,
                "formatDecimal": format_decimal, "formatPercent": format_percent,
                "formatFloor": format_floor, "plural": plural}
        vectors = json.loads(path.read_text(encoding="utf-8"))["helpers"]
        for name, rows in vectors.items():
            self.assertIn(name, impl, f"no implementation registered for {name}")
            for i, row in enumerate(rows):
                got = impl[name](*[_decode(a) for a in row["input"]])
                want = _decode(row["expected"])
                self.assertEqual(got, want, f"{name}[{i}] input={row['input']!r}")
                if isinstance(want, float) and math.isnan(want):
                    self.fail("NaN expected values are not used")


if __name__ == "__main__":
    unittest.main()
