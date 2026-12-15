# 05 - Narrow Facades vs. Barrel Poisoning, 12 AI Structural Slop Anti-Patterns & Migration

## 1. Resolving the 2025-2026 Barrel-File Paradox

- **Need:** Component encapsulation tools (Sheriff, Tach, Nx) need ONE clear public entrypoint per component.
- **Problem:** Production benchmarks (Vite docs, Next.js `optimizePackageImports`, Atlassian 75% build-time drop, React Query 68% fewer loaded modules) proved that catch-all `index.ts` barrels using `export *` wreck tree-shaking, bloat cold starts, and spawn circular imports.
- **Resolution - Narrow Named Public Facades:**
  1. Place **ONE** explicit named facade (`public.ts` or `api.py`) ONLY at the root of each coarse-grained business component.
  2. **NEVER** use wildcard re-exports (`export * from ...` or `from ... import *`).
  3. **NEVER** create nested sub-folder catch-all barrels (`domain/index.ts`, `adapters/index.ts`).
  4. **NEVER** let files *inside* a component import their own component's `public.ts` / `index.ts` (always use direct relative sibling imports internally).

---

## 2. The Complete Catalog of 12 AI Structural & Component Slop Anti-Patterns

| # | AI Structural Slop Anti-Pattern | Violated Principle | How AI Agents Produce It | Mechanical Detection in V2 |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Framework-First Folder Gravity** | Ch. 21 Screaming + Ch. 13 CCP | Reflexively creating `src/controllers/`, `src/models/`, `src/services/`, `src/repositories/`. | `no-tech-bucket-screaming-violation` + `map` Screaming Score |
| **2** | **The `utils/` / `common/` Dependency Magnet** | Ch. 13 CRP + Ch. 14 SAP | Dumping random helpers into `src/utils/helpers.ts` -> everyone imports it; becomes a Tragedy of the Commons. | `no-rogue-dumping-ground` + `map` Single-Consumer Shared warning |
| **3** | **Zone of Uselessness (Dead Abstractions)** | Ch. 14 SAP ($I \approx 1, A \approx 1$) | Generating speculative `I*` interfaces and empty base classes with 0 external dependents to "look Clean Architecture." | `no-zone-of-uselessness` + `metrics` ($D$ score) |
| **4** | **Volatile Zone of Pain (Rigid Concrete Hub)** | Ch. 14 SAP ($I \approx 0, A \approx 0$) | Making 4+ components depend directly on a concrete, frequently changing DB schema or helper package with 0 interfaces. | `no-volatile-zone-of-pain` + `metrics` ($D$ score) |
| **5** | **SDP Inversion (Stable -> Unstable)** | Ch. 14 SDP ($I_{\text{src}} < I_{\text{dst}}$) | Importing a new volatile experiment/adapter inside a stable core component to save 5 lines. | `no-sdp-instability-inversion` + `metrics` SDP Edge Audit |
| **6** | **Component Cycles (Multi-Agent Morning-After)** | Ch. 14 ADP | `orders` imports `billing/public` AND `billing` imports `orders/public`, causing parallel agent merge/build failures. | `no-cross-component-cycles` |
| **7** | **Premature Top-Down Package Explosion** | Ch. 14 Top-Down Warning | Scaffolding 15 empty packages on Day 0 before any domain rules exist. | Inferential review + `map` empty/shallow component check |
| **8** | **Actor Conflation (Accidental DRY Across Actors)** | Ch. 7 Actor-based SRP | Merging CFO payroll logic and COO HR logic into one shared function because they look identical today. | Inferential SRP actor review |
| **9** | **Deep Cross-Component Imports** | Ch. 34 Encapsulation | `billing/` importing `orders/adapters/db/order-schema.ts` directly around `orders/public.ts`. | `no-deep-cross-component-import` + Sheriff / Tach / Go `internal/` |
| **10** | **Wildcard Barrel & Self-Barrel Poisoning** | Ch. 34 + Modern Bundlers | Putting `export *` in `index.ts` and importing `../public` from sibling files inside the same component. | `no-wildcard-barrel-reexport` + `no-intra-component-barrel-import` |
| **11** | **Everything-Public Syndrome** | Ch. 34 Organization != Encapsulation | Marking every class/repo `public`/`export` with no narrow facade, or leaking `*RepoImpl`/`*Schema` through the facade. | `no-over-exported-component-surface` (Dowalil visibility) |
| **12** | **Peripherique Bypass & Core-to-Plugin Leak** | Ch. 34 Peripherique + Ch. 17 Plugin | `delivery/http/` importing `adapters/db/` directly, or Core `switch(provider)` importing `plugins/slack/`. | `no-peripherique-bypass` + `no-plugin-inversion-leak` |

---

## 3. Structural & Component Failure-Mode Table

| Scenario | Detection | Root Cause | Recovery | Cleanup | Observable Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Stable component depends on volatile component** | `structure_harness.py check` (`no-sdp-instability-inversion`) & `metrics` | Convenience import from core into new volatile module | Apply DIP: declare narrow Port/contract inside stable component; implement in volatile module | Remove backward import; re-run `metrics` | Instability $I$ decreases strictly along every edge |
| **Dead speculative interfaces accumulate** | `structure_harness.py check` (`no-zone-of-uselessness`) & `metrics` ($A \ge 0.7, I \ge 0.7$) | Pole B AI cargo-culting unused abstractions | Delete unused interfaces, or invert real implementations onto them if genuinely needed | Re-run `metrics`; verify $D$ drops toward `0` | Context window shrinks; zero dead abstractions |
| **Concrete shared package becomes painful to edit** | `structure_harness.py check` (`no-volatile-zone-of-pain`) & `metrics` ($A \le 0.15, I \le 0.2$) | Volatile concrete code depended on by 3+ components | Extract stable abstract contracts (SAP) or split per-consumer by CRP; move non-volatile leaf types to `shared/kernel` | Re-run `metrics` | High-fan-in modules become abstract or truly non-volatile |
| **`orders` <-> `billing` circular dependency** | `structure_harness.py check` (`no-cross-component-cycles`) | Bidirectional synchronous imports | Break cycle via Domain Events (pub/sub), DIP interface in higher-level component, or extract leaf to `shared/kernel` | Verify component graph is a DAG | Independent builds, tests, and parallel sub-agent edits |
| **Deep import into sibling component internals** | `structure_harness.py check` (`no-deep-cross-component-import`) or Sheriff/Tach/Go compiler | Bypassing public facade to grab DB schema/helper | Expose narrow read contract or event on component's `public.ts`/`api.py` | Delete deep import; enforce native visibility | Component internals freely refactorable |
| **Web route calls DB repo directly** | `structure_harness.py check` (`no-peripherique-bypass`) | Peripherique Anti-Pattern (Ch. 34) | Hide DB repo private inside component; route HTTP through component facade | Delete direct DB import from delivery shell | Auth and business invariants never bypassed |
| **Core imports optional plugin (`plugins/slack`)** | `structure_harness.py check` (`no-plugin-inversion-leak`) | `switch(channel)` inside Core | Define Plugin interface + Registry in Core; register plugins only in `Main` | Delete plugin import from Core | Deleting plugin folder never breaks Core |

---

## 4. Brownfield Migration Playbook (Layer-to-Component Strangler + Metric Ratchet)

1. **Measure Before Moving Anything:**
   ```bash
   python scripts/structure_harness.py map --root .
   python scripts/structure_harness.py metrics --root .
   python scripts/structure_harness.py check --root . --write-baseline .structure-baseline.json
   ```
2. **Freeze New Debt:** Enforce `--changed-only --baseline .structure-baseline.json` in pre-commit/CI so every new capability is built as an encapsulated screaming component from Day 1.
3. **Carve Out One High-Churn Capability at a Time (CCP First):** Move one domain (e.g., `orders`) out of `controllers/`, `services/`, `repositories/` into `src/orders/` behind `src/orders/public.ts`, keeping thin compatibility re-exports only during transition.
4. **Fix Cycles (ADP) & Painful Hubs (CRP/SAP) Next:** Break any component cycles via Domain Events/DIP and break apart `src/utils/` by moving single-consumer helpers private into their owning components.
5. **Lock With Compiler / Stack-Native Tool & Ratchet Baseline:** Add `Sheriff`, `Tach`, `Spring Modulith`, or Go `internal/`, then re-snapshot `.structure-baseline.json` after each migrated component until debt reaches zero.
