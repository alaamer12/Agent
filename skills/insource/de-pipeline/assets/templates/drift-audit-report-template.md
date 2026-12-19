# Data Pipeline Drift & Comparability Audit Report Template

Use this structure when delivering an audit via `modes/audit.md`.

---

## Executive Summary
- **Scope audited:** `<ingestion modules, normalizers, storage tables, projections/charts>`
- **Sources inspected:** `<count + descriptor/module state>`
- **Overall resilience rating:** `[Healthy / Fragile on T+1 Drift / Aggregate-Poisoning Risk / Leaky Source Hardcoding]`

---

## Findings Ledger

| Severity | Finding Category | Location (`file:line`) | Defect & Real-World Impact | Recommended Fix |
|---|---|---|---|---|
| **Critical** | `[e.g. Aggregate Poisoning / Fake Zero]` | `<path:line>` | Unparseable or cadence-gap rows coalesce to `0`, skewing medians downward. | Isolate `Unrecoverable` (`QualityStatus` guard) & distinguish `Absent`/`SparseGap`/`Exact 0`. |
| **Required** | `[e.g. OCP Violation]` | `<path:line>` | Shared normalizer checks `source == "x"` and hardcodes `"week" -> 7`. | Move source metadata to isolated descriptor + unit scales to `LanguageDictionaryService`. |
| **Required** | `[e.g. Cadence Mismatch]` | `<path:line>` | Chart overlays 24h source with 48h source with zero alignment caveat. | Compute `ReadinessVerdict` and bucket/rate-align before chart emission. |
| **Nit** | `[e.g. Log Hygiene]` | `<path:line>` | Drift warnings share interactive log with uncapped snippets. | Route `InferredDrift`/`Unrecoverable` to dedicated size-rotated sink. |

---

## Mechanical Guard Recommendations
- Static scan rule to add: `<e.g. ban source literals & inline locale wordlists in shared normalizer core>`
- Synthetic test coverage to add: `<e.g. T+1 shape mutation + foreign language pack stress test>`
