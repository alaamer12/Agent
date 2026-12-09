/**
 * conventions/presence.ts : CONVENTION LAYER (names are examples; use what fits your business).
 *
 * The ONLY file that decides what "nothing" means. Imports nothing from this project.
 *   absent : null or undefined.
 *   blank  : absent, OR a string that is only whitespace.
 *   empty  : absent, OR "" / [] / {} (no content). Whitespace-only text is NOT empty, it is blank.
 *   zero is a value. NaN/Infinity are invalid numbers (primitives/number.ts), not absent.
 */

/** True for `null` and `undefined` only. The one deliberate loose equality in the project. */
export const isAbsent = (v: unknown): v is null | undefined => v == null;

/** True for absent, or text that is empty after trimming. */
export const isBlank = (v: unknown): boolean =>
  isAbsent(v) || (typeof v === "string" && v.trim() === "");

/** True for absent, "", [] and {} (own enumerable keys). Whitespace-only text is not empty. */
export const isEmpty = (v: unknown): boolean => {
  if (isAbsent(v)) return true;
  if (typeof v === "string") return v.length === 0;
  if (Array.isArray(v)) return v.length === 0;
  if (typeof v === "object") return Object.keys(v as object).length === 0;
  return false;
};

/** Returns `fallback` when `v` is blank, otherwise `v`. */
export function orDefault<T>(v: T | null | undefined, fallback: T): T {
  return isBlank(v) ? fallback : (v as T);
}
