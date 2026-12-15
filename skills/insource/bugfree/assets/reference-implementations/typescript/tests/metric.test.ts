/**
 * metric.test.ts : notation-profile engine; loads the SAME profile table and vectors as Python.
 *   run: bunx tsx --test tests/metric.test.ts
 */
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createMetricFormatter, validateProfiles, type MetricProfile } from "../business/metrics/metric";

const read = (f: string) => JSON.parse(readFileSync(new URL(`../../../fixtures/${f}`, import.meta.url), "utf8"));
const profiles = read("metric-profiles.json").profiles as Record<string, MetricProfile>;
const fmt = createMetricFormatter(profiles);
const decode = (v: unknown) => (typeof v === "object" && v !== null && "$" in v ? NaN : v);

test("vectors (shared with Python)", () => {
  const rows = read("metric-vectors.json").rows as { profile: string; input: unknown[]; expected: string }[];
  rows.forEach((r, i) => assert.equal(fmt.format(decode(r.input[0]), r.profile), r.expected, `row ${i}: ${r.profile}(${String(r.input[0])})`));
});
test("profile exposes UI hints", () => {
  assert.equal(fmt.profile("countdown").typeface, "mono");
  assert.equal(fmt.profile("leaderboard_rank").maxFallbackWidth, 12);
});
test("unknown profile is a programmer error (throws)", () => assert.throws(() => fmt.format(1, "nope")));
test("bad configuration fails fast at creation", () => {
  const ok: MetricProfile = { notation: "compact", decimals: 1, typeface: "mono", precisionFloorLocked: false, maxFallbackWidth: null };
  validateProfiles({ ok });
  for (const patch of [{ notation: "fancy" }, { decimals: 11 }, { typeface: "" }, { precisionFloorLocked: "yes" }, { maxFallbackWidth: 0 }]) {
    assert.throws(() => validateProfiles({ bad: { ...ok, ...patch } as unknown as MetricProfile }), JSON.stringify(patch));
  }
});
