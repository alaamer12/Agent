"""Conventions layer tests."""
import unittest
from bugfree_ref.conventions.presence import is_absent, is_blank, is_empty, or_default

NaN, INF = float("nan"), float("inf")


class Presence(unittest.TestCase):
    def test_absent_blank_empty(self):
        for v, a, b, e in [(None, True, True, True), ("", False, True, True), ("  \n", False, True, False),
                           (0, False, False, False), (False, False, False, False), ([], False, False, True),
                           ([0], False, False, False), ({}, False, False, True), (NaN, False, False, False)]:
            self.assertEqual((is_absent(v), is_blank(v), is_empty(v)), (a, b, e), repr(v))

    def test_or_default(self):
        self.assertEqual(or_default("  ", "x"), "x")
        self.assertEqual(or_default(0, 5), 0)  # 0 is a value, `or` would have replaced it


if __name__ == "__main__":
    unittest.main()
