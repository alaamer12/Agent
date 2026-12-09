# Example 4: Audit report (format to follow)

> **Illustrative sample:** the file names, counts and findings below are invented to show the report *format* (mixed-language repo). Never present them as findings about a real repo.

Produced by following `references/guard-script-spec.md` (guarded set mined from the owner folders `ui/present` and `computations`, ratified with the owner), then triaged by hand.

---

## Bugfree audit: `apps/admin`

**Scope:** `apps/admin/src`, 212 files. **Not checked:** `packages/*`, generated code, dynamic access (`obj[method]()`), other repos.
**Raw hits:** 41. **After triage:** 6 leaks, 2 divergent twins, 1 missing helper, 29 legit, 3 inside owners.

### Priority 1: Divergent twins (bug candidates)

**D1. Search text normalization** (decision: how to normalize text for matching)

| Where | What it does |
|---|---|
| `features/topics/hooks/useTopicsScreen.ts:17` | `trim().toLowerCase()` |
| `features/review/views/ReviewView.vue:121` | `toLowerCase()` only (no trim) |

- Concrete failure: `"abc "` matches in Topics, not in Review. Arabic with diacritics matches in neither, but matches in mobile.
- Proposed: both call `normalizeText` / `textIncludes` (exists in `packages/domain`). Contract C-004.
- Behavior change: Review search becomes more permissive (trailing space, diacritics). Flag to QA.

**D2. Missing-value display** (decision: what a missing number shows)

| Where | What it does |
|---|---|
| `features/funds/FundRow.vue:44` | `fund.nav ?? "0.00"` |
| `features/funds/FundCard.vue:19` | `formatNAV(fund.nav)` (shows `—`) |

- Concrete failure: same fund shows `0.00` in the table and `—` in the card. `0.00` reads as "worthless".
- Proposed: both call `formatNAV`. **High priority (money path).**

### Priority 2: Leaks

| # | Location | Code | Replace with |
|---|---|---|---|
| L1 | `queue/QueueBadge.vue:9` | `` `${n} videos` `` | `plural(n, "video")` |
| L2 | `reports/Totals.vue:31` | `parseFloat(x).toFixed(2)` | `formatDecimal(x, 2)` |
| L3 | `app/useShell.ts:58` | `total` + `"+"` | `formatFloor(total, truncated)` |
| ... | | | |

### Priority 3: Missing helper

**M1. Age label** appears in 4 places with 3 thresholds. Propose `formatAge(at, now)` (contract: clamp skew, step through m/h/d/mo).

### Legit (examples, no action)

- `queue/useQueue.ts:70` `items.length`.
- `ui/Tag.vue:12` `kind.toLowerCase()` builds a CSS class from an enum: **not** legit. It is a canonical-form decision (route through the project's lowercase helper so a stage can never see `"OK"` where another saw `"ok"`).

### Recommended order

1. D2 (money), 2. D1 (search), 3. M1 + L1-L3 in one PR, 4. turn on lint rules in `warn`, 5. ratchet with `--max-hits 20`.

### Open questions for the owner

- Is Friday's NAV stale on Saturday? (affects `emptyNav`)
- Should `0` NAV ever render as `—`?
