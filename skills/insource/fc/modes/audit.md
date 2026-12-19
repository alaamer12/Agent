# Mode: `audit` — Hunt Provider Leaks, Stale Parity Docs & Fake Zeros

Use this mode when auditing an existing codebase for hidden platform assumptions, stale comparison tables, or fragile conditional rendering.

---

## Audit Checklist

### 1. Shared-Code Provider Literal Scan
Search all shared directories (`core/`, `ui/`, `components/`, `services/`, `analytics/`, `api/`, `shared/`) for raw provider identifiers (e.g., provider slugs, brand names, vendor URLs):
- **Allowed:** provider module directories (`sources/<name>/`), composition-root wiring, historical compatibility shims explicitly marked deprecated, and tests/fixtures.
- **Violation:** any consumer or shared pipeline branching on a provider identifier instead of querying a descriptor capability or lexicon entry.

### 2. Fixed-Depth Rigidity Scan
Verify that the capability evaluator and path representation do **not** hardcode fixed tiers (for example `switch (depth) { case 2: ... case 3: ... }`):
- Paths should parse generically as arbitrary-length sequences (`segments[]`) supporting `2`, `3`, `4`, or `N` levels cleanly.

### 3. Parity Drift Audit
Compare:
- Any Markdown/docs/UI capability comparison tables vs. live registered provider descriptors.
- Verify that every documented capability column/feature corresponds to a real path in the catalog, and every declaration bound to a DB column or API field actually resolves in live schema/DTO metadata.

### 4. Fake-Zero / Silent-Absence Audit
Inspect charts, KPI cards, and table columns when a provider lacks a capability:
- Does missing data degrade into `0`, `0%`, or `"None"` indistinguishable from real zero measurements? Flag as **Critical** and route to `modes/degrade.md`.

### 5. Terminology Bleed Audit
Check multi-source screens, headers, and exports:
- Does a multi-source chart accidentally display Provider A's proprietary term when Provider A + Provider B are both selected?
- Are singular/plural or non-primary locale strings hardcoded instead of resolved through `LexiconResolver`?

---

## Output Format
Report findings grouped by severity (`Critical` / `Required` / `Nit`) with exact `file:line` pointers, missing parity proofs, and concrete refactoring steps ordered so shared code cleans up before adding new gates.
