# Reference 02: Deep Dive on Discovery Gates 1 through 4

This reference explains the subtle architectural mechanics behind Gates 1 to 4 — the distinctions that separate an honest, product-native topology from a generic textbook template (or a borrowed pattern copied from another case study).

---

## Gate 1 Deep Dive: Stereotype Forensics

A stereotype is not "a bad pattern." A stereotype is **an unexamined pattern applied before proving the product's tension demands it.** That applies equally to classic industry boilerplate *and* to sophisticated topologies borrowed from this skill's own case studies.

### How Stereotypes Disguise Themselves

| Stereotype | Surface Appeal | Subtle Hidden Failure Mode | When It Is Honestly Valid |
| --- | --- | --- | --- |
| **`src/features/*` (Vertical Slices)** | Clean, familiar, easy to explain to juniors. | When one "feature" is actually a live remote engine or sovereign ledger with completely different lifecycle and concurrency rules, it swallows 70% of the codebase and forces illegal cross-feature imports. | Wide, shallow request-driven products where every domain shares the same static lifecycle (resource consoles, admin panels, standard B2B SaaS). |
| **Standard 2-Tier Monorepo (`apps/` + `packages/`)** | Industry default in Turborepo/pnpm starter kits. | (a) Unnecessary nesting on a single-deployable repo. (b) When two binaries share rich domain code, putting it in `apps/a` blocks `apps/b`, while pushing it into `packages/` destroys zero-domain purity. | Multiple distinct runnable apps sharing *only* a pure design system, lint configs, and generic zero-domain utilities. |
| **Clean / Hexagonal Root (`domain/`, `application/`, `infrastructure/`, `presentation/`)** | Sounds rigorous and enterprise-grade. | Splits every single product capability horizontally across four top-level folders; hides whether the product has multiple targets, volatile connectors, or distinct execution modes. | Pure backend services whose #1 structural pressure is swapping persistence/transport adapters beneath a single cohesive domain. |
| **Borrowed Multi-Tier Reference Layouts (e.g., blindly copying `platform/` + `collaboration/` + `runtime/` OR `capabilities/`)** | Looks "senior" and battle-tested after seeing a famous AI workspace or dual-binary IDE succeed with it. | Creates empty or forced boundaries, awkward indirection, and vocabulary mismatch when the target product does NOT have those exact tensions (e.g., forcing `runtime/` onto a multi-binary tool that only needed `capabilities/`, or forcing `capabilities/` onto a single-surface web app). | **ONLY** when the exact underlying tensions are `[OBSERVED]`/`[USER-CONFIRMED]` AND no simpler or more product-native tier structure resolves them. |
| **Abstract System Splits (`system1/`, `system2/`, `core-a/`, `core-b/`)** | Mirrors early whiteboard sketches. | Communicates zero product meaning to newcomers and falsely implies disconnected products when there is one unified experience. | Never valid as final repository folder names. Replace with honest, product-native ontological names derived from this product's domain and tensions. |

---

## Gate 2 Deep Dive: Product Ontology & Structural Tensions

To discover topology, ignore the tech stack for five minutes and interrogate **what kind of reality the software models**. Most products have **1 to 3 dominant tensions** — never try to force a product to exhibit all of them.

### Tension A: Epistemological Honesty ("We Don't Know"-Driven Development)

Many multi-target architectures fail because they make **premature ownership predictions** ("this feature belongs to Binary A; that feature belongs to Binary B"). When the product shifts six months later and both targets need the same workflow, the architecture fights the team.

- **True Ownership Uncertainty** happens when:
  1. Two or more runnable binaries/targets exist (or are confirmed).
  2. Domain functions migrate between targets or get composed differently per target (e.g., full GUI vs. headless companion vs. CLI).
- **The Structural Answer:** Stop organizing by *who owns it* and organize by *what it does* (a domain-capability tier whose modules have zero awareness of their host target). Each runnable entry point becomes a thin composition menu that selects only the capabilities it needs and boots.
- **Subtle Distinction (Honesty vs. Indecision):** `"We don't know"-driven` does NOT mean dumping everything into `shared/`. Every module still has a crisp single responsibility, strict public contract, and zero awareness of which target hosts it. And if only ONE binary exists forever, **do not add this indirection**.

### Tension B: Inversion of Control (Who Owns Time?)

This distinction only matters when a single product mixes request-driven screens with a living autonomous process (remote VM, AI agent, game/canvas loop, streaming worker, robotics/hardware controller).

Compare two fundamentally different **modes of existence**:

| Dimension | Mode 1: Request-Driven / Static State | Mode 2: Autonomous / Live Process |
| --- | --- | --- |
| **Who is in control?** | **The user/caller.** A request, click, or form submit triggers a state transition. | **The process.** Time passes and state changes continuously even with zero user input. |
| **Where does state come from?** | Derived from fetched database records (REST/GraphQL/queries). | Mirrored continuously from a living remote machine, worker daemon, hardware stream, or local simulation loop. |
| **What happens when nothing clicks?** | Nothing changes. The system is quiet. | Logs stream, simulations tick, background tasks mutate state, connections drop and reconnect. |
| **Lifecycle & Blast Radius** | Exists permanently whether 0 or 10,000 live instances are running. | Born when a process starts; detaches or dies when the process terminates. |
| **Best Internal Discipline** | Isolated vertical slices (easy to scale with juniors). | Explicit state machines, stream fan-out, and lifecycle-managed adapters. |

**When this tension is absent:** If the entire product is Mode 1 (request-driven CRUD), you do **not** need a live-process tier or a split between static and live modes.

### Tension C: Multi-Party Contention (Covered in depth in Reference 03)

Only when two or more actors (humans, background jobs, AI agents) touch the same live state concurrently, ask whether their actions are **read-only**, **commutative**, or **non-commutative** (see `references/03-hidden-boundaries-and-sync.md`). If the product is single-actor, skip this tension cleanly.

### Tension D: Immutable Invariant Core & Global Veto

In fintech ledgers, compilers, security policy engines, or medical dosing systems, **correctness outranks feature velocity**.

- If a product screen or endpoint can directly mutate a ledger balance or bypass a safety check, a single bug corrupts core invariants.
- **The Structural Answer:** Elevate the invariant core to a sovereign depth-1 tier (named after the product's core reality — e.g., `ledger/`, `compiler-ir/`, `policy-engine/`). Upper workflows submit *typed intents* only; only the sovereign tier validates invariants and commits state.

### Tension E: Blast-Radius & Churn Asymmetry

When volatile external integrations (dozens of third-party APIs, payment rails, scraping targets) or spike-heavy execution workers fail and change weekly while configuration and control logic must stay rock-solid, separating the volatile boundary into its own depth-1 tier (e.g., `connectors/`, `rails/`, `workers/`) prevents third-party churn from destabilizing the core.

### Tension F: Horizontal Domain Scale & Low-Friction Simplicity

For many healthy SaaS apps, internal portals, and business systems, the dominant tension is simply **shipping independent business domains cleanly with low onboarding friction**. Here, clean vertical slices (or modular monolith boundaries) plus a thin neutral substrate is the honest, optimal architecture — adding exotic tiers only slows the team down.

---

## Gate 3 Deep Dive: One-Question-Per-Tier Calculus & Zero-Domain Purity

### The 5-Second Placement Test

Every top-level folder must pass the **5-Second Placement Test**: hand a new engineer a random new module for this product and ask where it goes using ONLY the Tier Contract Matrix.

- **Pass:** Every engineer on the team picks the exact same tier immediately.
- **Fail:** Two engineers argue whether it belongs in `core/`, `shared/`, or another tier. That argument is a **topology defect**, not a team communication issue.

### The Tier Rent Test (Enforcing Minimality)

Before locking any depth-1 folder into the tree, ask:
> *"If we deleted this tier and folded its contents into a neighbor, what specific architectural invariant or team workflow breaks today?"*

- If you have a concrete breakage (e.g., *"the neutral UI package gets polluted with business auth state"*, *"a broken HubSpot SDK crashes the scheduler"*, *"Binary B cannot reuse editing without importing Binary A"*), the tier **earns its rent**.
- If the answer is vague (*"it feels cleaner"* or *"we might need it next year"*), **cut the tier**.

### Writing Sharp Tier Questions (Diverse Cross-Domain Examples)

Weak questions describe *technology* or *size* ("Is this a React hook?", "Is this used in more than two places?").
Sharp questions describe *ontology, lifecycle, or knowledge boundaries* — tailored to each product's own tiers:

- *Example (Dual-Binary Tool — `capabilities/`):* "Does this deliver a cohesive domain function that any binary can consume without knowing its host?"
- *Example (Regulated Ledger — `ledger-core/`):* "Does this enforce double-entry accounting invariants and commit authoritative balance postings?"
- *Example (Data Ingestion — `connectors/`):* "Does this translate between one external third-party vendor API and our internal record contract?"
- *Example (Cloud Console — `domains/`):* "Does this own the end-to-end CRUD lifecycle of one independent cloud resource vertical?"
- *Example (Any Neutral Substrate — `packages/`, `primitives/`, `design-system/`, `building-blocks/`):* "Does this have zero knowledge of our product domain?"

### The Zero-Domain Purity Audit (Protecting the Neutral Substrate)

Whatever your repo names its neutral substrate (`packages/`, `libs/`, `primitives/`, `design-system/`, `building-blocks/`), it is always the first tier to rot. Domain concepts sneak in through three subtle backdoors:

1. **The "Convenient Hook / Helper" Backdoor:** Putting `useCurrentTenant()` or `calculateSubscriptionTax()` inside neutral `hooks/` or `utils/` because two modules use it.
   - *Fix:* Put generic mechanics (state/query/event primitives) in the neutral substrate, and keep domain logic inside its owning domain tier (or expose a narrow typed boundary contract).
2. **The "Analytics / Auth Wrapper" Backdoor:** Embedding product-specific analytics event names (`trackCheckoutCompleted`) or tenant permission checks directly inside a pure `ui/Button` primitive.
   - *Fix:* Keep UI primitives 100% pure (`onClick` only). Compose domain tracking outside the neutral UI layer.
3. **The "Shared Types" Dumping Ground:** Creating a global `types/` folder holding every internal business entity (`User`, `Invoice`, `PipelineJob`, `Order`). Once every tier imports `types/`, every tier becomes transitively coupled to every internal refactor.
   - *Fix:* Place ONLY narrow, versioned **cross-tier boundary contracts** in a dedicated contracts module. Keep internal tier models private to their tier.

**The Open-Source Extraction Test:** For any module inside your neutral substrate, ask: *"Could we open-source this folder tomorrow to a hospital software team or an e-commerce team without stripping out our business terms?"* If the answer is no, it does not belong in the neutral substrate (with the sole explicit exception of a thin, narrowly scoped boundary-contracts module if peer tiers exchange typed envelopes).

---

## Gate 4 Deep Dive: First-Class Citizen Inversion Audit

Technical difficulty creates a strong cognitive bias: engineers treat the hardest thing to build (networking, workers, renderers, storage engines) as the top of the hierarchy, and bury the product's defining differentiator or highest-churn seam as a depth-2 subfolder inside it.

### How to Catch a Buried First-Class Citizen

Run this exact three-step check on your draft tree:

1. **List every depth-2 folder** inside your most complex technical tier.
2. **Run the Identity & Risk Removal Test** on each one: *"If we deleted this subfolder, would the product lose its defining identity, or would external breakage leak directly into the core?"*
   - *Example (Data Ingestion draft):* Burying `connectors/` inside `execution-plane/` hides the highest-churn boundary in the system and couples third-party SDK breakage directly into the scheduler.
   - *Example (Regulated Fintech draft):* Burying `compliance/` inside `products/transfers/` lets a single feature bypass global KYC/AML veto checks.
   - *Example (Collaborative Live Workspace draft):* Burying `collaboration/` inside a VM connection layer treats teamwork as a plugin to a socket manager instead of the product's primary purpose.
3. **Run the Direction-of-Service Test:** *"Does A serve B, or does B serve A?"*
   - If the outer technical layer exists solely as infrastructure serving an inner defining purpose, **invert them**: promote the defining purpose to depth 1 and keep the technical infrastructure as a clearly bounded substrate.
   - **Equally important:** If every depth-2 folder genuinely *is* an internal implementation detail of its parent tier, **do not invert anything**. Keep the tree simple.

### The Depth-1 Readability Test

Hide every file below depth 1 and show ONLY the top-level directory names to a senior engineer who has never heard of the company:

- **Failing depth-1:** `src/`, `components/`, `hooks/`, `utils/`, `services/`, `types/` -> Could be literally any app on earth. Zero ontological signal.
- **Passing depth-1 (Focused Modular Monolith — 3 tiers):** `app/`, `modules/`, `building-blocks/` -> Immediately signals clean, low-friction isolated business modules with a pure shared substrate.
- **Passing depth-1 (Multi-Binary Tool — 3 tiers):** `apps/`, `capabilities/`, `packages/` -> Immediately signals multi-target capability composition with zero-domain shared primitives.
- **Passing depth-1 (Data Pipeline — 5 tiers):** `apps/`, `control-plane/`, `execution-plane/`, `connectors/`, `packages/` -> Immediately signals blast-radius separation between config, execution, and volatile third-party connectors.
- **Passing depth-1 (Fintech Core — 6 tiers):** `surfaces/`, `products/`, `ledger-core/`, `compliance/`, `rails/`, `packages/` -> Immediately signals sovereign ledger invariants and compliance veto across delivery channels.

Notice that **no two passing topologies share the same folder set**, and **fewer tiers win whenever the tensions are simpler**.
