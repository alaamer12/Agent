/**
 * primitives/numberFormat.ts : PRIMITIVE. Turns ONE raw kind (numbers) into text.
 * Only rounding and grouping: no product wording, units or thresholds.
 * Layer rule: may import conventions and other primitives only.
 *
 * Rounding contract (Intl "halfExpand"): a decimal half rounds AWAY from zero, computed on the
 * shortest decimal representation (1.005 -> "1.01"; toFixed(2) gives "1.00"). A value that rounds
 * to zero prints WITHOUT a sign ("0.00", never "-0.00"). Locale is fixed here, in one place.
 */
import { UNKNOWN } from "../conventions/placeholder";
import { toNumber } from "./number";

const LOCALE = "en";
const thousands = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 0 });
const decimalCache = new Map<number, Intl.NumberFormat>();
function decimal(places: number): Intl.NumberFormat {
  let f = decimalCache.get(places);
  if (!f) {
    f = new Intl.NumberFormat(LOCALE, { minimumFractionDigits: places, maximumFractionDigits: places });
    decimalCache.set(places, f);
  }
  return f;
}

/** Strip the sign from a result that rounded to zero ("-0", "-0.00" -> "0", "0.00"). */
const unsignZero = (s: string): string => s.replace(/^-(?=0(?:\.0+)?$)/, "");

/** Whole number with thousands separators; the placeholder for absent/invalid. */
export function formatNumber(v: unknown): string {
  const n = toNumber(v);
  return n === null ? UNKNOWN : unsignZero(thousands.format(n));
}

/** Fixed decimals (0..10) with thousands separators; the placeholder for absent/invalid. */
export function formatDecimal(v: unknown, places: number): string {
  const n = toNumber(v);
  if (n === null) return UNKNOWN;
  const p = Number.isInteger(places) ? Math.min(10, Math.max(0, places)) : 0;
  return unsignZero(decimal(p).format(n));
}
