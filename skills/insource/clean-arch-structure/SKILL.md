---
name: clean-arch-structure
description: Enforces Uncle Bob's complete structural & component engineering canons - Actor-based SRP (Ch. 7), Component Cohesion (Ch. 13 REP, CCP, CRP & Tension Triangle), Component Coupling & Quantitative Metrics (Ch. 14 ADP, SDP, SAP, Fan-in/Fan-out Instability I, Abstractness A, Main Sequence Distance D, Zone of Pain, Zone of Uselessness), Plugin Architecture (Ch. 17), Screaming Architecture (Ch. 21), and Simon Brown's Missing Chapter (Ch. 34 Package by Component, Organization vs. Encapsulation, Peripherique anti-pattern) - unified with 2026 agentic anti-slop controls (narrow named facades without barrel poisoning, polyglot I/A/D metrics, Sheriff, Tach, Spring Modulith, ArchUnit, and bundled structure_harness.py) across TypeScript, Python, Go, Rust, C#, and Java. Use when designing repository or modular monolith topology, splitting or sizing components/packages, auditing component coupling/cohesion/Main Sequence metrics, fixing circular dependencies or utils/ dependency magnets, refactoring framework-first repos into screaming components, or building plugin extension systems. Do not use for local variable naming, CSS layout, or SQL index tuning.
metadata:
  suite: clean-architecture-agentic
  part: "3 of 6"
  version: "2.0.0"
  contract_schema: "arch-contract.v1"
---

# Clean Architecture Structure (V2): Screaming Components, Cohesion/Coupling Metrics & True Encapsulation

Build modular codebases where **top-level folders scream business capabilities, components align with single actors and common closure, dependency graphs stay acyclic and flow toward stable abstractions, and encapsulation is enforced by the compiler and quantitative build gates**.

**Why Part IV Component Principles Matter More in 2026:** AI coding agents generate structural debt at machine speed - creating **Zone of Uselessness** dead-interface slop, **Zone of Pain** `utils/` dependency magnets, **SDP inversions** where stable core imports volatile features, **ADP cycles** that trigger multi-agent merge collisions, and **SRP actor conflation**. Empirical studies (CodeScene 2026) show healthy, high-cohesion modular code cuts agentic review token usage by 22-35% and slashes defect rates.

## Step 0: Triage & Fast-Path Gate

| Task Type | Path | Required Gates |
| :--- | :--- | :--- |
| Editing private internals **inside 1 existing component** with 0 new cross-component imports | **Fast-Path** | Edit -> keep internals unexported/private -> run `structure_harness.py check --changed-only`. |
| Creating/splitting a component, adding cross-component dependencies, adding a plugin, or fixing coupling/cohesion/cycles | **Full Structure & Metrics Loop** | Follow Steps 1 through 5 below. |
| Single-file throwaway script (<1 week lifespan) | **Opt-Out** | Keep flat and label as throwaway. |

## Core Architecture: Uncle Bob's Structural Canon + 2026 Agentic Calibration

1. **Screaming Architecture & Actor-Based SRP (Ch. 7 & Ch. 21):**
   - Top-level folders scream **business capabilities** (`orders/`, `billing/`, `inventory/`), NEVER technical buckets (`controllers/`, `models/`, `views/`, `services/`, `repositories/`). Keep framework folders (Next.js `app/`, FastAPI routes) as thin 5-15 line **Humble Delivery Shells**.
   - **SRP = One Actor, Not "One Function":** Separate code responsible to different stakeholder actors (CFO vs. COO vs. CTO) so one actor's change (or one parallel AI sub-agent) never silently breaks another actor's behavior via shared helper mutation.
2. **Component Cohesion Balance (Ch. 13: REP, CCP, CRP):**
   - **REP (Reuse/Release Equivalence):** Reusable components must form a cohesive, version-tracked unit.
   - **CCP (Common Closure = Component SRP):** Group classes that change at the same time for the same reason -> maximizes **AI context-window locality** and prevents shotgun changes.
   - **CRP (Common Reuse = Component ISP):** Never force consumers to depend on things they do not use -> kills bloated `utils/` / `common/` dependency magnets.
   - **Tension Triangle:** Early projects prioritize **CCP + CRP** (develop-ability over reuse) and slide toward **REP** only as components mature. Never design component graphs **top-down on Day 0**; evolve them bottom-up as real change patterns appear (Ch. 14).
3. **Component Coupling & Main Sequence Metrics (Ch. 14: ADP, SDP, SAP):**
   - **ADP (Acyclic Dependencies):** Component graph MUST be a strict DAG (eliminates "Morning After Syndrome" and parallel multi-agent build breaks). Break cycles via **DIP** or extracting a new lower-level component.
   - **SDP (Stable Dependencies):** Depend in the direction of stability: $I = \frac{\text{Fan-out}}{\text{Fan-in} + \text{Fan-out}} \in [0, 1]$. For every edge $A \to B$, require $I(A) \ge I(B)$. Stability means *hard to move* (many dependents), NOT infrequent edits. Keep flexible components unstable ($I \approx 1$).
   - **SAP (Stable Abstractions):** Stable components MUST be abstract enough to extend without modification ($A = \frac{N_a}{N_c}$, calibrated polyglot-style for `interface` / `Protocol` / `ABC` / `trait` / `abstract class` / contract `type`).
   - **Main Sequence Distance ($D = |A + I - 1|$):** Keep components near the diagonal $(0,1) \leftrightarrow (1,0)$. Reject **Zone of Uselessness** ($I \approx 1, A \approx 1$: dead speculative AI interfaces) and **Volatile Zone of Pain** ($I \approx 0, A \approx 0$: concrete DB schemas or `utils/` everyone imports). *Volatility Exception:* Non-volatile concrete leaf primitives (`String`, `shared/kernel` `Money`/`Result`) are harmless at $(0, 0)$. Remember Uncle Bob's caution: **a metric is a sensor, not a god**.
4. **Plugin Asymmetric Immunity & True Encapsulation (Ch. 17 & Simon Brown Ch. 34):**
   - **Plugin Law:** Plugins and delivery surfaces depend strictly inward (`Plugin -> Core`, like ReSharper -> Visual Studio). Deleting a plugin must never break Core.
   - **Organization != Encapsulation:** Marking everything `public`/`export` collapses all 4 styles (`Layer`, `Feature`, `Ports & Adapters`, `Component`) into flat spaghetti. Use **Package by Component** with compiler visibility (`internal/`, `pub(crate)`, `package-private`, `internal` assemblies, `package.json` `exports`) and **ONE narrow explicit named facade** (`public.ts` / `api.py`) per component.
   - **Zero Barrel Poisoning & Zero Peripherique:** Forbid `export *` / `import *`, forbid intra-component imports through the component's own facade, forbid deep cross-component imports, and forbid outer delivery/web modules calling DB/persistence directly around the domain.

## Deterministic Decision Tree

```text
Step A - Component Placement & Cohesion (SRP + CCP + CRP):
  Adding a new module/helper - where does it live?
    |-- Serves 1 actor / changes with 1 capability? --> Private inside that screaming component (`src/<cap>/`).
    |-- Serves 2+ different actors who may diverge? --> Split by Actor (SRP) into separate modules/components;
    |                                                   do NOT share one mutable helper across actors!
    |-- Truly domain-universal, non-volatile leaf value (Money, Actor, Result) used by 2+ components?
                                                    --> `shared/kernel/` (0 outgoing deps, Volatility ~ 0).
                                                        NEVER create `utils/`, `helpers/`, or `common/`!

Step B - Cross-Component Dependency & Coupling Direction (ADP + SDP + SAP):
  Component A needs Component B:
    |-- Does B already depend on A (directly or transitively)?
    |     --> [ADP CYCLE!] Invert one edge via Core-owned Port/Domain Event, OR extract shared leaf.
    |-- Is A significantly more STABLE than B (I(A) < I(B))?
    |     --> [SDP VIOLATION!] Do NOT make stable A depend on volatile B! Invert via an abstract Port
    |         owned by A (or abstract contract component) so B plugs into A.
    |-- Otherwise --> Import ONLY B's narrow Public Facade (`B/public.ts` / `B/api.py`). Never deep-import!
```

## Closed-Loop Execution Workflow (Full Structure & Metrics Loop)

### Step 1: Map Topology & Compute Live Component Metrics (Feedforward)

Before creating folders, moving files, or adding cross-component imports, run BOTH:

```bash
# 1. Inspect Screaming Score, Component Facades, Dependency Graph & Single-Consumer Shared warnings:
python scripts/structure_harness.py map --root .

# 2. Compute Robert C. Martin's Part IV metrics (Fan-in, Fan-out, I, A, D, Zones, SDP edges):
python scripts/structure_harness.py metrics --root .
```

### Step 2: 5-Line Structure & Coupling Plan Gate (Mandatory Before Editing)

Write this 5-line contract before structural edits:

1. **Owning Component & Actor (SRP + CCP):** Which screaming component and actor own this change.
2. **Public Facade Surface (Ch. 34 Encapsulation):** Exact 1-3 named symbols exposed publicly vs. what stays private/`internal`.
3. **Cohesion & CRP Check:** Confirm no unrelated consumers are dragged in and no single-consumer code is dumped into `shared/` or `utils/`.
4. **Coupling Direction Check (ADP + SDP + SAP):** Confirm zero component cycles, zero `Stable -> Unstable` inversions, and no dead abstractions (`Zone of Uselessness`) or volatile concrete magnets (`Zone of Pain`).
5. **Plugin / Delivery Isolation (Ch. 17):** Confirm web routes and optional integrations plug *into* the component facade (zero Peripherique bypass).

### Step 3: Implement Deep, Encapsulated Components

- Expose a narrow named facade (`public.ts` / `api.py` / `lib.rs` / Go root package); mark implementations private / `internal` / package-private.
- Use direct sibling imports inside a component (never import your own facade).
- Prefer **Deep Modules** (narrow facade hiding rich internal policy + persistence) over shallow pass-through wrappers.

### Step 4: Verify With Dual Sensors (Computational + Inferential)

**A. Computational Sensor (12 Deterministic Rules + Quantitative Metrics):**

```bash
# 1. Run 12 deterministic Screaming, Cohesion, Coupling (ADP/SDP/SAP), Plugin & Encapsulation checks:
python scripts/structure_harness.py check --root . --changed-only

# 2. Re-check I/A/D table to confirm D stayed healthy and no new SDP inversions appeared:
python scripts/structure_harness.py metrics --root .
```

For brownfield repos, snapshot legacy debt via `--write-baseline .structure-baseline.json` and enforce `--baseline .structure-baseline.json`. Also run stack-native tools when configured (`Sheriff`, `Tach`, `Spring Modulith`, `ArchUnit`, Go `internal/`).

**B. Inferential Sensor (Semantic Review):**
Check the 6-point rubric in `references/06-structure-harness-metrics-and-enforcement.md`: 5-Second Screaming Test, Actor SRP split, CCP change-coupling check, Volatility check on any low-`I`/low-`A` component, Plugin Deletion Immunity, and native compiler visibility.

### Step 5: Steer (Lock Into Compiler & Hooks)

Install `assets/hooks/claude-posttooluse-structure-hook.json` or `assets/hooks/pre-commit-structure-check.sh` plus your stack's native encapsulation config (`assets/sheriff.clean-arch.config.ts`, `assets/tach.clean-arch.toml`, `assets/spring-modulith-verify.java`, `assets/archunit-component-metrics.java`).

## Anti-Rationalization Table (Hard Stops)

| Tempting Agent Rationalization | Why It Is False | Required Action |
| :--- | :--- | :--- |
| "Let me scaffold 12 empty component packages up front on Day 0 so the architecture looks clean." | Uncle Bob (Ch. 14): component dependency graphs CANNOT be designed top-down; premature splits create cycles and dead packages. | Evolve components bottom-up from real use cases, CCP closure, and actor boundaries. |
| "I'll create a `contracts/` package full of speculative `I*` interfaces for future plugins." | Lands straight in the **Zone of Uselessness** ($I \approx 1, A \approx 1$) - dead abstraction AI slop. | Create abstractions ONLY when concrete stability or volatility demands DIP (SDP/SAP). |
| "I'll put this helper in `src/utils/` or `src/common/` so any module can import it." | Violates **CRP** and creates a **Volatile Zone of Pain** dependency magnet + merge-conflict hotspot. | Keep private inside its owning component; promote to `shared/kernel/` only for non-volatile leaf types with 2+ consumers. |
| "Orders (stable) just needs one tiny function from the new experimental promo module (unstable)." | Violates **SDP** ($I_{\text{src}} < I_{\text{dst}}$): now the volatile promo module becomes rigid and hard to change! | Invert via an abstract Port owned by `orders` so `promo` plugs into `orders`. |
| "Payroll and HR both compute `regularHours()`, so I'll merge them into one shared method." | Violates **Actor-based SRP** (Ch. 7): Accidental Duplication across CFO and COO actors breaks HR when CFO tweaks payroll! | Separate by Actor; duplicate intentionally across distinct actor boundaries if rules can diverge. |
| "I'll add `export * from './...'` in every folder's `index.ts` and keep all classes `public`." | Breaks Simon Brown Ch. 34 Encapsulation, leaks internals, kills tree-shaking, and breeds circular deps. | Use ONE explicit named facade (`public.ts`) per component; hide internals with compiler visibility. |

## Reference Map (Load Selectively On Demand)

- **Ch. 21 Screaming Architecture, Ch. 7 Actor-Based SRP, Thin Delivery Shells (Next.js/FastAPI/Go), CodeScene 2026 Token Locality:** `references/01-screaming-srp-and-agent-locality.md`
- **Ch. 12-13 Component Cohesion Deep Dive: REP, CCP, CRP, Tension Triangle, Monorepo Granularity & AI Context Economics:** `references/02-component-cohesion-rep-ccp-crp.md`
- **Ch. 14 Component Coupling & Quantitative Metrics: ADP, Top-Down Fallacy, SDP ($C_a, C_e, I$), SAP ($N_a, N_c, A$), Main Sequence ($D$), Zone of Pain/Uselessness, Polyglot Calibration:** `references/03-component-coupling-adp-sdp-sap-metrics.md`
- **Ch. 17 Plugin Asymmetric Immunity & Simon Brown Ch. 34 Missing Chapter (4 Styles, Organization vs. Encapsulation, Peripherique, Compiler Visibility Across 6 Languages):** `references/04-plugin-immunity-and-missing-chapter-encapsulation.md`
- **Narrow Named Facades vs. Barrel Poisoning, 12 AI Structural & Component Slop Anti-Patterns, Failure-Mode Table & Brownfield Strangler Playbook:** `references/05-ai-structural-slop-barrels-and-migration.md`
- **2x2 Control Matrix, `structure_harness.py` (`map`/`metrics`/`check`), Sheriff / Tach / Spring Modulith / ArchUnit Metrics & 6-Point Inferential Rubric:** `references/06-structure-harness-metrics-and-enforcement.md`
- **Starter contracts, Sheriff/Tach/Spring Modulith/ArchUnit configs, hooks, and runnable self-tests/evals:** `assets/` and `evals/`
