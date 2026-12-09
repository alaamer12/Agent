"""test_metric.py : notation-profile engine. Loads the SAME profile table and vectors as TypeScript.
Run from the python/ folder:  python3 -m unittest discover -s tests -t .
"""
import json
import unittest
from pathlib import Path

from bugfree_ref.business.metrics.metric import MetricFormatter, load_profiles, profile_from_json

FIX = Path(__file__).parent.parent.parent.parent / "fixtures"
NaN = float("nan")


def _decode(v):
    if isinstance(v, dict) and "$" in v:
        return {"nan": NaN, "undefined": None}[v["$"]]
    return v


class Metric(unittest.TestCase):
    def setUp(self):
        self.fmt = MetricFormatter(load_profiles(FIX / "metric-profiles.json"))

    def test_vectors(self):
        rows = json.loads((FIX / "metric-vectors.json").read_text(encoding="utf-8"))["rows"]
        for i, r in enumerate(rows):
            got = self.fmt.format(_decode(r["input"][0]), r["profile"])
            self.assertEqual(got, r["expected"], f"row {i}: {r['profile']}({r['input'][0]!r})")

    def test_profile_exposes_ui_hints(self):
        self.assertEqual(self.fmt.profile("countdown").typeface, "mono")
        self.assertEqual(self.fmt.profile("leaderboard_rank").max_fallback_width, 12)

    def test_unknown_profile_is_a_programmer_error(self):
        with self.assertRaises(KeyError):
            self.fmt.format(1, "nope")

    def test_bad_configuration_fails_fast_at_load(self):
        ok = {"notation": "compact", "decimals": 1, "typeface": "mono", "precisionFloorLocked": False, "maxFallbackWidth": None}
        profile_from_json("ok", ok)
        for patch in [{"notation": "fancy"}, {"decimals": 11}, {"decimals": True}, {"typeface": ""},
                      {"precisionFloorLocked": "yes"}, {"maxFallbackWidth": 0}]:
            with self.assertRaises(ValueError, msg=str(patch)):
                profile_from_json("bad", {**ok, **patch})


if __name__ == "__main__":
    unittest.main()
