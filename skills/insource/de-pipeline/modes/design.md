# Mode: `design` — Architect a Multi-Source Unification Pipeline

Use this mode when designing a multi-source ingestion and normalization pipeline from first principles or migrating ad-hoc ETL scripts to a clean architecture.

---

## Workflow

### Step 1 — Diagnose Source Heterogeneity First
Inspect actual sample payloads and refresh schedules from every provider in scope. Determine which axes apply to **this** project (consult [references/heterogeneity-axes.md](../references/heterogeneity-axes.md) — activate *only* relevant axes, plus any domain-specific ones):
- `[Polymorphic value shapes]` (e.g., exact vs. range vs. rate vs. qualitative label)
- `[Cadence & frequency mismatch]` (e.g., daily feed X vs. every-2-days feed Y vs. event-driven Z)
- `[Absence vs. intermittent gap vs. true zero]`
- `[Consumer / chart readiness gating]` (when comparisons become misleading)
- `[Volume & scale normalization]`
- `[Multi-script / multi-locale parsing]`
- `[Custom project axis]` (e.g., `[Timezone/fiscal calendars]`, `[Late-arriving events]`, `[Unit/CRS conversion]`)

### Step 2 — Draw the OCP Boundary Before Writing Parsers
Ensure shared pipeline infrastructure owns **interfaces, contracts, orchestration, and generic algorithms**, while each source owns **its own adapters, descriptors, expected shapes, cadence profile, and optional locale/unit packs** ([references/ocp-source-isolation.md](../references/ocp-source-isolation.md)).

Document key contracts using [assets/templates/canonical-contract-template.md](../assets/templates/canonical-contract-template.md).

### Step 3 — Define Canonical Contracts + 4-State Lineage
For each normalized domain field:
1. Define the explicit lossless canonical union/record ([references/polymorphic-contracts.md](../references/polymorphic-contracts.md)).
2. Attach field-level `FieldLineage` tracking `expected_shape`, `observed_shape`, `extraction_path`, `normalizer_version`, `quality_status` (`[Valid | Absent | InferredDrift | Unrecoverable]`), `failure_code`, and bounded sanitized snippet ([references/schema-drift-and-lineage.md](../references/schema-drift-and-lineage.md)).

### Step 4 — Design Telemetry & Consumer Readiness
1. Wire a non-blocking, bounded, size-rotated, retention-enforced drift sink isolated from app error logs ([references/drift-telemetry.md](../references/drift-telemetry.md)).
2. If consumers render cross-source charts or KPIs, specify the readiness contract using [assets/templates/readiness-verdict-template.md](../assets/templates/readiness-verdict-template.md).

---

## Done Checklist (`design`)
- [ ] Shared engine contains zero source identifiers, hardcoded language lists, or vendor unit hacks.
- [ ] Only project-justified heterogeneity axes are modeled (no speculative over-engineering).
- [ ] Canonical types preserve shape, unit/currency, and null-vs-zero semantics losslessly.
- [ ] Unrecoverable parse errors isolate at field granularity and never halt ingestion.
- [ ] Drift sink is bounded, rotated, sanitized, and isolated from operational crash logs.
