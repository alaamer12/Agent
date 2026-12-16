# Reference 06: Static Enforcement Blueprints & Brownfield Migration

A topology that lives only in a markdown diagram decays within weeks under deadline pressure and autonomous coding agents. Always pair the discovered topology with **enforceable contracts**:

1. An explicit **Dependency Direction Matrix**
2. A ready-to-paste **`AGENTS.md` Governance Block**
3. A **stack-matched static boundary check** runnable in CI
4. *(Brownfield only)* A zero-downtime **Incremental Migration Plan**

---

## 1. Dependency Direction Matrix Format

Use exactly four explicit markers so there is zero ambiguity:

- **`Allowed`** - Direct import of the target tier's public entry point (`index.ts` / public crate / exported module) is permitted.
- **`Internal Only`** / **`Sibling Isolated`** - Modules within the same tier may import each other (`Internal Only`), OR child slices inside that tier cannot import one another directly (`Sibling Isolated`).
- **`Via Contract / Sync Only`** - Direct import is **Forbidden**; communication must flow strictly through the named neutral contract or authority channel.
- **`Forbidden`** - Hard compile/lint error in CI.

### Generic Shape (Adapt Rows & Columns Strictly to Your Discovered Tiers)

| From \ To | `<entry-tier>/` | `<domain-tier-a>/` | `<domain-tier-b>/` | `<neutral-substrate>/` |
| --- | --- | --- | --- | --- |
| `<entry-tier>/` | Internal Only | Allowed | Allowed | Allowed |
| `<domain-tier-a>/` | Forbidden | Sibling Isolated | Via `<neutral>/contracts/` Only | Allowed |
| `<domain-tier-b>/` | Forbidden | Forbidden | Internal Only | Allowed |
| `<neutral-substrate>/` | Forbidden | Forbidden | Forbidden | Internal Acyclic DAG |

*(For a simpler 3-tier layout, your matrix will simply be 3x3. Never add extra columns to match an example.)*

---

## 2. Ready-to-Paste `AGENTS.md` Governance Block

Tailor every placeholder to the exact discovered tiers and omit any invariant that does not apply to this repository:

```markdown
## Repository Topology & Tier Contracts

This repository's top-level layout is derived from the product's ontology (see `<docs/adr/topology.md>`). Before creating any new top-level folder, moving modules, or adding a cross-tier import, obey these contracts:

### Tier Placement Rules (One Defining Question per Tier)

- `<tier-1>/`: **Question:** `<Binary Yes/No question>`. **Prohibited:** `<Constitutional prohibitions>`.
- `<tier-2>/`: **Question:** `<Binary Yes/No question>`. **Prohibited:** `<Constitutional prohibitions>`.
- `<neutral-substrate>/`: **Question:** `Does this have zero product-domain knowledge?`. **Prohibited:** `Zero business nouns, tenant schemas, or upper-tier imports`.

### Hard Boundary Invariants

1. **No illegal cross-tier imports:** Enforce the Dependency Direction Matrix strictly. Import only through a tier/module's public entry point; never reach into deep internal paths (`../../other-tier/internal/...`).
2. **Cross-tier boundaries stay decoupled:** Peer tiers that are marked `Forbidden` or `Via Contract / Sync Only` must never import each other directly; communicate exclusively through `<neutral-contract-or-channel>`.
3. **Zero-domain purity in neutral modules:** Never add business terminology, tenant schemas, or domain hooks inside `<neutral-substrate>/`.
4. **No stereotype junk drawers or speculative tiers:** Do not create root `utils/`, `common/`, `misc/`, `helpers/`, or unapproved depth-1 folders without updating the Topology ADR.
5. **Stop on placement ambiguity:** If a new requirement fails to answer "Yes" cleanly to exactly one tier's defining question, STOP and flag a topology review rather than stuffing it into the nearest folder.
```

---

## 3. Stack-Matched Static Enforcement Configs

Include ONLY the snippet matching the repository's actual `[OBSERVED]` or `[USER-CONFIRMED]` stack, adapted to the exact tier names discovered for this project.

*(Intentional Anti-Anchoring Note: Each language snippet below illustrates a **different** topology shape on purpose so no single folder layout is treated as the universal default.)*

### TypeScript / JavaScript — `dependency-cruiser` (`.dependency-cruiser.cjs`)
*(Illustrated on an Isolated Vertical-Slice Portal: `shell/`, `domains/`, `platform-services/`, `design-system/`)*

```js
/** @type {import('dependency-cruiser').IConfiguration} */
module.exports = {
  forbidden: [
    {
      name: 'no-design-system-importing-upper-tiers',
      severity: 'error',
      comment: 'Neutral design-system/ must remain zero-domain and never import upper tiers.',
      from: { path: '^design-system/' },
      to: { path: '^(shell|domains|platform-services)/' },
    },
    {
      name: 'no-sibling-domain-imports',
      severity: 'error',
      comment: 'Vertical domain slices must not import each other directly; exchange typed URNs via platform-services/.',
      from: { path: '^domains/([^/]+)/' },
      to: { path: '^domains/([^/]+)/', pathNot: '^domains/$1/' },
    },
    {
      name: 'no-domains-importing-shell',
      severity: 'error',
      comment: 'Domains must not depend upward on shell/.',
      from: { path: '^domains/' },
      to: { path: '^shell/' },
    },
    {
      name: 'no-deep-internal-imports',
      severity: 'error',
      comment: 'Import sibling modules/tiers through their public entry point only.',
      from: { path: '^(shell|domains|platform-services)/' },
      to: { path: '^(domains|platform-services|design-system)/[^/]+/internal/' },
    },
  ],
};
```

*(Alternative for ESLint setups: `eslint-plugin-boundaries` with `boundaries/elements` mapping each discovered top-level tier, plus workspace dependency allowlists in pnpm/Turborepo/Nx when using a workspace.)*

### Python — `import-linter` (`pyproject.toml`)
*(Illustrated on a Workflow & Data Ingestion Platform: `control_plane`, `execution_plane`, `connectors`, `contracts`)*

```toml
[tool.importlinter]
root_package = "my_pipeline"

[[tool.importlinter.contracts]]
name = "Neutral contracts never import upper tiers"
type = "forbidden"
source_modules = ["my_pipeline.contracts"]
forbidden_modules = [
  "my_pipeline.control_plane",
  "my_pipeline.execution_plane",
  "my_pipeline.connectors",
]

[[tool.importlinter.contracts]]
name = "Control plane and execution plane communicate only via contracts"
type = "independence"
modules = [
  "my_pipeline.control_plane",
  "my_pipeline.execution_plane",
]

[[tool.importlinter.contracts]]
name = "Connectors stay isolated from each other"
type = "independence"
modules = [
  "my_pipeline.connectors.stripe",
  "my_pipeline.connectors.hubspot",
  "my_pipeline.connectors.s3",
]
```

### Rust — Cargo Workspace (`Cargo.toml`)
*(Illustrated on a Multi-Binary Tool: `apps/*`, `capabilities/*`, `packages/*`)*

Encode each tier or capability as a workspace crate. Cargo makes undeclared cross-tier imports a **hard compile error**:

```toml
[workspace]
members = [
  "apps/*",
  "capabilities/*",
  "packages/*",
]
resolver = "2"
```

Verify with `cargo deny check bans` or a lightweight CI check asserting no `packages/*/Cargo.toml` lists any `capabilities/*` or `apps/*` dependency.

### Go — `internal/` + `golangci-lint` (`depguard`)
*(Illustrated on a Regulated Ledger: `surfaces/`, `products/`, `ledger_core/`, `compliance/`, `rails/`, `primitives/`)*

Use Go's compiler-enforced `internal/` directories for private tier logic and `depguard` in `.golangci.yml` to enforce sovereign boundaries:

```yaml
linters-settings:
  depguard:
    rules:
      neutral-primitives:
        files: ["**/primitives/**/*.go"]
        deny:
          - pkg: "github.com/org/repo/products"
            desc: "primitives/ must remain zero-domain"
          - pkg: "github.com/org/repo/ledger_core"
            desc: "primitives/ must not depend on ledger_core/"
      no-surfaces-touching-rails:
        files: ["**/surfaces/**/*.go"]
        deny:
          - pkg: "github.com/org/repo/rails"
            desc: "surfaces/ must never call settlement rails directly"
```

### C# / .NET — `.csproj` Graph + `NetArchTest`
*(Illustrated on a Focused 3-Tier Modular Monolith: `App`, `Modules.*`, `SharedPrimitives`)*

Separate tiers into explicit projects/assemblies and lock the rules with an architecture unit test:

```csharp
[Fact]
public void SharedPrimitives_MustNotDependOnModulesOrApp()
{
    var result = Types.InAssembly(typeof(SharedPrimitivesMarker).Assembly)
        .ShouldNot()
        .HaveDependencyOnAny("Product.App", "Product.Modules")
        .GetResult();

    Assert.True(result.IsSuccessful);
}

[Fact]
public void InvoicingModule_MustNotDependOnProjectsInternals()
{
    var result = Types.InNamespace("Product.Modules.Invoicing")
        .ShouldNot()
        .HaveDependencyOn("Product.Modules.Projects.Internal")
        .GetResult();

    Assert.True(result.IsSuccessful);
}
```

---

## 4. Brownfield Strangler-Fig Migration Playbook

Never advise a "big-bang folder rename" on a live production codebase with active PRs. Structure brownfield migrations into 5 safe, shippable phases:

1. **Phase 1 — Freeze New Violations First:** Add the Topology ADR, `AGENTS.md` rules, and a CI boundary check in **baseline/ratchet mode** (existing violations are grandfathered into a baseline file; any *new* illegal cross-tier import fails CI immediately).
2. **Phase 2 — Purify the Neutral Substrate:** Extract leaked domain hooks/types out of legacy `shared/` or `utils/` first, and establish the narrow boundary-contracts seam so peer tiers have a legal place to exchange typed contracts.
3. **Phase 3 — Extract the Highest-Tension Boundary:** Carve out the tier causing the worst coupling first (for example: isolating volatile third-party connectors, extracting a sovereign invariant core, or separating a live process boundary) behind a clean public entry point, keeping thin temporary re-exports if needed to prevent massive diff churn.
4. **Phase 4 — Isolate Remaining Modules & Drain Baseline:** Move remaining modules into their target tiers slice-by-slice, shrinking the CI violation baseline to zero with each PR.
5. **Phase 5 — Delete Legacy Stereotypes & Remove Baseline:** Once zero imports point to legacy junk-drawer folders, delete them and switch the CI boundary rule from baseline mode to strict zero-violation error mode.
