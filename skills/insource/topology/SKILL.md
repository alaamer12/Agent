---
name: topology
description: Discover, stress-test, and enforce a project's root folder topology and top-level architectural tiers directly from the product's ontological nature rather than applying boilerplate stereotypes (features/, modules/, Clean Architecture, or generic monorepo splits). Enforces a strict Zero-Assumption Protocol (inspects existing repositories first, tags every claim as [OBSERVED], [USER-CONFIRMED], or [UNVERIFIED], and blocks finalizing until critical unknowns are confirmed), uncovers subtle hidden seams between tiers (live authority sync channels, non-commutative intent arbitration vs CRDT, control-flow inversion, lifecycle handoffs, and zero-domain purity), audits hidden first-class citizens, and produces an enforceable Topology ADR with static boundary rules. Use when designing a new repository or monorepo layout, deciding top-level folder structure, refactoring messy root directories, splitting apps/packages/capabilities/runtime/platform/collaboration/engine tiers, or when asked "how should we structure this project?" or /topology. Do not use for file-internal code style, component CSS styling, SQL table schema design, or low-level algorithm implementation.
---

# Topology

Discover a project's root directory topology from the honest ontological nature of the product itself, rather than pasting a familiar architecture template onto it.

Structure is **discovered, not applied**. Two products written in the exact same stack can demand completely different top-level tiers because their underlying structural tensions, lifecycles, authority flows, and concurrency rules differ. Conversely, forcing a clever topology borrowed from another product onto a simple CRUD app is just another stereotype.

## When to Use

- Designing the root folder layout or monorepo workspace structure for a new product (**Greenfield**)
- Auditing or refactoring an existing repository whose top-level folders have become bloated, ambiguous, leaky, or painful to scale (**Brownfield**)
- Deciding how to partition multiple runnable targets (web, desktop, CLI, mobile, background workers, browser extensions) without duplicating domain logic or polluting shared primitives
- Untangling hidden couplings between static product screens (billing, settings, teams) and live autonomous processes (remote VMs, AI agents, real-time multiplayer engines, streaming workers)
- Converting an informal directory layout into binding tier contracts, `AGENTS.md` governance rules, and CI-enforced import boundaries

## When Not to Use

- Component-internal patterns, CSS/design-system implementation, or single-file refactoring
- Database table normalization, SQL migrations, or wire-format API schema design
- Building a feature inside an already settled, healthy topology (unless the new feature violates an existing tier's defining question)

## Mandatory Reference Map

Load these references progressively as you enter each phase. Do not guess from memory when a reference defines the exact checks:

- **Phase 0 (Inspect & Verify):** Read `references/01-anti-assumption-protocol.md` and `assets/confirmation-brief-template.md`
- **Gates 1 to 4 (Ontology & Tiers):** Read `references/02-discovery-gates-deep-dive.md` and `references/04-case-studies.md`
- **Gates 5 & 6 (Hidden Seams, Sync & Concurrency):** Read `references/03-hidden-boundaries-and-sync.md`
- **Gate 7 (Adversarial Stress-Testing):** Read `references/05-stress-test-bank.md`
- **Deliverable & Enforcement:** Read `references/06-enforcement-and-migration.md` and `assets/topology-adr-template.md`

---

## Core Rule: The Zero-Assumption Protocol

An architectural topology built on silent guesses looks clean on paper and collapses in month two. You are strictly prohibited from assuming unstated product facts or asking blind questions that the workspace already answers.

Read `references/01-anti-assumption-protocol.md` for the full forensic inspection checklist and the list of 10 forbidden silent assumptions.

### Step 1: Forensic Inspection First (Before Asking Anything)

- **Brownfield (existing repository):** Inspect the workspace before speaking. Read the root directory tree (depth 1-3), workspace manifests (`package.json`, `pnpm-workspace.yaml`, `turbo.json`, `nx.json`, `Cargo.toml`, `go.mod`, `pyproject.toml`, `.sln`/`.csproj`), all runnable entry points (`apps/`, `cmd/`, `services/`, binaries), shared packages (`packages/`, `libs/`, `shared/`), real-time/process signals (WebSockets, SSE, workers, VMs, CRDT libs, queues, IPC), and existing docs (`AGENTS.md`, `README.md`, ADRs).
- **Greenfield (new product):** Read every provided PRD, architecture note, sketch, or conversation context first and extract all explicit constraints.

### Step 2: Maintain an Explicit Evidence Tag on Every Structural Fact

Every premise that influences your tier design must carry one of three tags:

- **`[OBSERVED]`** - Directly verified from repository files, manifests, imports, or explicit statements in the user's prompt. Never ask the user to re-state an `[OBSERVED]` fact unless it contradicts another signal.
- **`[USER-CONFIRMED]`** - A hypothesis or unknown that the user explicitly confirmed or corrected in this session.
- **`[UNVERIFIED]`** - A tier-shaping dimension with zero or ambiguous evidence (for example: whether a second binary/CLI is planned, whether multiple humans share one live agent session, whether billing revocation must kill active processes immediately, or whether junior developers need isolated vertical lanes).

### Step 3: Mandatory Confirmation Checkpoint (Hard Stop)

Before finalizing any root directory tree or Topology ADR, present a concise **Confirmation Brief** using `assets/confirmation-brief-template.md`:

1. Summarize what you `[OBSERVED]` (proving you read the project).
2. State your inferred structural hypotheses clearly so the user can quickly confirm or correct them instead of answering generic essay questions.
3. List ONLY genuine `[UNVERIFIED]` blocking unknowns.

**Hard Stop Rule:** Do NOT invent tiers, assume single-user vs. multiplayer, assume single-binary vs. multi-binary, or assume real-time vs. eventual sync silently. If any tier-shaping dimension is `[UNVERIFIED]`, pause at the Confirmation Brief and wait for the user's confirmation. Only skip the pause if the user explicitly tells you to proceed with stated assumptions, in which case every unconfirmed item must be visibly flagged `[ASSUMED - NEEDS VALIDATION]` in the final ADR.

---

## The 7 Discovery Gates

Execute all seven gates strictly in order. Never jump straight to drawing an ASCII folder tree.

### Gate 1: Ban Stereotypes and Expose Borrowed Habits

Reject default directory names (`features/`, `modules/`, `common/`, `utils/`, `helpers/`, `shared/`, `system1/`, `system2/`, `core/`, Clean/Hexagonal horizontal folders, or blindly copying `capabilities/` from another repo) until the product's own tensions justify them.

- A familiar pattern is only valid if you can prove **why** it fits this product's exact ontology and **what** breaks if you remove it.
- Vertical slices (`domains/` or `features/`) are completely valid for wide, shallow CRUD products (such as cloud resource portals), because they are derived honestly rather than chosen by reflex.
- Copying `capabilities/` into a single-surface web app with stable ownership is just as much a stereotype as dumping a live VM runtime into `features/workspace/`.

### Gate 2: Extract Product Ontology and Dominant Structural Tensions

Ask what the product fundamentally *is* beneath its UI chrome. Identify which of these structural tensions actually exist (and watch for combinations or novel tensions):

1. **Ownership Uncertainty ("We Don't Know"-Driven):** Multiple runnable targets/binaries exist (or are confirmed on the roadmap), and at design time you cannot reliably predict which target will own which domain capability.
2. **Inversion of Control (Who Owns Time?):** Part of the product is user-driven static CRUD (user clicks -> UI fetches/mutates data), while another part mirrors a living autonomous process (remote VM, AI agent, game/canvas loop, streaming worker, hardware device) that advances state on its own clock while the UI follows.
3. **Multi-Party Contention (Observation vs. Merge vs. Arbitration):** Multiple humans and/or autonomous agents operate concurrently on the same live context. Distinguish carefully between broadcast observation, commutative data edits (where CRDT/OT works), and non-commutative intents (where CRDT fails and explicit authority + sequential arbitration is mandatory).
4. **Immutable Invariant Core & Global Veto:** A strict correctness engine (double-entry financial ledger, compiler IR, deterministic geometry kernel, regulatory compliance engine) cannot be corrupted by UI workflows or external adapters.
5. **Blast-Radius & Churn Asymmetry:** Volatile third-party seams (integrations, connectors, settlement rails, vendor SDKs) or high-throughput execution workers change or fail at a completely different frequency from control-plane configuration.
6. **Wide Shallow CRUD Scale:** Many independent resource verticals share uniform list/create/configure/monitor lifecycles with minimal live cross-domain coupling, where team parallelism is the primary pressure.

Read `references/02-discovery-gates-deep-dive.md` and study the 6 contrasting trajectories in `references/04-case-studies.md`.

### Gate 3: Enforce One Defining Question per Tier (and Zero-Domain Purity)

Every depth-1 directory in the root topology must be governed by **one sharp, binary (Yes/No) classification question** that any engineer or coding agent can evaluate in under 10 seconds without tribal lore.

- **Mutual Exclusivity Check:** No module should reasonably answer "Yes" to two sibling tiers. If a module sits ambiguously between two folders, your tier questions are broken; redefine them.
- **Lifecycle Honesty Check:** Code inside the same tier must share a compatible lifecycle (e.g., permanent account-level data must not live inside an ephemeral per-session runtime folder).
- **Zero-Domain Purity Check (for neutral substrate tiers like `packages/`):** Apply the **Open-Source Extraction Test**: *"Could we publish this package tomorrow to an unrelated company in another industry without renaming any business concepts?"* If no, domain logic has leaked into the neutral substrate and must be extracted.

### Gate 4: Audit Hidden First-Class Citizens (Purpose vs. Substrate Inversion)

Engineers naturally elevate hard technical infrastructure (`runtime/`, `sockets/`, `ai/`, `engine/`) to the top level while burying the actual reason the product exists (`collaboration/`, `compliance/`, `ledger-core/`, `observability/`) as a depth-2 subfolder inside it.

For every depth-2 folder inside your largest or most complex tier, run the **Inversion Audit**:

- *"If we deleted this subfolder, would the product collapse into a generic commodity tool?"*
- *"Does the parent tier actually exist solely as the substrate/engine so this subfolder can function?"*

If yes, **invert the hierarchy**: promote the product's true purpose to a first-class depth-1 tier, and demote the technical mechanism beneath or beside it as an explicit substrate tier.

### Gate 5: Expose Hidden Seams Between Tiers (Sync, Authority & Lifecycle Handoffs)

This is where clean-looking folder trees fail in production. Read `references/03-hidden-boundaries-and-sync.md` in full before completing this gate.

Audit three hidden inter-tier seams that naive topologies ignore:

1. **Live Authority & Sync Channels:** Take every pair of tiers you declared "independent" (e.g., `platform/` and `collaboration/`/`runtime/`). Test live cross-tier mutations: credits hitting zero mid-session, team role revoked mid-flight, playbook/policy updated while an agent is running, account frozen by compliance. Database reads and polling are too slow; direct peer imports destroy isolation. Solve this with a typed, domain-agnostic **Live Authority Bus / Sync Channel** inside the neutral substrate (e.g., `packages/sync/` or `packages/authority/`), with explicit **Writer** (authority source) and **Enforcer** (local subscriber) contracts so neither peer tier imports the other.
2. **Lifecycle & Navigation Handoff Boundaries:** Map the exact seam where a static CRUD entity (e.g., clicking a session card in `platform/sessions/`) hands off control to a live process world (`collaboration/` + `runtime/`). Define who owns the persistent shell tab registry so navigating away to `platform/billing/` preserves background streams without destroying live state, and how clean teardown happens when the remote process dies.
3. **Seam & Vendor Containment:** Isolate volatile external SDKs (xterm.js, CodeMirror, noVNC, Stripe, e2b/Modal, LLM providers) behind explicit adapter/connector/rail boundaries so swapping a vendor never touches core tiers.

### Gate 6: Classify Concurrency, Authority & Conflict Semantics

Whenever multiple actors (humans, background workers, or AI agents) can touch the same live resource, never hand-wave "we will use WebSockets/CRDT." Explicitly map all three concurrent layers from `references/03-hidden-boundaries-and-sync.md`:

- **Layer A - Observation (Broadcast):** Terminal stdout, logs, agent thoughts, status ticks. Pure fan-out; zero conflict; CRDT irrelevant.
- **Layer B - Commutative Data Edits (Merge):** Shared text files, vector canvas coordinates. CRDT/OT applies - *but* explicitly define authority when an autonomous agent acts as a **third writer** alongside human editors.
- **Layer C - Non-Commutative Intents (Arbitrate):** Deploying, rolling back, running shell commands, approving plans, transferring funds. Order changes real-world outcomes; merging causes corruption. Requires explicit **Presence** (who is present), **Session Authority** (driver vs. co-pilot / wheel handoff), and **Intent Arbitration** (sequential queue, rejection/re-validation of stale intents).

If the product is `[USER-CONFIRMED]` single-user CRUD with no autonomous concurrent actors, state "Not applicable - single-actor synchronous CRUD" explicitly rather than inventing fake collaboration tiers.

### Gate 7: Adversarial Stress-Test & Seal Constitutional Prohibitions

Before writing the final ADR, attack your own topology with at least **3 to 5 adversarial scenarios** from `references/05-stress-test-bank.md` targeting this product's highest risks (e.g., adding a second binary, mid-flight credit exhaustion, two humans + one agent racing, junior onboarding blast radius, vendor swap, hidden first-class citizen check).

If any test exposes a circular import, forced duplication, or ambiguous placement, **revise the topology first** and re-test. Never paper over a failing test.

Then seal every tier with **Constitutional Prohibitions** written in concrete, violation-shaped language:

- **Allowed Knowledge:** Exact concepts this tier is authorized to model.
- **Prohibited Knowledge & Side Effects:** What this tier is constitutionally forbidden from knowing, mutating, or importing.
- **Dependency Direction Contract:** Exact `Allowed`, `Via Sync/Contract Only`, and `Forbidden` rules against every other tier.

---

## Final Deliverables

Output the finalized topology using `assets/topology-adr-template.md` and `references/06-enforcement-and-migration.md`. Every deliverable must include:

1. **Product Ontology Card** - What the product fundamentally is, its dominant structural tensions, and rejected stereotypes with reasons.
2. **Evidence & Assumption Ledger** - Table of `[OBSERVED]` facts, `[USER-CONFIRMED]` decisions, and zero unresolved blocking assumptions.
3. **Tier Contract Matrix** - Every depth-1 tier, its single binary defining question, allowed knowledge, constitutional prohibitions, and allowed outbound dependencies.
4. **Annotated Root ASCII Tree** - Depth 1-2 only (top-level tiers and immediate children), with sharp role annotations.
5. **Hidden Seams, Sync & Lifecycle Map** - Cross-tier live authority channels (writers vs. enforcers), static-to-live handoff mechanics, background preservation, and vendor seam boundaries.
6. **Concurrency & Authority Model** - Explicit classification of observation, commutative merges, and non-commutative intent arbitration (or explicit N/A proof).
7. **Adversarial Stress-Test Report** - Concrete pass/fail trace of 3-5 tests from the stress-test bank.
8. **Enforcement Blueprint** - Full Dependency Direction Matrix, ready-to-paste `AGENTS.md` governance snippet, and stack-matched static boundary check configuration (`eslint-plugin-boundaries`, `dependency-cruiser`, `import-linter`, Cargo crates, `depguard`, or `NetArchTest`).
9. **Brownfield Migration Path** *(Brownfield only)* - Incremental strangler-fig extraction sequence that keeps builds green at every step.

---

## Critical Gotchas

- **Silent assumption creep:** The moment you think "they probably also want mobile" or "this is probably single-user," STOP and log it as `[UNVERIFIED]` in the Confirmation Brief.
- **Naming tiers after temporary mental scaffolding:** Never ship `system1/`, `system2/`, `v2/`, `new-arch/`, or `frontend-core/`. Tier names must tell a newcomer what kind of product lives in the repo.
- **Confusing infrastructure discipline with authoring discipline:** Topology governs *inter-tier root boundaries* (what lives at depth 1-2 and who may import whom). Keep file-internal component patterns out of the root topology unless a dedicated neutral package holds shared authoring primitives.
- **Declaring tiers "independent" without checking live mutations:** Independence without an explicit sync/authority channel breaks the first time billing, permissions, or compliance needs to interrupt live work.
- **Drawing an unenforced diagram:** A beautiful ASCII tree without a dependency matrix and CI/AGENTS.md boundary rules rots within weeks. Always ship the enforcement rules with the tree.
