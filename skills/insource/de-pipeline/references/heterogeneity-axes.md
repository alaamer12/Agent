# Project-Driven Heterogeneity Axes (Illustrative Catalog)

Different multi-source systems face different comparability problems. **Do not build machinery for axes your sources do not exhibit.** Use Step 1 of `modes/design.md` to diagnose which axes apply to the current project, activate only those, and add custom project axes freely.

> **Standing note (`polyglot`):** The axes below in `[brackets]` are common, battle-tested examples — **not an exhaustive or mandatory checklist**. Some projects only need 1–2 axes; others need custom axes like `[CRS/Timezone]` or `[Late-Arriving Watermarks]`.

---

## Axis 1: `[Cadence & Frequency Alignment]` (e.g., Daily vs. Every-2-Days Sources)
When Source X emits or polls daily (`T, T+1, T+2, ...`) and Source Y updates every 2 days (`T, T+2, T+4, ...`) or weekly:
- **Anti-pattern:** Plotting daily time series directly or filling Source Y's skipped days with `0` — this paints artificial sawtooth drops on Source Y and halves its apparent rate.
- **Alignment options (pick one intentionally per metric):**
  - `Example Option: [Coarsest-Window Bucketing]` — resample Source X & Y to the coarsest common window (e.g., 2-day or 7-day rolling buckets) for direct line comparison.
  - `Example Option: [Rate-per-Active-Interval Normalization]` — divide counts by active observation window rather than comparing raw snapshot counts.
  - `Example Option: [Cohort Window Alignment]` — filter cross-source aggregates to matched observation cohorts (`[14-day cohort]`, `[30-day cohort]`).
  - `Example Option: [Explicit Gap Preservation]` — represent un-polled intervals as explicit `null` / dashed cadence gaps (`SparseGap`), never `0`.

---

## Axis 2: `[Absence, Intermittency & Zero Semantics]`
Never collapse distinct non-value states into a single `0` or empty string:
1. **`Absent`**: field is missing/not provided on this entity.
2. **`Sparse / Cadence Gap`**: source did not emit/poll in this time slot.
3. **`Exact 0`**: source explicitly observed zero activity (e.g., `"0 orders"` or `"no events recorded"`).
4. **`Unrecoverable`**: corrupt/unparseable observation excluded from metrics.

Every chart tooltip, export CSV, and SQL rollup must preserve this distinction.

---

## Axis 3: `[Consumer / Chart Readiness Verdict]`
Downstream dashboards and APIs must know **whether data is safe to plot or compare**:
Evaluate readiness along project-relevant thresholds (coverage ratio, active-window overlap, cadence parity, `Unrecoverable` share, minimum sample threshold) and emit a verdict:
- **`[Renderable]`**: comparability thresholds satisfied; render normally.
- **`[RenderableWithCaveat]`**: safe to inspect only if surfaced with an explicit caveat (e.g., `"Source B sampled every 48h"`, `"22% values recovered via inference"`).
- **`[Suppressed / NotComparable]`**: comparison would actively mislead; suppress chart/metric and return structured reason codes.

---

## Axis 4: `[Polymorphic Value Shapes]`
See [polymorphic-contracts.md](polymorphic-contracts.md) — preserve `Exact` vs. `Range` vs. `Hourly/Rate` vs. `Qualitative` instead of forcing lossy scalars.

---

## Axis 5: `[Volume & Scale Normalization]`
When Source A generates 10,000 items/week and Source B generates 400 items/week:
- Keep **absolute counts** isolated in volume widgets.
- Compare **ratios, percentage shares, rates per unit, and quantiles** (`median`, `p75`, `band mix %`) so small sources remain clearly visible alongside large ones.

---

## Axis 6: `[OCP Multi-Locale & Multi-Script Parsing]`
See [ocp-locale-parsing.md](ocp-locale-parsing.md) — externalize scripts, vocabularies, currencies, and unit multipliers into an extensible BCP-47 language pack tree.

---

## Axis 7+: `[Custom Project-Specific Axes]`
Document additional axes in the same contract style when encountered:
- `[Timezones & Fiscal Calendars]` (UTC wire storage vs. source market open/close day boundaries)
- `[Late-Arriving & Out-of-Order Events]` (watermark grace periods & monotonic snapshot timestamps)
- `[Currency FX & Unit Standardization]` (preserving native currency + explicit timestamped FX conversion seam when requested)
- `[Cross-Source Entity Deduplication / Identity Bands]` (preventing numeric ID collisions across providers)
