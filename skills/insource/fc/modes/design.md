# Mode: `design` — Architect a Capability System from Scratch

Use this mode when introducing `fc` to a new or existing multi-source / multi-provider application.

> **Standing note (`polyglot`):** All patterns below in `[brackets]` or prefixed with `Example Option:` are illustrative starting points — adapt naming, granularity, and storage to the project's stack.

---

## Workflow

### Step 1 — Inventory Structural Differences (No Fixed Depth Assumptions)
Examine every provider/source/tenant in scope and list what actually varies:
- **Domain areas** (e.g., `[Orders]`, `[Analytics]`, `[Profiles]`, `[Alerts]`)
- **Sub-features or metrics** (e.g., `[TaxBreakdown]`, `[TrackingEvents]`, `[RefundWindow]`)
- **Fine-grained artifacts** when relevant (e.g., a single `[column]`, `[filter facet]`, `[sort key]`, or `[chart series]`)

Determine the **natural path depth** required for this project — 2 levels (`[area.feature]`), 3 levels, or 4–5+ levels (`[domain.surface.widget.metric.column]`). Read [references/arbitrary-depth-tree.md](../references/arbitrary-depth-tree.md) for dot-path modeling.

### Step 2 — Define the Declarative Capability Contract
Every provider module implements a single immutable manifest contract holding:
1. **`SourceId`** — strongly typed / branded provider key (no raw strings leaking through shared logic).
2. **`Declarations`** — map or list of `CapabilityDeclaration`:
   - `CapabilityPath` (hierarchical dot-delimited path)
   - `Availability`: e.g., `Supported` | `Partial` | `Unsupported` (or project-specific variants such as `[Degraded]`, `[Estimated]`)
   - `Mandatory Reason / Caveat` when availability is not `Supported`
   - `Artifact Bindings` (optional list of real coordinates: schema table/column, API endpoint, widget ID, query field)
3. **`Lexicon`** — provider-native terms vs. neutral canonical terms across active locales ([references/terminology-and-lexicon.md](../references/terminology-and-lexicon.md)).

Fill out [assets/templates/capability-manifest-template.md](../assets/templates/capability-manifest-template.md) if producing a design specification first.

### Step 3 — Implement the Stateless Evaluator & Coverage Algebra
Build a pure, side-effect-free evaluator that accepts `(selectedSources, targetPath, optionalRuntimeFlagContext)` and computes:
- **`Coverage` verdict:** `[Full]` | `[Partial]` | `[Unavailable]`
- **`SupportedSources` / `MissingSources` + reasons**
- **`RenderDirective`:** whether the caller should `[RenderNormally]`, `[RenderWithBanner/Caveat]`, or `[Hide/SuppressWithExplanation]`

### Step 4 — Generate Parity & Wire Mechanical Gates
1. Expose a `BuildParityReport(sources)` function that walks all registered descriptors + baseline capability paths dynamically.
2. Add static source-scan gates banning provider ID literals in shared directories and verifying artifact bindings + non-blank reasons ([references/parity-and-gates.md](../references/parity-and-gates.md)).
3. If the system also uses feature flags (`ff`), compose them in the evaluator cleanly ([references/composition-with-ff.md](../references/composition-with-ff.md)).

---

## Done Checklist (`design`)
- [ ] Zero provider ID strings in shared business, UI, analytics, or query code.
- [ ] Capability tree supports arbitrary depth with explicit parent/child inheritance rules.
- [ ] Every `Partial` / `Unsupported` declaration states a clear human-readable reason.
- [ ] Native (single-source) vs. neutral (multi-source) lexicon resolves every domain term without blank fallbacks.
- [ ] Parity matrix is generated programmatically from registered manifests.
- [ ] Mechanical test/CI gate fails on missing artifact bindings, missing reasons, or leaked provider checks.
