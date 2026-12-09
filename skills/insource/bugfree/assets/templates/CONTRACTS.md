# Bugfree contract registry

> **The names below are examples. The name is what fits the business, not what the skill says.** Rename every function, file and layer to your project's vocabulary; keep the *questions* and the *decisions*.

One entry per convention. A teammate should find the answer here without reading source.
Keep entries short. Update in the **same PR** that changes a helper.

**Index: "which helper do I use?"** (one file per layer; a file never mixes layers)

| I want to… | Use | Layer | File |
|---|---|---|---|
| know if a value is missing | `isAbsent` | convention | `conventions/presence.ts` |
| show "no value" | `UNKNOWN` | convention | `conventions/placeholder.ts` |
| know if text has no content | `isBlank` | convention | `conventions/presence.ts` |
| parse a number from unknown input | `toNumber` | primitive | `primitives/number.ts` |
| compare/search text | `normalizeText` / `textIncludes` | primitive / shorthand | `primitives/text.ts` / `shorthands/textMatch.ts` |
| show a number | `formatNumber` / `formatDecimal` | primitive | `primitives/numberFormat.ts` |
| show a capped count | `formatFloor` | shorthand | `shorthands/numberLabels.ts` |
| show "N things" | `plural` | shorthand | `shorthands/numberLabels.ts` |
| show "3 minutes ago" | `formatAge` | business (product wording) | `business/presentation/ageLabel.ts` |
| show a fund NAV | `formatNAV` | business | `business/funds/nav.ts` |
| show a metric by scenario | `metric.format(v, "<scenario>")` | business engine + profile table | `metric-profiles.json` |
| form a locale/currency/status code | `localeCode` / `lowercase` | primitive + business | `primitives/text.ts` / `business/...` |

---

## Entry template

### C-000: <Short question the contract answers>
- **Decision:** <the answer, one or two sentences>
- **Owner:** `<function>` in `<path>`
- **Example:** `<input>` → `<output>`
- **Not handled / out of scope:** <what it deliberately does not do>
- **Decided by / date:** <person or role, YYYY-MM-DD>
- **Parity:** <golden vectors? platforms that implement it?>

---

## Starter entries (edit to match the project; DELETE the ones that are not true here)

### C-001: What does "nothing" mean?
- **Decision:** *absent* = `null`/`undefined`. *blank* = absent or whitespace-only text. *empty* = absent, `""`, `[]`, `{}`. `0`, `false` are values. `NaN`/`Infinity` are invalid numbers, not absent.
- **Owner:** `isAbsent`, `isBlank`, `isEmpty` in `presence.ts`
- **Example:** `isBlank("  ")` → `true`; `isBlank(0)` → `false`

### C-002: Omitted vs `null` vs `""` on the wire
- **Decision:** *(PROJECT MUST DECIDE)* e.g. omitted = unchanged, `null` = clear, `""` = set empty string. Reads always return `null` for unset, never omit.
- **Owner:** request parser / response serializer in `<path>`
- **Not handled:** legacy endpoint `/v1/...` still treats `""` as `null`.

### C-003: What text is shown for unknown values?
- **Decision:** `UNKNOWN` = `"—"` (em dash), always. Never `0`, blank, or `-`.
- **Owner:** `UNKNOWN` in `conventions/placeholder.ts`

### C-004: How is text normalized for matching?
- **Decision:** NFC, trim, lowercase, collapse whitespace, remove zero-width chars and tatweel, strip Arabic diacritics, fold Alef variants and Alef Maqsura, fold Arabic-Indic digits. Ta Marbuta is **not** folded.
- **Owner:** `normalizeText` in `text.ts`. Applied to **both** sides of a match. Never stored over the original.
- **Parity:** golden vectors `normalizeText`.

### C-005: How are numbers parsed?
- **Decision:** strict `Number()`; blank → `null`; trailing junk → `null`; no thousands separators.
- **Owner:** `toNumber` in `number.ts`

### C-006: How is a capped count shown?
- **Decision:** `N+` only if value known **and** truncated; unknown shows `UNKNOWN` without `+`.
- **Owner:** `formatFloor`

### C-007: What is "today" for time-sensitive business states?
- **Decision:** *(PROJECT MUST DECIDE)* entity/market timezone vs user timezone; weekends; holidays; clock injected.
- **Owner:** `latestExpectedNavDay` in `business/funds/nav.ts`

### C-008: When is NAV "empty"?
- **Decision:** missing, or not updated for the latest expected NAV day. Zero is a legal value.
- **Owner:** `emptyNav`, `navState`

### C-009: Which scenarios exist for metric display, and what do the profile fields mean?
- **Decision:** *(PROJECT MUST DECIDE)* the table is the registry; each profile key is a business meaning. Contracts: rounding mode, sign of zero, compact boundary, timer floor/ceil, ordinal language, percent input unit, minus glyph.
- **Owner:** `metric-profiles.json` + the engine
- **Parity:** `metric-vectors.json` for every consumer

### C-010: What is the canonical form of codes that cross stages (locale, currency, status)?
- **Decision:** *(PROJECT MUST DECIDE)* e.g. lowercase, "-" separator, trimmed; applied on write, read and comparison; locale-invariant.
- **Owner:** `localeCode` / `lowercase`
