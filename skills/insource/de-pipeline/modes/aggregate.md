# Mode: `aggregate` — Poison-Proof Rollups, Cadence Alignment & Consumer Readiness

Use this mode when building analytics queries, cross-source comparisons, time-series charts, exports, or ML/scoring aggregates over unified data.

> **Standing note (`polyglot`):** Strategies in `[brackets]` are illustrative options; activate only the comparability checks that apply to the project's sources.

---

## Workflow

### Step 1 — Enforce Aggregate Quarantine Guards
Every numeric rollup (`SUM`, `AVG`, `MEDIAN`, percentiles, min/max) and categorical frequency table **must filter out corrupt field states**:
- Include only fields where `quality_status IN ('Valid', 'InferredDrift')` and numeric value `IS NOT NULL`.
- Exclude `Unrecoverable` and `Absent` rows at the query/projection boundary — track them separately in **Data Health / Lineage Summaries** (`valid_count`, `drift_count`, `unrecoverable_count`) so operators see degradation without corrupting averages.

### Step 2 — Handle Cross-Source Comparability Axes
Inspect whether the sources being aggregated together diverge along any comparability axis (see [references/heterogeneity-axes.md](../references/heterogeneity-axes.md)):
1. **Cadence / Refresh Frequency Mismatch** (e.g., daily Source A vs. every-2-days Source B):
   - Choose and declare an explicit alignment policy:
     - `Example Option: [Bucket down to coarsest active cadence window]`
     - `Example Option: [Normalize numerator by active observation hours/days to compute rate]`
     - `Example Option: [Align cohorts by exact observation horizon (e.g., 14d/21d)]`
     - `Example Option: [Emit explicit Sparse/CadenceGap markers — never zero-fill]`
2. **Volume Skew Normalization:**
   - Expose **normalized shares/rates** (percentage mix, per-1k rate, median) separately from **raw counts/volumes** so a 10x larger source does not mask trends in a smaller source.
3. **Shape-Safe Metric Rollups:**
   - Do not equate a qualitative tier or coarse range (`10–20`) silently with an exact integer (`15`) without declaring how range bounds vs. midpoints are weighted or separated.

### Step 3 — Produce a Consumer / Chart Readiness Verdict
Before rendering a chart or returning comparison endpoints, evaluate comparability metrics (sample size, coverage ratio, cadence alignment, unrecoverable rate) against policy thresholds:
- **`[Renderable]`**: safe to plot and compare directly.
- **`[RenderableWithCaveat]`**: render with explicit metadata banner (e.g., `"Source B refreshes every 48h; weekly bucket alignment applied"` or `"14% inferred drift on pricing"`).
- **`[Suppressed / NotComparable]`**: block misleading visualization cleanly and return the structured reason ([assets/templates/readiness-verdict-template.md](../assets/templates/readiness-verdict-template.md)).

---

## Done Checklist (`aggregate`)
- [ ] `Unrecoverable` / `Absent` rows never enter numeric rollups as zeros or defaults.
- [ ] Lineage health counts travel alongside aggregated responses.
- [ ] Cadence gaps and intermittent sources are never zero-filled unless explicitly proven zero.
- [ ] Volume-skewed metrics separate absolute counts from normalized rates/shares.
- [ ] Consumers receive explicit readiness verdicts (`Renderable` / `Caveated` / `Suppressed`).
