/**
 * shorthands/dedupKey.ts : SHORTHAND with a discriminated-union result (extension to the doctrine).
 * Trims ONCE, internally, and returns an outcome instead of a bogus value.
 * Layer rule: may import conventions and primitives only.
 */
import { isBlank } from "../conventions/presence";
import { normalizeText } from "../primitives/text";

export type DedupKeyOutcome =
  | { ok: true; key: string }
  | { ok: false; reason: "empty" | "no-identity"; candidate: string };

export function dedupKey(candidate: unknown): DedupKeyOutcome {
  const raw = typeof candidate === "string" ? candidate : "";
  if (isBlank(raw)) return { ok: false, reason: "empty", candidate: raw };
  const key = normalizeText(raw);
  if (!/[\p{L}\p{N}]/u.test(key)) return { ok: false, reason: "no-identity", candidate: raw };
  return { ok: true, key };
}
