# Notation profiles: configuration instead of function-per-scenario

> **Standing note.** Every name here (`notation`, `leaderboard_rank`, `exact_grouped`, the field names) is an example. Name profiles and fields for **your** business. The table below is the skill author's own project; treat it as a shape to reason from, not a schema to copy. A hybrid or unlisted design is always acceptable.

## Contents
1. The problem: helper-function hell
2. The idea
3. The author's table
4. Anatomy and the engine
5. How this differs from "option bags"
6. Where it sits in the layers
7. Design rules
8. Contracts the engine must write down
9. When to use it (a spectrum)
10. Anti-patterns
11. Reference implementation and parity
12. Questions to ask the user

## 1. The problem: helper-function hell

Layering gives you `formatNumber` → `formatDecimal` → `formatNAV`. Then the product grows: ranks, XP counters, chart axes, dashboard cards, percentage changes, countdowns, scores. If every scenario becomes its own function, the helper layer explodes (`formatRank`, `formatXp`, `formatAxis`, `formatSummary`, `formatDelta`, `formatScore`, `formatCountdown`, ...), each with its own tests, near-duplicate edge cases, and a new place to forget a rule. Bugfree then creates the very sprawl it was meant to prevent.

## 2. The idea

**Few functions per business feature, and a table of named scenarios that configure them.**

- One **engine** (one function, or a few) that knows *how* to render numbers in a handful of **notations**.
- A **profile table**: one row per business scenario, stating the notation and its parameters.
- **Call sites state the scenario**, never the recipe: `format(value, "leaderboard_rank")`.

Adding a scenario is adding a row of data, reviewable by product or design, with no new function. Changing how rank displays is a one-row diff that updates every screen.

## 3. The author's table

```json
{
  "leaderboard_rank":  { "notation": "exact_ordinal",  "decimals": 0, "typeface": "mono", "precisionFloorLocked": true,  "maxFallbackWidth": 12 },
  "xp_counter":        { "notation": "exact_grouped",  "decimals": 0, "typeface": "mono", "precisionFloorLocked": false, "maxFallbackWidth": 16 },
  "dashboard_summary": { "notation": "compact",        "decimals": 1, "typeface": "mono", "precisionFloorLocked": false, "maxFallbackWidth": 16 },
  "chart_axis":        { "notation": "compact",        "decimals": 0, "typeface": "mono", "precisionFloorLocked": false, "maxFallbackWidth": 12 },
  "percentage_change": { "notation": "signed_percent", "decimals": 1, "typeface": "mono", "precisionFloorLocked": false, "maxFallbackWidth": 12 },
  "skill_score":       { "notation": "exact_grouped",  "decimals": 1, "typeface": "mono", "precisionFloorLocked": false, "maxFallbackWidth": 10 },
  "countdown":         { "notation": "timer",          "decimals": 0, "typeface": "mono", "precisionFloorLocked": true,  "maxFallbackWidth": 8 }
}
```
(The shipped `assets/fixtures/metric-profiles.json` adds one more row, `fund_nav`, for the funds example.)

Notice that the keys name **business meanings**, not appearances.

## 4. Anatomy and the engine

**My reading of the fields; confirm each with the owner, and correct me:**

| Field | Reading |
|---|---|
| `notation` | which rendering strategy the engine runs (the strategy set is closed *inside the engine*) |
| `decimals` | fraction digits (ignored by notations where it has no meaning, e.g. ordinal, timer) |
| `typeface` | a **presentation hint** for the UI; the text engine does not use it. Exposing it beside the text keeps text and styling in one source |
| `precisionFloorLocked` | `true` = the engine never degrades precision or notation to fit; `false` = it may fall back |
| `maxFallbackWidth` | for an unlocked exact value whose text is longer than N characters, fall back to a shorter notation (e.g. exact → compact); `null` = never fall back; when locked, a slot-width hint for the UI |

The engine is a dispatch over notations:

```text
render(value, profile):
    n = toNumber(value)               -> not usable?  return UNKNOWN
    switch profile.notation:
        exact_grouped:  text = grouped(n, decimals)
                        if unlocked and width limit exceeded: text = compact(n, decimals)
        exact_ordinal:  ordinal(n)              (UNKNOWN unless integer >= 1)
        compact:        K/M/B/T with boundary bump (999,950 -> "1M", never "1000K")
        signed_percent: sign shown for non-zero; input is a RATIO
        timer:          m:ss or h:mm:ss; negative -> 0:00
```

## 5. How this differs from "option bags"

A common anti-pattern is one helper with a flag per caller (`format(v, {compact, nav, round})`). Profiles are **not** that:

| Option bag (anti-pattern) | Notation profile (this idea) |
|---|---|
| each **call site** chooses options | each **business scenario** has options, defined once |
| options are scattered; two screens pick different ones | options live in one table; screens pass a key |
| meaning is in the caller's head | meaning is in the key (`leaderboard_rank`) |
| drift by construction | drift only by editing the table, visibly |

The test: **can a call site pass raw options?** If yes, it is an option bag. If it can pass only a scenario key, it is a profile.

## 6. Where it sits in the layers

The profile table, its validation, the dispatch and the **fallback policy** belong to the **business layer** (they decide which scenarios exist and when precision may degrade). The **generic renderers** they call (compact, ordinal, timer, signed percent) are **shorthands** that know nothing about profiles, built on primitives (`toNumber`, `formatDecimal`). Do not put both in one file: the engine file would then mix layers (`layers.md` section 3). Dependencies still point downward. A hybrid is natural: keep a thin named function where the name reads better (`formatNAV = (v) => metric.format(v, "fund_nav")`).

## 7. Design rules

1. **Key by business meaning**, not by look (`leaderboard_rank`, not `ordinal_mono_12`).
2. **Call sites pass the key only.** Never let them spread-and-override fields. If one needs different behavior, that is a new profile (a new business meaning) or a new notation.
3. **Type the keys** so a typo fails to compile: `[a string-literal union]`, `[an enum]`, `[typed constants]`, `[a sealed class]`.
4. **Fail fast on configuration, be total on values.** Validate the whole table once at startup and throw there. At render time, bad *values* return the placeholder; an unknown *key* is a programmer error.
5. **Keep the table as data**, not as code with expressions. If a row needs a condition, you need a new notation in the engine, not a clever row.
6. **Share the table** across consumers as one data file (JSON) when more than one codebase or language renders it. Each engine reads the same file; golden vectors per profile prove parity.
7. **Expose the profile** to the UI (`profile(key)`) for presentation hints, instead of repeating them in components.

## 8. Contracts the engine must write down

Each is a micro-decision that will otherwise drift between the two engines or two developers (the shipped implementation chose the value in parentheses; ask the owner):

- rounding mode (half away from zero, on the shortest decimal representation)
- sign of a value that rounds to zero (unsigned: `0.0%`, never `-0.0%`)
- compact boundary behavior (bump to the next unit when rounding reaches 1000)
- timer rounding of fractional seconds (floor; a countdown might prefer ceil)
- ordinals are language-specific (English only here)
- percent input unit (ratio, not percentage points)
- minus sign glyph (ASCII hyphen-minus; typographic U+2212 is a product choice)
- fallback rule and which notations it applies to

Record them in `CONTRACTS.md`.

## 9. When to use it (a spectrum)

Example options along the spectrum: `[one dedicated business function]` when a single scenario has unique logic (`formatNAV` for a rule like "stale shows a qualifier"); `[one engine + profile table]` when three or more scenarios share a rendering engine and differ only by parameters; `[a hybrid]` where most scenarios are profiles and a few structurally different ones keep their own functions. Pick by counting how many scenarios would otherwise duplicate logic.

## 10. Anti-patterns

- **A profile per component** (`header_title_xp`, `sidebar_xp`): profiles name business meanings, not UI spots.
- **Profile fields that quietly switch code paths** nobody documented.
- **Overrides at the call site** (`{...profile, decimals: 3}`): reintroduces the option bag.
- **A table that grows into a language** (expressions, conditionals, templates in strings).
- **Validating lazily**, so a typo in the table crashes one screen in production.
- **Two copies of the table** per platform instead of one shared file.

## 11. Reference implementation and parity

`assets/reference-implementations/typescript/business/metrics/metric.ts` and `.../python/bugfree_ref/business/metrics/metric.py` implement the profile layer (the generic renderers are in `shorthands/notations.*`); both load the same `assets/fixtures/metric-profiles.json` and pass the same `assets/fixtures/metric-vectors.json` (66 rows, derived by hand from the contract rather than generated by either implementation). Caveat: the TypeScript engine scales by floating-point division and the Python one by exact decimal arithmetic. They agree on every vector; a new divergence would be caught by adding a vector for it.

Example (TypeScript):
```typescript
const metric = createMetricFormatter(profiles);       // validates the table once, at startup
metric.format(1_250_000, "dashboard_summary");        // "1.3M"
metric.format(0.052, "percentage_change");            // "+5.2%"
metric.format(3725, "countdown");                     // "1:02:05"
metric.format(null, "xp_counter");                    // "—"
```
Example (Python):
```python
metric = MetricFormatter(load_profiles(Path("metric-profiles.json")))
metric.format(12345678.9, "skill_score")              # "12.3M"  (exact text too wide, unlocked -> compact)
metric.format(1001, "leaderboard_rank")               # "1,001st" (locked: never degrades)
```
Other languages: a typed enum for keys in Go (`type Profile string` constants) or Kotlin (`enum class Profile`), the table loaded from the shared JSON, one `render` function with a `when`/`switch` over the notation.

## 12. Questions to ask the user

- Which scenarios exist today, and which are likely next? (three or more sharing an engine is the signal)
- What do the lock and width fields mean in your project? (my reading may differ)
- Who owns the table (engineering, product, design) and how is a change reviewed?
- Is the table shared across codebases or languages? (then one JSON file plus vectors)
- What is the policy for each contract in section 8?
