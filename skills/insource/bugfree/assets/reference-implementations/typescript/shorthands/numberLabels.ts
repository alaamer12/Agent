/**
 * shorthands/numberLabels.ts : SHORTHAND. Composes primitives into a reusable rule that is
 * independent of any product or domain. No thresholds or wording a product team would tune.
 * Layer rule: may import conventions and primitives only.
 */
import { UNKNOWN } from "../conventions/placeholder";
import { toNumber } from "../primitives/number";
import { formatDecimal, formatNumber } from "../primitives/numberFormat";

/** Input is a RATIO (0.256 -> "25.6%"). Up to 1 decimal, trailing zeros trimmed. */
export function formatPercent(ratio: unknown): string {
  const n = toNumber(ratio);
  if (n === null) return UNKNOWN;
  const s = formatDecimal(n * 100, 1);
  return `${s.includes(".") ? s.replace(/0+$/, "").replace(/\.$/, "") : s}%`;
}

/** "20+" only when the value is known AND the scan was truncated. Never "—+". */
export function formatFloor(value: unknown, more: boolean): string {
  const n = formatNumber(value);
  return n === UNKNOWN || more !== true ? n : `${n}+`;
}

/** "1 video" / "2 videos". Irregulars via `pluralWord`. Non-finite counts render the placeholder. */
export function plural(count: unknown, word: string, pluralWord?: string): string {
  const many = pluralWord ?? `${word}s`;
  const n = toNumber(count);
  if (n === null) return `${UNKNOWN} ${many}`;
  return `${formatNumber(n)} ${n === 1 ? word : many}`;
}
