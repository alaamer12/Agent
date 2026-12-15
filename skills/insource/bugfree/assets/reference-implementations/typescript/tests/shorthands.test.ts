/** Shorthands layer tests.
 *   run: bunx tsx --test tests/shorthands.test.ts
 */
import test from "node:test";
import assert from "node:assert/strict";
import { UNKNOWN } from "../conventions/placeholder";
import { formatPercent, formatFloor, plural } from "../shorthands/numberLabels";
import { textIncludes } from "../shorthands/textMatch";
import { dedupKey } from "../shorthands/dedupKey";
import { formatCompact, formatOrdinal, formatTimer, formatSignedPercent } from "../shorthands/notations";

const table = <I, O>(name: string, fn: (i: I) => O, rows: [I, O][]) =>
  test(name, () => { for (const [i, o] of rows) assert.deepEqual(fn(i), o, `${name}(${String(i)})`); });

table("formatPercent", formatPercent, [[0.256, "25.6%"], [0, "0%"], [1, "100%"], [null, UNKNOWN], [NaN, UNKNOWN]]);
test("formatFloor never renders '—+' and never hides truncation", () => {
  assert.equal(formatFloor(20, true), "20+");
  assert.equal(formatFloor(20, false), "20");
  assert.equal(formatFloor(null, true), UNKNOWN);
  assert.equal(formatFloor(NaN, true), UNKNOWN);
  assert.equal(formatFloor(5000, true), "5,000+");
});
test("plural", () => {
  assert.equal(plural(0, "video"), "0 videos");
  assert.equal(plural(1, "video"), "1 video");
  assert.equal(plural(2, "video"), "2 videos");
  assert.equal(plural(2, "person", "people"), "2 people");
  assert.equal(plural(1, "person", "people"), "1 person");
  assert.equal(plural(NaN, "video"), `${UNKNOWN} videos`);
  assert.equal(plural(1000, "video"), "1,000 videos");
});
test("textIncludes normalizes BOTH sides", () => {
  assert.equal(textIncludes("\u0627\u0644\u0642\u064F\u0631\u0652\u0622\u0646 \u0627\u0644\u0643\u0631\u064A\u0645", "\u0627\u0644\u0642\u0631\u0627\u0646"), true);
  assert.equal(textIncludes("Hello World", "  WORLD "), true);
  assert.equal(textIncludes("abc", "   "), true); // blank needle matches everything: documented
  assert.equal(textIncludes(null, "a"), false);
});

// ---------- format ----------
test("dedupKey is a total outcome", () => {
  assert.deepEqual(dedupKey("  Foo  Bar "), { ok: true, key: "foo bar" });
  assert.deepEqual(dedupKey("   "), { ok: false, reason: "empty", candidate: "   " });
  assert.deepEqual(dedupKey(null), { ok: false, reason: "empty", candidate: "" });
  assert.deepEqual(dedupKey("---"), { ok: false, reason: "no-identity", candidate: "---" });
});

// ---------- business: NAV ----------
test("generic notations", () => {
  assert.equal(formatCompact(999950, 1), "1M");          // boundary rolls over, never "1000K"
  assert.equal(formatCompact(-1234, 1), "-1.2K");
  assert.equal(formatOrdinal(112), "112th");
  assert.equal(formatOrdinal(2.5), UNKNOWN);
  assert.equal(formatTimer(3725), "1:02:05");
  assert.equal(formatTimer(-5), "0:00");
  assert.equal(formatSignedPercent(-0.0004, 1), "0.0%"); // no sign on a value that rounds to zero
});
