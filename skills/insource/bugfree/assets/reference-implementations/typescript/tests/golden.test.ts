/**
 * golden.test.ts : runs the language-neutral vectors against the TypeScript helpers.
 * Other platforms (Swift/Kotlin/Python) write a ~30-line runner that loads the SAME JSON.
 *   run: bunx tsx --test tests/golden.test.ts
 */
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { normalizeText } from "../primitives/text";
import { toNumber } from "../primitives/number";
import { formatNumber, formatDecimal } from "../primitives/numberFormat";
import { formatPercent, formatFloor, plural } from "../shorthands/numberLabels";

type Tag = { $: "undefined" | "nan" | "infinity" | "-infinity" | "-0" };
const isTag = (v: unknown): v is Tag => typeof v === "object" && v !== null && "$" in v;
const decode = (v: unknown): unknown => {
  if (!isTag(v)) return v;
  switch (v.$) {
    case "undefined": return undefined;
    case "nan": return NaN;
    case "infinity": return Infinity;
    case "-infinity": return -Infinity;
    case "-0": return -0;
  }
};

const impl: Record<string, (...a: any[]) => unknown> = {
  normalizeText, toNumber, formatNumber, formatDecimal, formatPercent, formatFloor, plural,
};

const path = new URL("../../../fixtures/golden-vectors.json", import.meta.url);
const vectors = JSON.parse(readFileSync(path, "utf8")) as {
  helpers: Record<string, { input: unknown[]; expected: unknown }[]>;
};

for (const [name, rows] of Object.entries(vectors.helpers)) {
  test(`golden: ${name}`, () => {
    assert.ok(impl[name], `no implementation registered for ${name}`);
    rows.forEach((row, i) => {
      assert.deepEqual(impl[name](...row.input.map(decode)), decode(row.expected), `${name}[${i}]`);
    });
  });
}
