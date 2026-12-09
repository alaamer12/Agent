/**
 * business/presentation/ageLabel.ts : BUSINESS LAYER. Product wording and thresholds.
 *
 * "just now", the m/h/d/mo suffixes and the 60s/60m/24h/30d steps are PRODUCT choices that a design
 * or product owner would tune. The mechanics (parsing an instant) live in primitives/instant.ts;
 * this module owns only the labels and where they switch. `now` is injected. Future timestamps
 * (clock skew) clamp to "just now"; invalid input returns the placeholder.
 * Layer rule: may import any lower layer; nothing below imports this module.
 */
import { UNKNOWN } from "../../conventions/placeholder";
import { toEpochMs } from "../../primitives/instant";

export function formatAge(at: unknown, now: unknown): string {
  const t = toEpochMs(at), n = toEpochMs(now);
  if (t === null || n === null) return UNKNOWN;
  const sec = Math.max(0, Math.floor((n - t) / 1000));
  if (sec < 60) return "just now";
  const min = Math.floor(sec / 60);
  if (min < 60) return `${min}m`;
  const hr = Math.floor(min / 60);
  if (hr < 24) return `${hr}h`;
  const day = Math.floor(hr / 24);
  if (day < 30) return `${day}d`;
  return `${Math.floor(day / 30)}mo`;
}
