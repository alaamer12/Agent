# Example 7: From function-per-scenario to notation profiles

> Names (`leaderboard_rank`, `exact_grouped`, field names) are examples; the table comes from the skill author's project. Reference implementations: `assets/reference-implementations/`.

## Before: "bugfree functions hell"

```typescript
formatRank(n); formatXp(n); formatAxisTick(n); formatSummaryCard(n);
formatDelta(r); formatSkillScore(n); formatCountdown(s); formatNAV(n);
// eight helpers, eight sets of tests, eight copies of "what is unknown?", "how do we round?"
```

Each is individually "bugfree", yet the helper layer sprawls and the rules start to differ between them again (one rounds half-even, one prints `-0.0%`, one forgets the placeholder).

## After: one engine, one table, a key at the call site

```json
{
  "leaderboard_rank":  { "notation": "exact_ordinal",  "decimals": 0, "typeface": "mono", "precisionFloorLocked": true,  "maxFallbackWidth": 12 },
  "xp_counter":        { "notation": "exact_grouped",  "decimals": 0, "typeface": "mono", "precisionFloorLocked": false, "maxFallbackWidth": 16 },
  "dashboard_summary": { "notation": "compact",        "decimals": 1, "typeface": "mono", "precisionFloorLocked": false, "maxFallbackWidth": 16 },
  "percentage_change": { "notation": "signed_percent", "decimals": 1, "typeface": "mono", "precisionFloorLocked": false, "maxFallbackWidth": 12 },
  "countdown":         { "notation": "timer",          "decimals": 0, "typeface": "mono", "precisionFloorLocked": true,  "maxFallbackWidth": 8 }
}
```
```typescript
// TypeScript: validate once at startup, then pass only the scenario key
const metric = createMetricFormatter(profiles);
metric.format(1_250_000, "dashboard_summary");   // "1.3M"
metric.format(0.052, "percentage_change");        // "+5.2%"
metric.format(3725, "countdown");                 // "1:02:05"
metric.format(1001, "leaderboard_rank");          // "1,001st"
metric.profile("countdown").typeface;             // "mono" (presentation hint for the UI)
```
```python
# Python: same JSON file, same vectors
metric = MetricFormatter(load_profiles(Path("metric-profiles.json")))
metric.format(12345678.9, "skill_score")          # "12.3M": exact text too wide and unlocked -> compact
metric.format(None, "xp_counter")                 # "—"
```
```go
// Go: typed keys, the same JSON loaded at startup, one switch over the notation
type Profile string
const (LeaderboardRank Profile = "leaderboard_rank"; Countdown Profile = "countdown")
func (m *Metric) Format(v any, p Profile) string { /* validate at load; render by notation */ }
```
```kotlin
// Kotlin: an enum keeps keys typed; `when` dispatches on the notation
enum class Profile(val key: String) { LeaderboardRank("leaderboard_rank"), Countdown("countdown") }
```

## Where the pieces live

The generic renderers (compact, ordinal, timer, signed percent) are **shorthands** and know nothing about profiles. The profile table's validation, the dispatch and the fallback policy are **business**. Two files, two layers (`references/layers.md` section 3).

## What changed

- Adding "a new scenario" = adding a row; no new function or test file.
- Changing how ranks display = a one-row diff a product owner can review.
- Call sites cannot pass raw options, so they cannot drift (`references/notation-profiles.md`, section 5).
- The table is **data**, so web, mobile and backend read one file; `metric-vectors.json` (66 rows, hand-derived) proves each engine agrees.
- Misconfiguration fails at startup (validated table), not on a user's screen.

## Contracts this exposes (write them down)

Rounding mode (half away from zero), sign of zero (`0.0%`, never `-0.0%`), compact boundary (`999,950` → `1M`, never `1000K`), timer floor vs ceil, ordinals English-only, percent input is a ratio.

## Hybrid is fine

`formatNAV = v => metric.format(v, "fund_nav")` keeps a business-readable name over a profile. Keep a dedicated function only where the logic is structurally different (for example NAV's stale qualifier, which depends on a date, not just a number).
