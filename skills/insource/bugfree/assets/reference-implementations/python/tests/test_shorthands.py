"""Shorthands layer tests."""
import unittest
from bugfree_ref.conventions.placeholder import UNKNOWN
from bugfree_ref.shorthands.dedup_key import DedupFailed, DedupOk, dedup_key
from bugfree_ref.shorthands.notations import format_compact, format_ordinal, format_signed_percent, format_timer
from bugfree_ref.shorthands.number_labels import format_floor, format_percent, plural
from bugfree_ref.shorthands.text_match import text_includes

NaN, INF = float("nan"), float("inf")


class Labels(unittest.TestCase):
    def test_percent_floor_plural(self):
        self.assertEqual(format_percent(0.256), "25.6%")
        self.assertEqual(format_floor(20, True), "20+")
        self.assertEqual(format_floor(None, True), UNKNOWN)
        self.assertEqual(format_floor(20, False), "20")
        self.assertEqual([plural(n, "video") for n in (0, 1, 2)], ["0 videos", "1 video", "2 videos"])
        self.assertEqual(plural(2, "person", "people"), "2 people")
        self.assertEqual(plural(NaN, "video"), f"{UNKNOWN} videos")


class TextMatch(unittest.TestCase):
    def test_includes_normalizes_both_sides(self):
        self.assertTrue(text_includes("\u0627\u0644\u0642\u064f\u0631\u0652\u0622\u0646 \u0627\u0644\u0643\u0631\u064a\u0645", "\u0627\u0644\u0642\u0631\u0627\u0646"))
        self.assertTrue(text_includes("Hello World", "  WORLD "))
        self.assertTrue(text_includes("abc", "   "))
        self.assertFalse(text_includes(None, "a"))


class Notations(unittest.TestCase):
    def test_generic_renderers(self):
        self.assertEqual(format_compact(999950, 1), "1M")      # boundary rolls over, never "1000K"
        self.assertEqual(format_compact(-1234, 1), "-1.2K")
        self.assertEqual(format_ordinal(112), "112th")
        self.assertEqual(format_ordinal(2.5), UNKNOWN)
        self.assertEqual(format_timer(3725), "1:02:05")
        self.assertEqual(format_timer(-5), "0:00")
        self.assertEqual(format_signed_percent(-0.0004, 1), "0.0%")  # no sign on a value that rounds to zero


class Outcome(unittest.TestCase):
    def test_dedup_key(self):
        self.assertEqual(dedup_key("  Foo  Bar "), DedupOk("foo bar"))
        self.assertEqual(dedup_key("   "), DedupFailed("empty", "   "))
        self.assertEqual(dedup_key(None), DedupFailed("empty", ""))
        self.assertEqual(dedup_key("---"), DedupFailed("no-identity", "---"))


if __name__ == "__main__":
    unittest.main()
