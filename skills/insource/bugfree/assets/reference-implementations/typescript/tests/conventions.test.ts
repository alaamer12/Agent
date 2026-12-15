/** Conventions layer tests.
 *   run: bunx tsx --test tests/conventions.test.ts
 */
import test from "node:test";
import assert from "node:assert/strict";
import { isAbsent, isBlank, isEmpty, orDefault } from "../conventions/presence";

const table = <I, O>(name: string, fn: (i: I) => O, rows: [I, O][]) =>
  test(name, () => { for (const [i, o] of rows) assert.deepEqual(fn(i), o, `${name}(${String(i)})`); });

table("isAbsent", isAbsent, [[null, true], [undefined, true], ["", false], [0, false], [NaN, false], [false, false]]);
table("isBlank", isBlank, [[null, true], [undefined, true], ["", true], ["  \n\t", true], ["a", false], [0, false], [false, false]]);
table("isEmpty", isEmpty, [[null, true], ["", true], ["  ", false], [[], true], [[0], false], [{}, true], [{ a: 1 }, false], [0, false]]);
test("orDefault", () => {
  assert.equal(orDefault("  ", "x"), "x");
  assert.equal(orDefault(null, "x"), "x");
  assert.equal(orDefault("a", "x"), "a");
});

// ---------- numbers ----------
