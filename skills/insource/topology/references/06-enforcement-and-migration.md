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
- **`Internal Only`** - Modules within the same tier may import each other, OR siblings are isolated (`Sibling Isolated` - e.g., `platform/billing/` may not import `platform/team/`).
- **`Via Sync / Contract Only`** - Direct import is **Forbidden**; communication must flow through the named neutral channel (e.g., `packages/sync/` or `packages/contracts/`).
- **`Forbidden`** - Hard compile/lint error in CI.

Example (Devin-style 4-tier + neutral packages):

| From \ To | `apps/` | `platform/` | `collaboration/` | `runtime/` | `packages/` |
| --- | --- | --- | --- | --- | --- |
| `apps/` | Internal Only | Allowed | Allowed | Forbidden (via `collaboration/`) | Allowed |
| `platform/` | Forbidden | Sibling Isolated | Via `packages/sync/` Only | Via `packages/sync/` Only | Allowed |
| `collaboration/` | Forbidden | Via `packages/sync/` Only | Internal Only | Allowed | Allowed |
| `runtime/` | Forbidden | Via `packages/sync/` Only | Forbidden | Internal Only | Allowed |
| `packages/` | Forbidden | Forbidden | Forbidden | Forbidden | Internal Acyclic DAG |

---

## 2. Ready-to-Paste `AGENTS.md` Governance Block

Tailor every placeholder to the exact discovered tiers before delivering the ADR:

```markdown
## Repository Topology & Tier Contracts

This repository's top-level layout is derived from the product's ontology (see `<docs/adr/topology.md>`). Before creating any new top-level folder, moving modules, or adding a cross-tier import, obey these contracts:

### Tier Placement Rules (One Defining Question per Tier)

- `<tier-1>/`: **Question:** `<Binary Yes/No question>`. **Prohibited:** `<Constitutional prohibitions>`.
- `<tier-2>/`: **Question:** `<Binary Yes/No question>`. **Prohibited:** `<Constitutional prohibitions>`.
- `<tier-3>/`: **Question:** `<Binary Yes/No question>`. **Prohibited:** `<Constitutional prohibitions>`.

### Hard Boundary Invariants

1. **No illegal cross-tier imports:** Enforce the Dependency Direction Matrix strictly. Import only through a tier/package's public barrel/entry point; never reach into deep internal paths (`../../other-tier/internal/...`).
2. **No direct peer coupling for live state:** Cross-tier mutations (billing, permissions, policy, freeze events) must flow exclusively through `<packages/sync>` (or `<packages/contracts>`).
3. **Zero-domain purity in neutral packages:** Never add business terminology, tenant schemas, or domain hooks inside `<packages/ui>` or neutral utility packages.
4. **No stereotype junk drawers:** Do not create root `utils/`, `common/`, `misc/`, `helpers/`, or `features/` folders without updating the Topology ADR.
5. **Stop on placement ambiguity:** If a new requirement fails to answer "Yes" cleanly to exactly one tier's defining question, STOP and flag a topology review rather than stuffing it into the nearest folder.
```

---

## 3. Stack-Matched Static Enforcement Configs

Include ONLY the snippet matching the repository's actual `[OBSERVED]` or `[USER-CONFIRMED]` stack.

### TypeScript / JavaScript - `dependency-cruiser` (`.dependency-cruiser.cjs`)

```js
/** @type {import('dependency-cruiser').IConfiguration} */
module.exports = {
  forbidden: [
    {
      name: 'no-packages-importing-higher-tiers',
      severity: 'error',
      comment: 'Neutral packages/ tier must remain zero-domain and never import upper tiers.',
      from: { path: '^packages/' },
      to: { path: '^(apps|platform|collaboration|runtime|capabilities)/' },
    },
    {
      name: 'no-platform-to-live-tiers',
      severity: 'error',
      comment: 'platform/ must never import collaboration/ or runtime/ directly; use packages/sync/.',
      from: { path: '^platform/' },
      to: { path: '^(collaboration|runtime)/' },
    },
    {
      name: 'no-runtime-importing-collaboration',
      severity: 'error',
      comment: 'runtime/ is the substrate beneath collaboration/ and must not know about team authority.',
      from: { path: '^runtime/' },
      to: { path: '^(collaboration|platform|apps)/' },
    },
    {
      name: 'no-sibling-slice-imports-in-platform',
      severity: 'error',
      comment: 'Vertical slices inside platform/ must not import each other directly.',
      from: { path: '^platform/([^/]+)/' },
      to: { path: '^platform/([^/]+)/', pathNot: '^platform/$1/' },
    },
    {
      name: 'no-deep-cross-tier-internals',
      severity: 'error',
      comment: 'Import sibling packages/tiers through their public entry point only.',
      from: { path: '^(apps|platform|collaboration|runtime|capabilities)/' },
      to: { path: '^(packages|capabilities|runtime)/[^/]+/src/internal/' },
    },
  ],
};
```

*(Alternative for ESLint setups: `eslint-plugin-boundaries` with `boundaries/elements` mapping each top-level tier plus workspace `package.json` dependency allowlists in pnpm/Turborepo/Nx.)*

### Python - `import-linter` (`pyproject.toml`)

```toml
[tool.importlinter]
root_package = "my_product"

[[tool.importlinter.contracts]]
name = "Neutral packages never import upper tiers"
type = "forbidden"
source_modules = ["my_product.packages"]
forbidden_modules = [
  "my_product.apps",
  "my_product.platform",
  "my_product.collaboration",
  "my_product.runtime",
]

[[tool.importlinter.contracts]]
name = "Strict tier layering"
type = "layers"
layers = [
  "my_product.apps",
  "my_product.collaboration",
  "my_product.runtime",
  "my_product.packages",
]

[[tool.importlinter.contracts]]
name = "Platform slices stay independent"
type = "independence"
modules = [
  "my_product.platform.billing",
  "my_product.platform.team",
  "my_product.platform.playbooks",
]
```

### Rust - Cargo Workspace (`Cargo.toml`)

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

### Go - `internal/` + `golangci-lint` (`depguard`)

Use Go's compiler-enforced `internal/` directories for private tier logic and `depguard` in `.golangci.yml` to forbid peer-tier imports:

```yaml
linters-settings:
  depguard:
    rules:
      neutral-packages:
        files: ["**/packages/**/*.go"]
        deny:
          - pkg: "github.com/org/repo/platform"
            desc: "packages/ must remain zero-domain"
          - pkg: "github.com/org/repo/runtime"
            desc: "packages/ must not depend on runtime/"
```

### C# / .NET - `.csproj` Graph + `NetArchTest`

Separate tiers into explicit projects/assemblies and lock the rules with an architecture unit test:

```csharp
[Fact]
public void NeutralPackages_MustNotDependOnUpperTiers()
{
    var result = Types.InAssembly(typeof(NeutralMarker).Assembly)
        .ShouldNot()
        .HaveDependencyOnAny("Product.Platform", "Product.Collaboration", "Product.Runtime")
        .GetResult();

    Assert.True(result.IsSuccessful);
}
```

---

## 4. Brownfield Strangler-Fig Migration Playbook

Never advise a "big-bang folder rename" on a live production codebase with active PRs. Structure brownfield migrations into 5 safe, shippable phases:

1. **Phase 1 - Freeze New Violations First:** Add the Topology ADR, `AGENTS.md` rules, and a CI boundary check in **baseline/ratchet mode** (existing violations are grandfathered into a baseline file; any *new* illegal cross-tier import fails CI immediately).
2. **Phase 2 - Purify the Neutral Substrate (`packages/`):** Extract leaked domain hooks/types out of `packages/shared/` first, and establish the typed `packages/sync/` or `packages/contracts/` seam so tiers have a legal place to communicate.
3. **Phase 3 - Extract the Highest-Tension Tier:** Carve out the tier causing the worst coupling first (e.g., pulling `runtime/` or `ledger-core/` out of a fat `features/` folder) behind a clean public barrel, keeping thin temporary re-exports if needed to prevent massive diff churn.
4. **Phase 4 - Promote Hidden First-Class Citizens & Isolate Verticals:** Move remaining modules into their target tiers slice-by-slice, shrinking the CI violation baseline to zero with each PR.
5. **Phase 5 - Delete Legacy Stereotypes & Remove Baseline:** Once zero imports point to legacy `features/`, `common/`, or `utils/` folders, delete them and switch the CI boundary rule from baseline mode to strict zero-violation error mode.
