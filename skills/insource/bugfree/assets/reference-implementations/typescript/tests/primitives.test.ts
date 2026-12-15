/** Primitives layer tests.
 *   run: bunx tsx --test tests/primitives.test.ts
 */
import test from "node:test";
import assert from "node:assert/strict";
import { UNKNOWN } from "../conventions/placeholder";
import { toNumber, clamp } from "../primitives/number";
import { formatNumber, formatDecimal } from "../primitives/numberFormat";
import { trimText, normalizeText } from "../primitives/text";
import { toEpochMs, formatClockTime } from "../primitives/instant";

const table = <I, O>(name: string, fn: (i: I) => O, rows: [I, O][]) =>
  test(name, () => { for (const [i, o] of rows) assert.deepEqual(fn(i), o, `${name}(${String(i)})`); });

table("toNumber", toNumber, [
  [1, 1], [0, 0], [-0.5, -0.5], [NaN, null], [Infinity, null], [-Infinity, null],
  ["12.5", 12.5], [" 12.5 ", 12.5], ["12.5abc", null], ["", null], ["   ", null],
  [null, null], [undefined, null], [true, null], [{}, null], [[], null], ["1,234", null],
  ["0x10", null], ["1_000", null], ["Infinity", null], ["nan", null], ["\u0661\u0662", null],
  ["1e3", 1000], [".5", 0.5], ["5.", 5], ["+7", 7],
]);
test("clamp", () => {
  assert.equal(clamp(5, 0, 10), 5);
  assert.equal(clamp(-5, 0, 10), 0);
  assert.equal(clamp(50, 0, 10), 10);
  assert.equal(clamp(NaN, 0, 10), 0);
  assert.equal(clamp(NaN, 0, 10, 7), 7);
  assert.equal(clamp(5, 10, 0), 5); // swapped bounds
});

// ---------- text ----------
test("trimText is total", () => {
  assert.equal(trimText("  a "), "a");
  assert.equal(trimText(null), "");
  assert.equal(trimText(42), "");
});
table("normalizeText", normalizeText, [
  ["  Hello   World  ", "hello world"],
  ["\u0627\u0644\u0642\u064F\u0631\u0652\u0622\u0646", "\u0627\u0644\u0642\u0631\u0627\u0646"], // القُرْآن -> القران
  ["\u0623\u062D\u0645\u062F", "\u0627\u062D\u0645\u062F"],                                         // أحمد -> احمد
  ["\u0661\u0662\u0663", "123"],                                                                    // ١٢٣
  ["\u06F1\u06F2\u06F3", "123"],                                                                    // ۱۲۳
  ["a\u200Bb", "ab"],
  [null, ""], [undefined, ""], [42, ""],
]);
test("normalizeText is idempotent", () => {
  for (const s of ["  A  b ", "\u0627\u0644\u0642\u064F\u0631\u0652\u0622\u0646", "x\u200By", "\u0661\u0662"]) {
    assert.equal(normalizeText(normalizeText(s)), normalizeText(s));
  }
});
table("formatNumber", formatNumber, [
  [1234567, "1,234,567"], [0, "0"], [-0, "0"], [null, UNKNOWN], [undefined, UNKNOWN],
  [NaN, UNKNOWN], [Infinity, UNKNOWN], ["", UNKNOWN], ["12", "12"], ["x", UNKNOWN],
]);
test("formatDecimal", () => {
  assert.equal(formatDecimal(1234.5, 2), "1,234.50");
  assert.equal(formatDecimal(null, 2), UNKNOWN);
  assert.equal(formatDecimal(NaN, 2), UNKNOWN);
  assert.equal(formatDecimal(-0, 2), "0.00");
  assert.equal(formatDecimal(1, 99), "1.0000000000"); // places clamped to 10
  assert.equal(formatDecimal(1, 1.5), "1");           // non-integer places -> 0
});
test("formatClockTime returns null (not UNKNOWN) so callers can omit 'as of'", () => {
  assert.equal(formatClockTime("2026-01-10T09:05:00Z"), "09:05");
  assert.equal(formatClockTime("garbage"), null);
  assert.equal(formatClockTime(null), null);
});

// ---------- outcome ----------
test("toEpochMs reads offset-less datetimes as UTC (same as Python)", () => {
  assert.equal(toEpochMs("2026-01-10T00:00:00"), toEpochMs("2026-01-10T00:00:00Z"));
  assert.equal(toEpochMs("garbage"), null);
});
