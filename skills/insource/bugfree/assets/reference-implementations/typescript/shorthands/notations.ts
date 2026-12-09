/**
 * shorthands/notations.ts : SHORTHAND. Generic number notations (compact, ordinal, timer, signed
 * percent). Reusable by ANY product; knows nothing about profiles, scenarios or fallback policy
 * (those are BUSINESS decisions, see business/metrics/metric.ts).
 * Layer rule: may import conventions and primitives only.
 *
 * Contracts: compact rolls over at the unit boundary (999,950 at 1 decimal is "1M", never "1000K");
 * timer floors fractional seconds and clamps negatives to 0; ordinals are English; signed percent
 * takes a RATIO and never prints a sign on a value that rounds to zero.
 */
import { UNKNOWN } from "../conventions/placeholder";
import { formatDecimal } from "../primitives/numberFormat";

const UNITS = ["", "K", "M", "B", "T"];
const plain = (x: number, places: number): string =>
  new Intl.NumberFormat("en", { useGrouping: false, minimumFractionDigits: places, maximumFractionDigits: places }).format(x);
const trimZeros = (s: string): string => (s.includes(".") ? s.replace(/0+$/, "").replace(/\.$/, "") : s);

export function formatCompact(n: number, decimals: number): string {
  const abs = Math.abs(n);
  let k = 0;
  while (k < 4 && abs >= 1000 ** (k + 1)) k++;
  let r = Number(plain(abs / 1000 ** k, decimals));
  if (r >= 1000 && k < 4) { k++; r = Number(plain(abs / 1000 ** k, decimals)); }
  const body = k === 4 ? formatDecimal(r, decimals) : plain(r, decimals);
  return `${n < 0 && r !== 0 ? "-" : ""}${trimZeros(body)}${UNITS[k]}`;
}

export function formatOrdinal(n: number): string {
  if (!Number.isInteger(n) || n < 1) return UNKNOWN;
  const last2 = n % 100, last1 = n % 10;
  const suffix = last2 >= 11 && last2 <= 13 ? "th" : last1 === 1 ? "st" : last1 === 2 ? "nd" : last1 === 3 ? "rd" : "th";
  return `${formatDecimal(n, 0)}${suffix}`;
}

/** Whole seconds (floored; negative -> 0) as m:ss or h:mm:ss. */
export function formatTimer(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
  const mm = String(m).padStart(2, "0"), ss = String(r).padStart(2, "0");
  return h > 0 ? `${h}:${mm}:${ss}` : `${m}:${ss}`;
}

export function formatSignedPercent(ratio: number, decimals: number): string {
  const s = formatDecimal(ratio * 100, decimals); // unsigned if it rounds to zero
  if (s.startsWith("-") || /^0(?:\.0+)?$/.test(s)) return `${s}%`;
  return `+${s}%`;
}
