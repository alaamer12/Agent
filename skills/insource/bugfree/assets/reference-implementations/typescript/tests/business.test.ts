/** Business layer tests.
 *   run: bunx tsx --test tests/business.test.ts
 */
import test from "node:test";
import assert from "node:assert/strict";
import { UNKNOWN } from "../conventions/placeholder";
import { formatAge } from "../business/presentation/ageLabel";
import { navState, emptyNav, formatNAV, latestExpectedNavDay } from "../business/funds/nav";

const table = <I, O>(name: string, fn: (i: I) => O, rows: [I, O][]) =>
  test(name, () => { for (const [i, o] of rows) assert.deepEqual(fn(i), o, `${name}(${String(i)})`); });

test("formatAge handles skew and invalid input", () => {
  const now = Date.parse("2026-01-10T12:00:00Z");
  assert.equal(formatAge("2026-01-10T11:59:30Z", now), "just now");
  assert.equal(formatAge("2026-01-10T11:00:00Z", now), "1h");
  assert.equal(formatAge("2026-01-10T11:55:00Z", now), "5m");
  assert.equal(formatAge("2026-01-07T12:00:00Z", now), "3d");
  assert.equal(formatAge("2025-10-10T12:00:00Z", now), "3mo");
  assert.equal(formatAge("2026-01-10T12:00:05Z", now), "just now"); // future: never "-5s"
  assert.equal(formatAge("garbage", now), UNKNOWN);
  assert.equal(formatAge(null, now), UNKNOWN);
});
const WED = new Date("2026-01-14T15:00:00Z");  // Wednesday
const SAT = new Date("2026-01-17T15:00:00Z");  // Saturday
const MON = new Date("2026-01-19T15:00:00Z");  // Monday
test("latestExpectedNavDay skips weekends", () => {
  assert.equal(latestExpectedNavDay(WED), "2026-01-14");
  assert.equal(latestExpectedNavDay(SAT), "2026-01-16"); // Friday
  assert.equal(latestExpectedNavDay(MON), "2026-01-19");
});
test("navState: missing / fresh / stale", () => {
  assert.deepEqual(navState(null, "2026-01-14", WED), { kind: "missing" });
  assert.deepEqual(navState("x", "2026-01-14", WED), { kind: "missing" });
  assert.deepEqual(navState(12.3456, "garbage", WED), { kind: "missing" });
  assert.deepEqual(navState(12.3456, "2026-01-14", WED), { kind: "fresh", value: 12.3456, asOf: "2026-01-14" });
  assert.deepEqual(navState(12.3456, "2026-01-13", WED), { kind: "stale", value: 12.3456, asOf: "2026-01-13" });
});
test("navState: Friday's NAV is fresh on Saturday, stale on Monday", () => {
  assert.equal(navState(10, "2026-01-16", SAT).kind, "fresh");
  assert.equal(navState(10, "2026-01-16", MON).kind, "stale");
});
test("offset-less datetimes are read as UTC (same as Python)", () => {
  // 02:00 UTC on the 15th is 21:00 on the 14th in New York
  assert.equal(navState(10, "2026-01-15T02:00:00", WED).kind, "fresh");
  assert.deepEqual(navState(10, "2026-01-15T02:00:00", WED), { kind: "fresh", value: 10, asOf: "2026-01-14" });
});
test("navState: zero is a value, not missing", () => {
  assert.equal(navState(0, "2026-01-14", WED).kind, "fresh");
});
test("emptyNav = missing or stale; formatNAV never invents zero", () => {
  assert.equal(emptyNav(null, null, WED), true);
  assert.equal(emptyNav(10, "2026-01-13", WED), true);
  assert.equal(emptyNav(10, "2026-01-14", WED), false);
  assert.equal(formatNAV(12.3456789), "12.3457");
  assert.equal(formatNAV(null), UNKNOWN);
  assert.equal(formatNAV(0), "0.0000");
});

