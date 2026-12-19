# Mode: `audit` — Audit Pipelines for Hardcoding, Silent Loss & Misleading Charts

Use this mode when reviewing or troubleshooting an existing ingestion/analytics pipeline. Output findings using [assets/templates/drift-audit-report-template.md](../assets/templates/drift-audit-report-template.md).

---

## Five-Point Inspection

### 1. OCP & Source-Leak Scan
- Are source IDs, provider URLs, currencies, units, or language keywords hardcoded inside shared normalizers, projections, or aggregators?
- If onboarding a hypothetical new provider on day `T+1` in a different language/currency requires editing core pipeline logic, flag as **Required (OCP Violation)**.

### 2. Lossy Coercion & Fake-Zero Check
- Search `coalesce(val, 0)`, `?? 0`, `float(x or 0)`, silent `try/catch -> 0` or midpoint overwrites that destroy original `min`/`max`/raw shape.
- Verify whether `Absent`, `Sparse / Cadence Gap`, `Exact 0`, and `Unrecoverable` are distinct states everywhere through storage to aggregation.

### 3. T→T+1 Drift Survival Simulation
Trace what happens when a single upstream source changes format tomorrow (e.g., drops range upper bound, switches currency token position, swaps numeric count for `"two items"`):
- Does the pipeline throw and halt valid fields from the same record or sibling sources?
- If it falls back by inference, is that shift visible in field lineage & drift logs rather than silent?

### 4. Comparability & Chart-Safety Check
- Inspect multi-source charts and KPI rollups for active comparability traps (such as combining daily Source X with every-48h Source Y without alignment, plotting raw volumes as shares, or drawing empty days as `0`).
- Verify whether consumers check readiness/comparability before plotting.

### 5. Telemetry Hygiene Check
- Are drift alerts flooded into the main error/crash log (DoS risk when a site redesigns)?
- Are drift logs bounded (capacity + rotation + retention) and raw snippets sanitized (control characters stripped, bounded length, zero secrets/cookies/PII)?

---

## Deliverable
Produce an prioritized finding table (`Critical` / `Required` / `Nit`) using [assets/templates/drift-audit-report-template.md](../assets/templates/drift-audit-report-template.md) paired with exact `file:line` references and mechanical test assertions that prevent regression.
