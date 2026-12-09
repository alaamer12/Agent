/**
 * business/funds/nav.ts : BUSINESS LAYER. An ILLUSTRATIVE example domain ("a numeric value with a freshness
 * rule"): swap NAV for invoices, prices, inventory counts, whatever your business has.
 * The choices below are reasonable defaults chosen to make the example concrete, not requirements.
 *
 * Layer rule: may import any lower layer; nothing below imports this file.
 *
 * Contract used by this example:
 *   - NAV displays with NAV_PLACES decimals.
 *   - NAV is MISSING when absent/invalid/unparseable, or when asOf is not a valid date.
 *   - NAV is STALE when asOf is before the latest expected NAV date. Here "latest expected"
 *     is the most recent weekday (Mon-Fri) in MARKET_TZ relative to injected `now`.
 *     Holidays are NOT modelled; swap `latestExpectedNavDay` for a trading calendar.
 *   - "empty" (for UI) means missing OR stale. A missing NAV is never shown as 0.
 *   - Zero is a legal NAV value (a fund can be worthless); it is not "missing".
 *   - as_of datetimes WITHOUT an offset are read as UTC (the Python implementation does the same;
 *     Date.parse alone would read them as local time, which differs per machine).
 */
import { UNKNOWN } from "../../conventions/placeholder";
import { toNumber } from "../../primitives/number";
import { formatDecimal } from "../../primitives/numberFormat";
import { toEpochMs } from "../../primitives/instant";

export const NAV_PLACES = 4;
export const MARKET_TZ = "America/New_York";

export type NavState =
  | { kind: "missing" }
  | { kind: "stale"; value: number; asOf: string }
  | { kind: "fresh"; value: number; asOf: string };

/** YYYY-MM-DD for an instant in the market timezone. */
function marketDay(d: Date): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: MARKET_TZ, year: "numeric", month: "2-digit", day: "2-digit",
  }).format(d);
}

/** Parse a date-only or ISO string into a market-timezone day string, or null. */
export function toMarketDay(v: unknown): string | null {
  if (typeof v !== "string" || v.trim() === "") return null;
  const s = v.trim();
  // Date-only strings are already a calendar day; do NOT run them through a timezone (off-by-one).
  if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return s;
  const ms = toEpochMs(s);
  return ms === null ? null : marketDay(new Date(ms));
}

/** Most recent weekday (<= today in market tz). Holidays not modelled. */
export function latestExpectedNavDay(now: Date): string {
  const [y, m, d] = marketDay(now).split("-").map(Number);
  const cursor = new Date(Date.UTC(y, m - 1, d));
  while (cursor.getUTCDay() === 0 || cursor.getUTCDay() === 6) {
    cursor.setUTCDate(cursor.getUTCDate() - 1);
  }
  return cursor.toISOString().slice(0, 10);
}

export function navState(nav: unknown, asOf: unknown, now: Date): NavState {
  const value = toNumber(nav);
  const day = toMarketDay(asOf);
  if (value === null || day === null) return { kind: "missing" };
  return day >= latestExpectedNavDay(now)
    ? { kind: "fresh", value, asOf: day }
    : { kind: "stale", value, asOf: day };
}

/** "Empty" = missing or stale. Total and pure (`now` injected). */
export function emptyNav(nav: unknown, asOf: unknown, now: Date): boolean {
  return navState(nav, asOf, now).kind !== "fresh";
}

/** Display text only: never invents a number. Qualifier handled by the caller from navState. */
export function formatNAV(nav: unknown): string {
  return formatDecimal(nav, NAV_PLACES);
}

export { UNKNOWN as NAV_UNKNOWN };
