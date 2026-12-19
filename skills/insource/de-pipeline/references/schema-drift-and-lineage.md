# T→T+1 Schema Drift Resilience & Field Lineage

External sources evolve unpredictably: at time `T` a source emits `"$100 - $250"` structurally; at time `T+1` an upstream redesign switches to `"$150"`, replaces exact numbers with `"Negotiable"`, or renames a DOM wrapper.

If a pipeline fails loudly or quarantines the entire record/source on every shape shift, healthy sibling fields vanish and freshness collapses. `de-pipeline` uses **Inference-First Recovery + Single-Field Quarantine + Explicit Lineage**.

---

## 1. The Four-State Field Quality Model

Every normalized field produces `(CanonicalValue, FieldLineage)` classified into exactly one quality state:

| State | Meaning | Usable in Aggregates? | Emits Drift Log? |
|---|---|---|---|
| **`Valid`** | Observed shape matches the source's declared `T` expectation (`Valid` extraction). | Yes | No |
| **`Absent`** | Upstream field was empty, blank, missing, or an expected placeholder (`"n/a"`). | No (skipped, not zero) | No |
| **`InferredDrift`** | Input shifted from `expectedShape` (e.g., `Range` → `Exact` or structural selector fell back to text inference), yet recovered cleanly into a valid canonical contract. | Yes (explicitly tracked) | **Yes** |
| **`Unrecoverable`** | Non-blank payload failed every structural and inference rule (e.g., contradictory currencies `"$100 EUR"`, negative duration, corrupt text). | **Strictly NO (quarantined)** | **Yes** |

---

## 2. Why Single-Field Isolation Beats Whole-Source Quarantine

- **Blast radius = 1 field, 1 record:** If `budget` becomes `Unrecoverable` on item #42 due to an upstream text anomaly, item #42's `title`, `owner`, `duration`, and `skills` still ingest cleanly as `Valid`.
- **Zero aggregate poisoning:** Aggregation queries filter `quality_status IN ('Valid', 'InferredDrift')`, guaranteeing an `Unrecoverable` field (which carries `Shape = Unset` and `null` amounts) can never enter an average, sum, or percentile.
- **T→T+1 early warning:** A sudden spike in `InferredDrift` or `Unrecoverable` ratios per `(source, field_key)` immediately surfaces upstream breaking changes in drift diagnostics before users notice stale dashboards.

---

## 3. Minimal Lineage Contract (`FieldLineage`)

Attach provenance to every field normalization output:
- **Coordinates:** `(SourceId, EntityId, FieldKey)`
- **Contract diff:** `(ExpectedShape, ObservedShape, ExtractionPath)` — e.g. `[Structural | JsonLd | Inference | Projection | Unknown]`
- **Versioning & Quality:** `(NormalizerVersion, QualityStatus, FailureCode?, Note?)`
- **Safe Forensics:** `(SanitizedSnippet, ObservedAtUtc)` — snippet trimmed, control characters stripped, hard-capped (`<= 120` chars), zero secrets/tokens/PII.
