/**
 * primitives/number.ts : PRIMITIVE. Mechanics of ONE raw kind (numbers); no product opinion.
 * Layer rule: may import conventions only.
 *
 * toNumber(v) returns a finite number, or null.
 *   - numbers: finite -> itself; NaN/Infinity -> null
 *   - strings: trimmed; must match plain DECIMAL syntax (optional sign, ASCII digits, optional
 *     fraction, optional exponent). So "12.5abc", "", "0x10", "1_000", "Infinity", "nan" and
 *     non-ASCII digits are all null. Stricter than Number() on purpose: Number("0x10") is 16 and
 *     Number("") is 0 in JS, while Python's float() accepts "1_000", "nan" and Arabic-Indic digits.
 *     One shared grammar makes every language agree (see golden vectors).
 *   - everything else (null, undefined, boolean, object) -> null
 *   Thousands separators are NOT parsed ("1,234" -> null).
 */
import { isBlank } from "../conventions/presence";

const DECIMAL = /^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/;

export function toNumber(v: unknown): number | null {
  if (typeof v === "number") return Number.isFinite(v) ? v : null;
  if (typeof v === "string" && !isBlank(v)) {
    const t = v.trim();
    if (!DECIMAL.test(t)) return null;
    const n = Number(t);
    return Number.isFinite(n) ? n : null;
  }
  return null;
}

/** Clamp into [min, max]. Non-finite `v` returns `fallback` (default `min`); swapped bounds are fixed. */
export function clamp(v: unknown, min: number, max: number, fallback: number = min): number {
  const n = toNumber(v);
  const lo = Math.min(min, max);
  const hi = Math.max(min, max);
  if (n === null) return fallback;
  return Math.min(hi, Math.max(lo, n));
}
