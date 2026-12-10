# Reference 02: Deep Dive on Discovery Gates 1 through 4

This reference explains the subtle architectural mechanics behind Gates 1 to 4 - the distinctions that separate an honest, product-native topology from a generic textbook template.

---

## Gate 1 Deep Dive: Stereotype Forensics

A stereotype is not "a bad pattern." A stereotype is **an unexamined pattern applied before proving the product's tension demands it.**

### How Stereotypes Disguise Themselves

| Stereotype | Surface Appeal | Subtle Hidden Failure Mode | When It Is Honestly Valid |
| --- | --- | --- | --- |
| **`src/features/*` (Vertical Slices)** | Clean, familiar, easy to explain to juniors. | When one "feature" (`features/workspace`) is actually a live remote OS/engine with WebSockets, state machines, and multiplayer arbitration, it swallows 70% of the codebase, leaks connections into the router, and forces cross-feature imports (`features/billing` -> `features/workspace`). | Wide, shallow CRUD products where every domain has the same static lifecycle (resource consoles, admin panels, standard B2B SaaS). |
| **Standard 2-Tier Monorepo (`apps/` + `packages/`)** | Industry default in Turborepo/pnpm starter kits. | When two binaries share rich domain capabilities, putting them in `apps/a` blocks `apps/b`, while moving them into `packages/` destroys zero-domain purity and turns `packages/` into an unmaintainable tangle of business logic and UI primitives. | Multiple unrelated apps sharing only a design system, ESLint config, and generic utility libs. |
| **Clean / Hexagonal Root (`domain/`, `application/`, `infrastructure/`, `presentation/`)** | Sounds rigorous and enterprise-grade. | Splits every single product capability horizontally across four top-level folders; hides whether the product has live processes, multiple binaries, or real-time authority seams. | Pure backend microservices whose #1 structural pressure is swapping persistence/transport adapters beneath a single cohesive domain. |
| **Blind `capabilities/` Everywhere** | Feels modern and flexible after seeing a dual-binary IDE succeed with it. | Adds workspace/package indirection, versioning overhead, and artificial boundaries to a single-surface CRUD app whose ownership is 100% fixed. | Products with genuine design-time ownership uncertainty across multiple binaries, surfaces, or deployment targets. |
| **Abstract System Splits (`system1/`, `system2/`, `core-a/`, `core-b/`)** | Mirrors early whiteboard sketches. | Communicates zero product meaning to newcomers and falsely implies two separate products when there is one unified user experience with shared authority rules. | Never valid as final repository folder names. Replace with honest ontological names (`platform/`, `collaboration/`, `runtime/`, `engine/`). |

---

## Gate 2 Deep Dive: Product Ontology & Structural Tensions

To discover topology, ignore the tech stack for five minutes and interrogate **what kind of reality the software models**.

### Tension A: Epistemological Honesty ("We Don't Know"-Driven Development)

Most architectures fail because they make **premature ownership predictions** ("this feature belongs to the Desktop app; that feature belongs to the Agent host"). When the product shifts six months later and both binaries need the terminal or file tree, the architecture fights the team.

- **True Ownership Uncertainty** happens when:
  1. Two or more runnable binaries/targets exist (or are confirmed).
  2. Features migrate between targets or get composed differently per target (e.g., full IDE vs. headless companion vs. CLI).
- **The Structural Answer:** Stop organizing by *who owns it* and organize by *what it does* (`capabilities/`). The `apps/` tier becomes a thin composition menu: each binary wakes up, imports the capabilities it needs, and boots. Zero negotiation, zero extraction refactors.
- **Subtle Distinction (Honesty vs. Indecision):** `"We don't know"-driven` does NOT mean dumping everything into `shared/`. Every folder in `capabilities/` still has a crisp single responsibility, strict public contract, and zero awareness of which `app/` is hosting it.

### Tension B: Inversion of Control (Who Owns Time?)

This is the single most frequently missed distinction in modern AI, IDE, gaming, robotics, and streaming web apps.

Compare two fundamentally different **modes of existence** inside the exact same browser window:

| Dimension | Mode 1: Existence Without a Process (Static Platform) | Mode 2: Existence Inside a Process (Live Runtime) |
| --- | --- | --- |
| **Who is in control?** | **The user.** You click, submit a form, or navigate; the UI responds. | **The process.** Time passes and state changes even while your hands are off the keyboard. |
| **Where does state come from?** | Derived from fetched database records (REST/GraphQL/React Query). | Mirrored continuously from a living remote machine, worker, or local simulation engine. |
| **What happens when nothing clicks?** | Nothing changes. The screen is quiet. | Logs stream, agents plan and execute commands, files mutate, heartbeats tick, connections drop and reconnect. |
| **Lifecycle & Blast Radius** | Exists permanently whether 0 or 10,000 sessions are running. | Born when a process starts; dies (or detaches) when the process terminates. |
| **Best Internal Discipline** | Standard vertical slices (infinitely scalable with juniors). | Explicit state machines (`ConnectionMachine`, `ProcessMirrorMachine`), stream fan-out, and viewport adapters. |

**Why hiding Mode 2 inside `features/workspace/` fails:**
It tricks developers into treating a living machine like a CRUD page. Soon, React component unmounts kill WebSockets, global state caches overwrite live terminal buffers, and juniors editing billing accidentally share context providers with the live VM connection. Giving each mode its own honest tier makes the boundary physically visible.

### Tension C: Multi-Party Contention (Covered in depth in Reference 03)

Ask: When two or more actors (humans, background jobs, AI agents) touch the same live state, are their actions **read-only**, **commutative**, or **non-commutative**? (See `references/03-hidden-boundaries-and-sync.md` for full mechanics.)

### Tension D: Immutable Invariant Core & Global Veto

In fintech ledgers, compilers, security policy engines, or medical dosing systems, **correctness outranks feature velocity**.

- If `products/payouts/` can directly write a balance column, a single junior PR can corrupt accounting invariants.
- **The Structural Answer:** Elevate the invariant core (`ledger-core/`, `compiler-ir/`, `compliance/`) to a sovereign depth-1 tier. Product workflows may only submit *typed intents*; only the sovereign tier can validate invariants and commit state.

---

## Gate 3 Deep Dive: One-Question-Per-Tier Calculus & Zero-Domain Purity

### The 5-Second Placement Test

Every top-level folder must pass the **5-Second Placement Test**: hand a new engineer a random new module (e.g., "Playbook version diff viewer", "WebSocket reconnect backoff timer", "Driver wheel handoff banner", "Reusable accessible Tooltip") and ask where it goes using ONLY the Tier Contract Matrix.

- **Pass:** Every engineer on the team picks the exact same tier immediately.
- **Fail:** Two engineers argue whether it belongs in `core/`, `shared/`, or `runtime/`. That argument is a **topology defect**, not a team communication issue.

### Writing Sharp Tier Questions

Weak questions describe *technology* or *size* ("Is this a React hook?", "Is this used in more than two places?").
Sharp questions describe *ontology, lifecycle, or knowledge boundaries*:

- `platform/`: *"Does this exist independently with zero running processes?"*
- `collaboration/`: *"Does this govern humans and agents working together inside a live context?"*
- `runtime/`: *"Does this solely keep the live process connected, mirrored, and observable without product/team rules?"*
- `capabilities/`: *"Does this deliver a cohesive domain function that any binary can consume without knowing its host?"*
- `packages/`: *"Does this have zero knowledge of our product domain?"*

### The Zero-Domain Purity Audit (Protecting `packages/`)

The `packages/` (or neutral substrate) tier is always the first tier to rot. Domain concepts sneak in through three subtle backdoors:

1. **The "Convenient Hook" Backdoor:** Putting `useCurrentWorkspace()` or `useSessionCredits()` inside `packages/hooks/` because multiple tiers read it.
   - *Fix:* Put the generic hook mechanics or typed event-bus primitive in `packages/`, and keep domain-specific hooks inside their owning tier (or expose a narrow neutral authority contract in `packages/sync/`).
2. **The "Analytics / Auth Wrapper" Backdoor:** Embedding product-specific analytics event names (`trackDevinSessionStarted`) or tenant permission checks directly inside a `packages/ui/Button.tsx` primitive.
   - *Fix:* Keep UI primitives 100% pure (`onClick` only). Compose domain tracking outside `packages/ui/`.
3. **The "Shared Types" Dumping Ground:** Creating `packages/types/` holding every domain entity (`User`, `BillingPlan`, `AgentPlan`, `VMStatus`). Once every tier imports `packages/types/`, every tier becomes transitively coupled to every schema change.
   - *Fix:* Only place **cross-tier contract envelopes** (narrow, versioned boundary DTOs or authority events) in a dedicated neutral contract package (e.g., `packages/contracts/` or `packages/sync/`). Keep internal tier types private to their tier.

**The Open-Source Extraction Test:** For any package inside `packages/`, ask: *"Could we open-source this folder tomorrow to a hospital software team or an e-commerce team without stripping out our business terms?"* If the answer is no, it does not belong in neutral `packages/` (with the single explicit exception of a thin, narrowly scoped `contracts/` or `sync/` boundary envelope layer if used).

---

## Gate 4 Deep Dive: First-Class Citizen Inversion Audit

Technical difficulty creates a strong cognitive bias: engineers treat the hardest thing to build (e.g., VM streaming, WebSockets, vector rendering, database replication) as the top of the hierarchy, and treat the human purpose as a subfolder inside it.

### How to Catch a Buried First-Class Citizen

Run this exact three-step check on your draft tree:

1. **List every depth-2 folder** inside your most complex technical tier.
2. **Run the Identity Removal Test** on each one: *"If we deleted this subfolder, what would remain?"*
   - Example (Devin draft): If you delete `collaboration/` from `runtime/`, what remains is just a remote terminal + chatbot. The product's defining differentiator as a *team engineering workspace* vanishes.
   - Example (Ingestion platform draft): If you delete `connectors/` from `execution-plane/`, you lose the highest-churn boundary in the entire system and couple third-party SDK breakage directly into the DAG runner.
3. **Run the Direction-of-Service Test:** *"Does A serve B, or does B serve A?"*
   - Does `collaboration/` exist to serve `runtime/`? **No.** Nobody collaborates so a WebSocket can feel useful.
   - Does `runtime/` exist to serve `collaboration/`? **Yes.** The VM connection, state mirror, and stream broadcast exist so humans and agents can observe, edit, and arbitrate work together.
   - **Action:** Invert them. Make `collaboration/` the first-class tier, and place `runtime/` as the substrate tier beneath/beside it (so `collaboration/` may import `runtime/`, while `runtime/` is constitutionally prohibited from knowing anything about teams, roles, or driver authority).

### The Depth-1 Readability Test

Hide every file below depth 1 and show ONLY the top-level directory names to a senior engineer who has never heard of the company:

- **Failing depth-1:** `src/`, `components/`, `hooks/`, `utils/`, `services/`, `types/` -> Could be literally any app on earth. Zero ontological signal.
- **Passing depth-1 (Dual-Binary IDE):** `apps/`, `capabilities/`, `packages/` -> Immediately signals multi-target capability composition.
- **Passing depth-1 (Devin-style Workspace):** `apps/`, `platform/`, `collaboration/`, `runtime/`, `packages/` -> Immediately signals SaaS management + multiplayer agent collaboration sitting atop a live process runtime.
- **Passing depth-1 (Fintech Core):** `surfaces/`, `products/`, `ledger-core/`, `compliance/`, `rails/`, `packages/` -> Immediately signals sovereign ledger invariants and compliance veto across multiple delivery channels.
