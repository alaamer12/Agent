"""Primitives layer tests."""
import unittest
from datetime import datetime, timezone

from bugfree_ref.conventions.placeholder import UNKNOWN
from bugfree_ref.primitives.instant import format_clock_time, to_epoch_ms
from bugfree_ref.primitives.number import clamp, to_number
from bugfree_ref.primitives.number_format import format_decimal, format_number
from bugfree_ref.primitives.text import normalize_text, trim_text

NaN, INF = float("nan"), float("inf")


class Numbers(unittest.TestCase):
    def test_to_number(self):
        ok = {1: 1, 0: 0, "12.5": 12.5, " 12.5 ": 12.5, "1e3": 1000, ".5": 0.5, "5.": 5, "+7": 7, -0.5: -0.5}
        for i, o in ok.items():
            self.assertEqual(to_number(i), o, repr(i))
        for bad in [NaN, INF, -INF, "12.5abc", "", "   ", None, True, False, {}, [], "1,234", "0x10",
                    "1_000", "inf", "nan", "\u0661\u0662", 10**400]:
            self.assertIsNone(to_number(bad), repr(bad))

    def test_bool_is_not_a_number(self):
        self.assertIsNone(to_number(True))  # isinstance(True, int) is the trap

    def test_clamp(self):
        self.assertEqual((clamp(5, 0, 10), clamp(-5, 0, 10), clamp(50, 0, 10)), (5, 0, 10))
        self.assertEqual((clamp(NaN, 0, 10), clamp(NaN, 0, 10, 7), clamp(5, 10, 0)), (0, 7, 5))


class Text(unittest.TestCase):
    def test_normalize(self):
        for i, o in [("  Hello   World  ", "hello world"), ("\u0627\u0644\u0642\u064f\u0631\u0652\u0622\u0646", "\u0627\u0644\u0642\u0631\u0627\u0646"),
                     ("\u0623\u062d\u0645\u062f", "\u0627\u062d\u0645\u062f"), ("\u0661\u0662\u0663", "123"),
                     ("\u06f1\u06f2\u06f3", "123"), ("a\u200bb", "ab"), (None, ""), (42, "")]:
            self.assertEqual(normalize_text(i), o, repr(i))

    def test_idempotent(self):
        for s in ["  A  b ", "\u0627\u0644\u0642\u064f\u0631\u0652\u0622\u0646", "x\u200by", "\u0661\u0662"]:
            self.assertEqual(normalize_text(normalize_text(s)), normalize_text(s))

    def test_trim(self):
        self.assertEqual((trim_text("  a "), trim_text(None), trim_text(42)), ("a", "", ""))


class NumberFormat(unittest.TestCase):
    def test_number_and_decimal(self):
        self.assertEqual(format_number(1234567), "1,234,567")
        self.assertEqual(format_number(None), UNKNOWN)
        self.assertEqual(format_number(2.5), "3")  # round() would give 2 (banker's rounding)
        self.assertEqual(format_decimal(1.005, 2), "1.01")  # round(1.005, 2) gives 1.0
        self.assertEqual(format_decimal(-0.001, 2), "0.00")
        self.assertEqual(format_decimal(1, 99), "1.0000000000")
        self.assertEqual(format_decimal(1, 1.5), "1")


class Instant(unittest.TestCase):
    def test_epoch_and_clock(self):
        self.assertIsNone(to_epoch_ms("garbage"))
        self.assertEqual(to_epoch_ms("2026-01-10T00:00:00"), to_epoch_ms("2026-01-10T00:00:00Z"))  # offset-less = UTC
        self.assertEqual(format_clock_time("2026-01-10T09:05:00Z"), "09:05")
        self.assertIsNone(format_clock_time("garbage"))
        self.assertIsNone(format_clock_time(None))


if __name__ == "__main__":
    unittest.main()
