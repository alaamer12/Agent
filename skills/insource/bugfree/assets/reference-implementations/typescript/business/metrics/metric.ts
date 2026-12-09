/**
 * business/metrics/metric.ts : BUSINESS LAYER. Notation profiles: the scenario table's types, its
 * validation, the dispatch and the FALLBACK POLICY.
 *
 * What lives here is policy: which notations a profile may name, what a field means, when an
 * unlocked exact value falls back to compact. The generic renderers (compact, ordinal, timer,
 * signed percent) live in shorthands/notations.ts and know nothing about profiles.
 * Layer rule: may import any lower layer; nothing below imports this file.
 *
 * Names are EXAMPLES. Field reading (confirm with the profile owner):
 *   notation / decimals / typeface (UI hint, unused here) / precisionFloorLocked (never degrade)
 *   / maxFallbackWidth (unlocked exact_grouped text longer than this falls back to compact).
 * Totality is for VALUES (bad value -> placeholder). Bad CONFIGURATION fails fast at creation.
 */
import { UNKNOWN } from "../../conventions/placeholder";
import { toNumber } from "../../primitives/number";
import { formatDecimal } from "../../primitives/numberFormat";
import { formatCompact, formatOrdinal, formatSignedPercent, formatTimer } from "../../shorthands/notations";

export type Notation = "exact_grouped" | "exact_ordinal" | "compact" | "signed_percent" | "timer";
export interface MetricProfile {
  readonly notation: Notation;
  readonly decimals: number;
  readonly typeface: string;
  readonly precisionFloorLocked: boolean;
  readonly maxFallbackWidth: number | null;
}

const NOTATIONS: readonly Notation[] = ["exact_grouped", "exact_ordinal", "compact", "signed_percent", "timer"];

export function validateProfiles(table: Record<string, MetricProfile>): void {
  for (const [key, p] of Object.entries(table)) {
    const bad = (why: string) => { throw new Error(`metric profile "${key}": ${why}`); };
    if (!NOTATIONS.includes(p.notation)) bad(`unknown notation "${p.notation}"`);
    if (!Number.isInteger(p.decimals) || p.decimals < 0 || p.decimals > 10) bad("decimals must be an integer 0..10");
    if (typeof p.typeface !== "string" || p.typeface === "") bad("typeface must be a non-empty string");
    if (typeof p.precisionFloorLocked !== "boolean") bad("precisionFloorLocked must be boolean");
    if (p.maxFallbackWidth !== null && (!Number.isInteger(p.maxFallbackWidth) || p.maxFallbackWidth < 1)) {
      bad("maxFallbackWidth must be null or an integer >= 1");
    }
  }
}

export function renderMetric(value: unknown, p: MetricProfile): string {
  const n = toNumber(value);
  if (n === null) return UNKNOWN;
  switch (p.notation) {
    case "exact_ordinal": return formatOrdinal(n);
    case "compact": return formatCompact(n, p.decimals);
    case "signed_percent": return formatSignedPercent(n, p.decimals);
    case "timer": return formatTimer(n);
    case "exact_grouped": {
      const exact = formatDecimal(n, p.decimals);
      const w = p.maxFallbackWidth;
      // fallback POLICY: only an unlocked value with a width limit may degrade to compact
      return !p.precisionFloorLocked && w !== null && exact.length > w ? formatCompact(n, p.decimals) : exact;
    }
  }
}

export function createMetricFormatter<K extends string>(table: Record<K, MetricProfile>) {
  validateProfiles(table);
  const get = (key: K): MetricProfile => {
    const p = table[key];
    if (!p) throw new Error(`unknown metric profile "${String(key)}"`); // programmer error, not data
    return p;
  };
  return {
    format: (value: unknown, key: K): string => renderMetric(value, get(key)),
    profile: (key: K): Readonly<MetricProfile> => get(key), // for the UI layer (typeface, slot width)
  };
}
