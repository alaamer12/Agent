# Mode: `degrade` — Wire Graceful Degradation & Adaptive Labels in Consumers

Use this mode when updating a UI screen, chart, table, filter, export, or API endpoint to respect `fc` capability verdicts and adaptive terminology.

> **Standing note (`polyglot`):** Choices in `[brackets]` (e.g., `[hide section]` vs. `[show muted banner]`) are illustrative UX options; preserve the product's existing design system and user intent.

---

## Workflow

### Step 1 — Replace Ad-Hoc Checks with Evaluator Calls
Locate the target consumer surface and replace every provider check, null-guess, or fallback zero with a call to the central capability evaluator:
- Pass the **active scope** (`selectedSourceIds` — size `1` for single-source or `N > 1` for comparison) and the **capability paths** the surface consumes.

### Step 2 — Handle All Three Coverage States Explicitly

| Coverage | Recommended Consumer Behavior | Must Never Happen |
|---|---|---|
| **`Full`** | Render normally using standard layout and metrics. | Speculative warning clutter when everything is healthy. |
| **`Partial`** | Example options: `[exclude missing sources from affected series + render inline caveat badge naming MissingSources and reasons]`, `[dim/disable unsupported sub-columns]`, `[switch chart from exact metric to coarser shared metric]`. | Averaging missing sources as `0`; silently omitting a source without telling the user the comparison scope narrowed. |
| **`Unavailable`** | Example options: `[suppress chart/card and render honest empty/reason state]`, `[404/feature-not-supported API contract when queried explicitly]`, `[disable incompatible filter facet]`. | Crashing at render/query time; showing fake empty data as "no activity found." |

### Step 3 — Wire Adaptive Terminology (Native vs. Neutral)
Pass the active `selectedSourceIds` and resolved `LanguageTag` into `LexiconResolver`:
- **`selectedSourceIds.Count == 1`**: render the provider's **native domain vocabulary** (both singular and plural forms matched to cardinality).
- **`selectedSourceIds.Count > 1` (or `0` / global)**: render **neutral canonical vocabulary** so no single provider's jargon dominates multi-provider comparisons.
- **Locale-aware fallback**: resolve UI/field/section labels through an OCP language dictionary rather than hardcoded literal strings ([references/terminology-and-lexicon.md](../references/terminology-and-lexicon.md)).

---

## Done Checklist (`degrade`)
- [ ] Zero hardcoded `if (source == ...)` branches in the consumer.
- [ ] `Full`, `Partial`, and `Unavailable` states all have verified, intentional behavior (tests cover all three).
- [ ] Labels switch cleanly between native (1 source) and neutral (`>1` sources).
- [ ] If composed with `ff`, runtime flag `OFF` overrides structural availability cleanly ([references/composition-with-ff.md](../references/composition-with-ff.md)).
