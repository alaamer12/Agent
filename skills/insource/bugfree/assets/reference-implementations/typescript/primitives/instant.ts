/**
 * primitives/instant.ts : PRIMITIVE. Mechanics of ONE raw kind (points in time).
 * Layer rule: may import conventions and other primitives only.
 *
 * toEpochMs: ISO-8601 string, Date or epoch-milliseconds number -> epoch ms, or null.
 *   An ISO datetime WITHOUT an offset is read as UTC (never machine-local time), in every language:
 *   plain Date.parse would read it as local time, which differs per machine.
 * formatClockTime: "HH:MM" in UTC, or null (not the placeholder) so a caller can DROP a whole
 *   "as of ..." phrase instead of rendering "as of —".
 */
import { toNumber } from "./number";

export function toEpochMs(v: unknown): number | null {
  if (v instanceof Date) return Number.isFinite(v.getTime()) ? v.getTime() : null;
  if (typeof v === "string") {
    const s = v.trim();
    const hasOffset = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(s);
    const t = Date.parse(hasOffset || !s.includes("T") ? s : `${s}Z`);
    return Number.isFinite(t) ? t : null;
  }
  return toNumber(v);
}

export function formatClockTime(at: unknown): string | null {
  const t = toEpochMs(at);
  if (t === null) return null;
  const d = new Date(t);
  return `${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")}`;
}
