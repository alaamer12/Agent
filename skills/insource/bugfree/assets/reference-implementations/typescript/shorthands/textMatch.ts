/**
 * shorthands/textMatch.ts : SHORTHAND. Matching rule built from the text primitive.
 * Needle and haystack ALWAYS go through the same normalization. A blank needle matches everything.
 * Layer rule: may import conventions and primitives only.
 */
import { normalizeText } from "../primitives/text";

export function textIncludes(haystack: unknown, needle: unknown): boolean {
  const n = normalizeText(needle);
  return n === "" ? true : normalizeText(haystack).includes(n);
}
