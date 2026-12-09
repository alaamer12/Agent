"""Business layer tests."""
import unittest
from datetime import datetime, timezone

from bugfree_ref.business.funds.nav import empty_nav, format_nav, latest_expected_nav_day, nav_state
from bugfree_ref.business.presentation.age_label import format_age
from bugfree_ref.conventions.placeholder import UNKNOWN

NaN, INF = float("nan"), float("inf")


class AgeLabel(unittest.TestCase):
    def test_age(self):
        now = datetime(2026, 1, 10, 12, 0, tzinfo=timezone.utc)
        for at, o in [("2026-01-10T11:59:30Z", "just now"), ("2026-01-10T11:00:00Z", "1h"), ("2026-01-10T11:55:00Z", "5m"),
                      ("2026-01-07T12:00:00Z", "3d"), ("2025-10-10T12:00:00Z", "3mo"),
                      ("2026-01-10T12:00:05Z", "just now"), ("garbage", UNKNOWN), (None, UNKNOWN)]:
            self.assertEqual(format_age(at, now), o, repr(at))


WED = datetime(2026, 1, 14, 15, tzinfo=timezone.utc)
SAT = datetime(2026, 1, 17, 15, tzinfo=timezone.utc)
MON = datetime(2026, 1, 19, 15, tzinfo=timezone.utc)


class Nav(unittest.TestCase):
    def test_latest_expected_day_skips_weekends(self):
        self.assertEqual([latest_expected_nav_day(d) for d in (WED, SAT, MON)], ["2026-01-14", "2026-01-16", "2026-01-19"])

    def test_states(self):
        self.assertEqual(nav_state(None, "2026-01-14", WED).kind, "missing")
        self.assertEqual(nav_state(12.3456, "garbage", WED).kind, "missing")
        self.assertEqual(nav_state(12.3456, "2026-01-14", WED).kind, "fresh")
        self.assertEqual(nav_state(12.3456, "2026-01-13", WED).kind, "stale")
        self.assertEqual(nav_state(10, "2026-01-16", SAT).kind, "fresh")
        self.assertEqual(nav_state(10, "2026-01-16", MON).kind, "stale")
        self.assertEqual(nav_state(0, "2026-01-14", WED).kind, "fresh")  # zero is a value

    def test_offsetless_datetimes_are_utc(self):
        st = nav_state(10, "2026-01-15T02:00:00", WED)
        self.assertEqual((st.kind, st.as_of), ("fresh", "2026-01-14"))

    def test_empty_and_format(self):
        self.assertTrue(empty_nav(None, None, WED))
        self.assertTrue(empty_nav(10, "2026-01-13", WED))
        self.assertFalse(empty_nav(10, "2026-01-14", WED))
        self.assertEqual((format_nav(12.3456789), format_nav(None), format_nav(0)), ("12.3457", UNKNOWN, "0.0000"))


if __name__ == "__main__":
    unittest.main()
