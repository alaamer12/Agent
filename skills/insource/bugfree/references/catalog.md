# Catalog of micro-decisions

> **Standing note.** Method names are shown JavaScript-flavored for brevity; every language has equivalents (see the equivalence table in `language-notes.md`). Helper names are suggestions. Use the name that fits the business. A hybrid or unlisted decision is always acceptable.

Use this when **writing** (to spot hidden decisions) or **auditing** (to know what a leak looks like). Each entry: the trap, the questions the contract must answer, and a suggested helper. Helper names are suggestions; use the project's vocabulary.

## Contents
1. Presence and emptiness
2. Text
3. Numbers
4. Percent, compact numbers, bytes, durations
5. Money and precision
6. Bounded counts and plurals
7. Dates, times, ages
8. Identifiers, keys, dedup
9. Collections, sorting, equality
10. Parsing and serialization
11. URLs, paths, files
12. Visual micro-ops (CSS/UI)
13. Errors and fallbacks
14. Random, ids, time sources
15. Canonical forms of codes and identifiers
16. Formulas and arithmetic with a rule

---

## 1. Presence and emptiness
- **Trap:** `if (!x)` treats `0`, `""`, `false`, `NaN` as "nothing" together; `x == null` treats only absent.
- **Contract:** which of absent/blank/empty/zero/invalid is "nothing" *for this meaning*?
- **Helpers:** `isAbsent`, `isBlank`, `isEmpty`, `orDefault`. See `convention-contracts.md`.

## 2. Text
- **Normalize for comparison/search** (`trim`, `toLowerCase`, collapse whitespace, Unicode normalization NFC/NFKC, diacritics, letter variants, digit scripts).
  - Questions: collapse internal whitespace? strip diacritics? fold Arabic-Indic digits to ASCII? fold Alef/Ya variants? locale-sensitive casing (Turkish dotless i)? Zero-width characters?
  - Helper: `normalizeText` (for matching) vs `trimText` (for display/storage). Keep **matching** normalization separate from **stored/displayed** text: never overwrite the user's original with the normalized form.
- **Trim for storage:** `trimText` (what counts as whitespace; NBSP; zero-width).
- **Case:** display casing (`titleCase`) vs comparison casing. Different helpers.
- **Truncation:** by code units vs graphemes (emoji, combining marks); where the ellipsis goes; whether to cut at a word boundary. Helper: `truncateText`.
- **Search match:** `contains`, `startsWith`, token match; all run on normalized text from the *same* helper on both sides (needle and haystack).
- **Mismatch traps:** normalizing the needle but not the haystack; normalizing on write in one service and on read in another.

## 3. Numbers
- **Parse:** `parseFloat` (accepts trailing junk), `parseInt` (radix), `Number("")` is `0`, `Number(null)` is `0`. One `toNumber` returning `number | null`.
- **Valid:** `typeof n === "number"` admits `NaN`/`Infinity`; use `Number.isFinite`.
- **Format:** `.toFixed` returns a string, throws on null, rounds with float quirks (`1.005.toFixed(2)` gives `"1.00"`). `toLocaleString` varies by runtime locale. Use shared `Intl.NumberFormat` instances created once with a fixed locale.
- **Rounding mode:** half-up vs half-even vs truncate; and *when* (display only, or before further math).
- **Negative zero:** `-0` formats as `"-0"` in some paths. Normalize.
- **Clamp:** `clamp(v, min, max)` with documented behavior for `NaN` and `min > max`.
- **Missing sentinel:** a single `UNKNOWN` glyph (same dash everywhere, same width).

## 4. Percent, compact numbers, bytes, durations
- **Percent:** is the input a ratio (0..1) or already a percent (0..100)? Decimals? Sign shown? One `formatPercent`, with the input unit in the name or doc.
- **Compact:** `1.2K` vs `1.2k`, rounding at the 999.5 to 1000 boundary (`"1000K"` vs `"1M"`).
- **Bytes:** 1000 vs 1024; `KB` vs `kB` vs `KiB`; decimals; zero.
- **Duration:** `0` seconds shown as `0 ms` or `0.0 s`; units stepping; negative durations.
- **Mismatch trap:** tooltip rounds to 1 decimal, table to 2, so the same value disagrees on one screen.

## 5. Money and precision
- **Display** and **arithmetic** are separate concerns. Display helpers are the easy win; arithmetic is where drift costs real money.
- **Arithmetic:** floating point (`0.1 + 0.2`). Use integer minor units or a decimal type, with named operations (`addMoney`, `multiplyNAV`, `allocate`).
- **Precision is a business rule:** NAV at 4 or 6 decimals, FX at 5, prices at 2. Constants live in the business layer (`NAV_PLACES`).
- **Missing money is never `0`.** A missing NAV shown as `0.00` reads as "worthless".
- **Currency:** symbol vs code, placement, negative style (`-$5` vs `($5)`), non-breaking space.
- **Rounding of totals:** round each line then sum, or sum then round. Decide once.

## 6. Bounded counts and plurals
- **Floor display (`formatFloor(value, more)`):** when a query is capped, `20` lies about an exact total. Append `+` only if the value is known **and** `more === true`; never produce `"—+"`.
- **Plural:** `"1 videos"` passes tests on mock data. Helper `plural(count, word, pluralWord?)`; irregular forms through the optional parameter. Zero ("0 videos" vs "no videos") is a contract.
- **Localization:** languages with multiple plural categories (Arabic has six) need `Intl.PluralRules`, not `n === 1`. If the product is multilingual, the helper takes a locale and category table.

## 7. Dates, times, ages
- **Parse:** `Date.parse(bad)` returns `NaN` (no throw). `new Date("2025-01-01")` is UTC midnight; `new Date("2025-01-01T00:00")` is local. Date-only strings are a classic off-by-one-day bug.
- **Clock skew:** `now - at < 0` when the server is slightly ahead; clamp to 0, never render `"-2m"`.
- **Age labels:** step thresholds (`just now`, `m`, `h`, `d`, `mo`) in one `formatAge(at, now)`.
- **Qualifier phrases:** helpers that feed a sentence ("as of …") return `null` when invalid so the caller drops the whole phrase (`formatClockTime`).
- **"Today":** whose timezone (user, entity, market, server)? Where is the day boundary? `isSameDay(a, b, tz)`.
- **Business days:** weekends, holidays, trading calendars (`isLatestExpectedNav`).
- **DST:** adding 24h is not adding a day.
- **Format:** 12/24-hour, month names, locale, ISO for machines. One `formatTimestamp`.
- **Inject `now`.**

## 8. Identifiers, keys, dedup
- **Trim once, internally.** `"   ".trim()` yields `""`, which becomes a bogus key or an exception downstream.
- **Outcome, not a bogus value:** `dedupKey(candidate)` returns `{ ok: true, key } | { ok: false, reason }`.
- **Case sensitivity of ids:** emails and handles (case-fold), UUIDs (normalize), URLs (see section 11).
- **Surrogate keys:** one function composes them; never `${a}-${b}` inline.
- **Equality of ids:** number vs string (`"42"` vs `42`) at JSON boundaries.

## 9. Collections, sorting, equality
- **Sort:** `localeCompare` options (locale, numeric, sensitivity), stable ties, nulls first or last. One `compareText`/`compareNumber`.
- **Default `.sort()`** compares as strings; `[10, 2, 1].sort()` gives `[1, 10, 2]`.
- **Dedup/unique:** by which key? first or last wins?
- **Equality:** deep vs shallow vs by id; `NaN !== NaN`.
- **Empty collection display:** `0 items`, `none`, or hidden?
- **Join lists:** separators, Oxford comma, `Intl.ListFormat`.

## 10. Parsing and serialization
- **Boolean parse:** `"true"`, `"1"`, `"yes"`, `1`, absent.
- **JSON dates:** string vs epoch; timezone included?
- **Large ids:** numbers above 2^53 lose precision in JS; ids as strings.
- **Query-string arrays and booleans.**
- **Omitted/null/empty on write:** one serializer (see `convention-contracts.md`).

## 11. URLs, paths, files
- **Join:** double or missing slashes; one `joinUrl`.
- **Normalize:** trailing slash, case of host, default ports, fragments, tracking params.
- **Encode:** `encodeURIComponent` per component, not whole URL.
- **Filenames:** sanitization, extension case, max length, reserved names.
- **Paths:** `/` vs `\`.

## 12. Visual micro-ops (CSS/UI)
- **Multi-line truncation** needs four coordinated properties; copying them invites layout differences. One `@mixin truncate-lines($n: 2)`.
- **Single-line ellipsis, visually-hidden text, focus rings, safe-area insets, scroll lock:** each is a mixin/utility with one definition.
- **Placeholders/skeletons:** one component, one dash width.
- **Colors for status** (ok/warn/error): tokens, not hex literals per component.
- **Spacing/radius/elevation:** design tokens.

## 13. Errors and fallbacks
- **User-facing error text:** one `describeError(unknown)` (errors can be strings, objects, `null`).
- **Retry/backoff, timeouts:** named policies, not inline numbers.
- **Fallback value policy:** which fallback is shown (`UNKNOWN`) vs logged.

## 14. Random, ids, time sources
- **Ids:** one `newId()`; do not inline `Math.random().toString(36)`.
- **Time:** `Date.now()` scattered through the code makes tests and parity impossible. Inject or wrap in one provider.
- **Randomness in tests:** seedable.

---

## 15. Canonical forms of codes and identifiers
- **Trap:** a code that crosses stages is produced in different forms: locale `"en"` vs `"EN"` vs `"en-US"` vs `"en_US"`; currency `"usd"` vs `"USD"`; country codes; enum keys; slugs; emails; CSS class names derived from enums. Each stage is "right"; the pipeline disagrees (the DB stores `"EN"`, the cache key is `"en"`, the comparison fails).
- **This applies to constants too.** Lowercasing an enum value to build a class name is still a decision; own it.
- **Contract:** the canonical casing, separators, normalization form, whitespace and locale-invariance (Turkish dotless i) for each kind of code; where it is applied (on write, on read, at the edge); how comparison works.
- **Helpers (names are the project's choice):** a project-canonical `lowercase`, or business-specific `localeCode`, `currencyCode`, `statusClass`, built on it.

## 16. Formulas and arithmetic with a rule
- **Trap:** `a + b` inline looks like nothing, but when it encodes a business step (units, precision, overflow, currency, order of operations) each author may write it differently.
- **Contract:** name the *business step*, not the operator (`calculate_reversed_value`, `add_money`, `multiply_nav`); document units, rounding, overflow.
- **One-time use:** make it a private/local/nested function if the language allows; promote on the second use. Generic `add(a, b)` with no rule is noise; skip it.
- See `when-not-to-wrap.md` section 3.2 for multi-language examples.

---

## Quick scan: "does this line hide a decision?"

JavaScript-flavored smells; see `language-notes.md` for Python/Go/Kotlin/Swift/Ruby/C#/Rust equivalents.

| Smell in a diff | Likely decision |
|---|---|
| `.trim()`, `.toLowerCase()`, `.replace(/\s+/g, ...)` | text normalization |
| `?? "—"`, `|| "-"`, `|| 0` | missing-value policy |
| `parseFloat`, `parseInt`, `Number(...)` on external input | number parsing |
| `.toFixed(n)`, `.toLocaleString()`, `Intl.NumberFormat` inline | rounding/locale |
| `count === 1 ? ... : ...` | plural |
| `Date.now()`, `new Date()`, `Date.parse` | clock, parse, skew |
| `` `${a}-${b}` `` as a key | surrogate key |
| `.sort()` with no comparator, `localeCompare` inline | sorting contract |
| `x === "" \|\| x === null \|\| x === undefined` | presence |
| copy-pasted four-line CSS block | visual micro-op |
