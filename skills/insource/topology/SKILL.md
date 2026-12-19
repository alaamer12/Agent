---
name: topology
state: stable
last_updated_at: 2026/12/17
description: Discover, stress-test, and enforce a project's root folder topology and top-level architectural tiers directly from the product's ontological nature rather than applying boilerplate stereotypes (features/, modules/, Clean Architecture, generic monorepo splits, or borrowed folder names from other architectures). Enforces a strict Zero-Assumption Protocol (inspects existing repositories first, tags every claim as [OBSERVED], [USER-CONFIRMED], or [UNVERIFIED], and blocks finalizing until critical unknowns are confirmed) and an Anti-Anchoring / Minimum-Viable-Tiers rule so folder names and tier counts are earned strictly from this product's confirmed tensions. Uncovers subtle inter-tier seams when present (live authority sync channels, non-commutative intent arbitration vs CRDT, control-flow inversion, lifecycle handoffs, and zero-domain purity), audits hidden first-class citizens, and produces an enforceable Topology ADR with static boundary rules. Use when designing a new repository or workspace layout, deciding top-level folder structure, refactoring messy root directories, partitioning runnable targets and architectural boundaries, or when asked "how should we structure this project?" or /topology. Do not use for file-internal code style, component CSS styling, SQL table schema design, or low-level algorithm implementation.
---

# Topology

Discover a project's root directory topology from the honest ontological nature of the product itself, rather than pasting a familiar architecture template onto it.

Structure is **discovered, not applied**. Two products written in the exact same stack can demand completely different top-level tiers because their underlying structural tensions, lifecycles, authority flows, and concurrency rules differ. Conversely, forcing a clever multi-tier topology borrowed from another product (or from the case studies in this skill) onto a simpler product is just another stereotype.

## When to Use

- Designing the root folder layout or workspace structure for a new product (**Greenfield**)
- Auditing or refactoring an existing repository whose top-level folders have become bloated, ambiguous, leaky, or painful to scale (**Brownfield**)
- Deciding how to partition multiple runnable targets (web, desktop, CLI, mobile, background workers, browser extensions) without duplicating domain logic or polluting shared primitives
- Untangling hidden couplings between distinct modes of existence (for example: static CRUD screens vs. live autonomous processes, control planes vs. high-churn connectors, or product workflows vs. sovereign invariant cores)
- Converting an informal directory layout into binding tier contracts, `AGENTS.md` governance rules, and CI-enforced import boundaries

## When Not to Use

- Component-internal patterns, CSS/design-system implementation, or single-file refactoring
- Database table normalization, SQL migrations, or wire-format API schema design
- Building a feature inside an already settled, healthy topology (unless the new feature violates an existing tier's defining question)

## Mandatory Reference Map

Load these references progressively as you enter each phase. Only apply mechanisms that match the target product's `[OBSERVED]` or `[USER-CONFIRMED]` tensions:

- **Phase 0 (Inspect & Verify):** Read `references/01-anti-assumption-protocol.md` and `assets/confirmation-brief-template.md`
- **Gates 1 to 4 (Ontology, Minimality & Tiers):** Read `references/02-discovery-gates-deep-dive.md` and `references/04-case-studies.md`
- **Gates 5 & 6 (Conditional Hidden Seams, Sync & Concurrency):** Read `references/03-hidden-boundaries-and-sync.md` *only for seams actually triggered by this product's tensions*
- **Gate 7 (Adversarial Stress-Testing):** Read `references/05-stress-test-bank.md`
- **Deliverable & Enforcement:** Read `references/06-enforcement-and-migration.md` and `assets/topology-adr-template.md`

---

## Core Rule 1: The Zero-Assumption Protocol

An architectural topology built on silent guesses looks clean on paper and collapses in month two. You are strictly prohibited from assuming unstated product facts or asking blind questions that the workspace already answers.

Read `references/01-anti-assumption-protocol.md` for the full forensic inspection checklist and the list of 11 forbidden silent assumptions.

### Step 1: Forensic Inspection First (Before Asking Anything)

- **Brownfield (existing repository):** Inspect the workspace before speaking. Read the root directory tree (depth 1-3), workspace manifests (`package.json`, `pnpm-workspace.yaml`, `turbo.json`, `nx.json`, `Cargo.toml`, `go.mod`, `pyproject.toml`, `.sln`/`.csproj`), all runnable entry points (`apps/`, `cmd/`, `services/`, `src/`, binaries), shared modules/packages (`packages/`, `libs/`, `shared/`), real-time/process signals (WebSockets, SSE, workers, VMs, CRDT libs, queues, IPC), and existing docs (`AGENTS.md`, `README.md`, ADRs).
- **Greenfield (new product):** Read every provided PRD, architecture note, sketch, or conversation context first and extract all explicit constraints.

### Step 2: Maintain an Explicit Evidence Tag on Every Structural Fact

Every premise that influences your tier design must carry one of three tags:

- **`[OBSERVED]`** - Directly verified from repository files, manifests, imports, or explicit statements in the user's prompt. Never ask the user to re-state an `[OBSERVED]` fact unless it contradicts another signal.
- **`[USER-CONFIRMED]`** - A hypothesis or unknown that the user explicitly confirmed or corrected in this session.
- **`[UNVERIFIED]`** - A tier-shaping dimension with zero or ambiguous evidence (for example: whether a second binary/CLI is planned, whether multiple actors contend on one live context, whether mid-flight policy/billing changes must interrupt active work immediately, or whether junior developers need isolated vertical lanes).

### Step 3: Mandatory Confirmation Checkpoint (Hard Stop)

Before finalizing any root directory tree or Topology ADR, present a concise **Confirmation Brief** using `assets/confirmation-brief-template.md`:

1. Summarize what you `[OBSERVED]` (proving you read the project).
2. State your inferred structural hypotheses clearly so the user can quickly confirm or correct them instead of answering generic essay questions.
3. List ONLY genuine `[UNVERIFIED]` blocking unknowns.

**Hard Stop Rule:** Do NOT invent tiers, assume a monorepo layout, assume single-user vs. multi-actor, assume single-binary vs. multi-binary, or assume real-time vs. eventual sync silently. If any tier-shaping dimension is `[UNVERIFIED]`, pause at the Confirmation Brief and wait for the user's confirmation. Only skip the pause if the user explicitly tells you to proceed with stated assumptions, in which case every unconfirmed item must be visibly flagged `[ASSUMED - VERIFY BEFORE IMPLEMENTING]` in the final ADR.

---

## Core Rule 2: Anti-Anchoring & Minimum-Viable-Tiers Law

Reference examples exist to teach **how to think**, never to hand you a pre-approved menu of folder names.

1. **Zero Borrowed Vocabulary:** Never import folder names from this skill's case studies or reference files (such as `runtime/`, `platform/`, `collaboration/`, `capabilities/`, `ledger-core/`, `domains/`, `connectors/`, or `packages/sync/`) by reflex. Every depth-1 folder name MUST be derived from the target product's own confirmed ontology and domain language.
2. **Minimum Viable Tiers (Occam's Razor):** Start from the smallest viable root structure (a 2-tier or 3-tier layout, or a clean modular monolith, is an optimal outcome when the product's tensions are simple). Every additional depth-1 tier must pay **structural rent**: you must prove what concrete failure occurs today if that tier is merged or removed.
3. **No Forced Monorepo Wrapper:** Never default to `apps/` + `packages/` unless multiple runnable targets or workspace-managed packages are `[OBSERVED]` or `[USER-CONFIRMED]`. A single deployable application does not need an `apps/` wrapper just to look "architectural."
4. **Skip Non-Applicable Machinery Cleanly:** Never invent a live process tier, a collaboration tier, a sync bus, or a capabilities layer just to fill out every section of the ADR template. Marking a non-applicable gate as `N/A` with a 1-sentence ontological proof is a sign of discipline, not incompleteness.

---

## Gate Applicability Router

Before executing the 7 Discovery Gates, map which gates require full depth vs. a crisp `N/A` proof based on your `[OBSERVED]` + `[USER-CONFIRMED]` evidence:

| Gate | Requirement | When to Run Full Depth vs. Crisp N/A |
| --- | --- | --- |
| **Gate 1 (Ban Stereotypes)** | Always Mandatory | Always run — including banning borrowed names from this skill's own references. |
| **Gate 2 (Ontology & Tensions)** | Always Mandatory | Always run — discover the 1-3 real pressures shaping this product (never invent extra tensions). |
| **Gate 3 (One Question/Tier & Purity)** | Always Mandatory | Always run — keep tier count minimal and protect the neutral substrate from domain leaks. |
| **Gate 4 (First-Class Citizen Audit)** | Always Check | Run Inversion Audit on every complex technical tier; if no defining capability or high-churn seam is buried, record "No inversion required." |
| **Gate 5 (Hidden Seams & Live Sync)** | **Conditional** | Audit *only* the seams present: cross-tier live authority (only if mid-flight propagation is required), static-to-live handoff (only if both modes coexist in one client), vendor containment (only for volatile external seams). Omit non-applicable sub-seams cleanly. |
| **Gate 6 (Concurrency & Authority)** | **Conditional** | Run full 3-layer taxonomy *only* if multiple actors (humans, workers, agents) contend on shared live state. Otherwise state `N/A — single-actor request-driven workflow` in one line. |
| **Gate 7 (Stress-Test & Seal)** | Always Mandatory | Always run 3-5 relevant tests from the bank, **always including Test 10 (Anti-Anchoring & Over-Engineering Check)**. |

---

## The 7 Discovery Gates

Execute the gates in order. Never jump straight to drawing an ASCII folder tree.

### Gate 1: Ban Stereotypes and Expose Borrowed Habits

Reject *both* industry defaults (`features/`, `modules/`, `common/`, `utils/`, `helpers/`, `shared/`, `system1/`, `system2/`, `core/`, horizontal Clean/Hexagonal folders) **and** borrowed reference topologies (blindly pasting `runtime/`, `platform/`, `collaboration/`, `capabilities/`, or `apps/` + `packages/` from another repo) until this product's own tensions justify them.

- A familiar pattern is only valid if you can prove **why** it fits this product's exact ontology and **what** breaks if you remove it.
- Simple layouts (e.g., clean vertical slices or a 2-3 tier modular monolith) are completely valid when derived honestly rather than chosen by reflex.
- Copying a 5-tier collaborative-runtime layout into a multi-binary tool or a standard CRUD app is just as much a stereotype as dumping a live remote engine into `features/workspace/`.

### Gate 2: Extract Product Ontology and Dominant Structural Tensions

Ask what the product fundamentally *is* beneath its UI chrome. Identify which structural tensions actually exist (most products have **1 to 3** real tensions — never manufacture all six; and watch for novel domain-specific tensions not listed below):

1. **Ownership Uncertainty ("We Don't Know"-Driven):** Multiple runnable targets/binaries exist (or are confirmed on the roadmap), and at design time you cannot reliably predict which target will own which domain capability.
2. **Inversion of Control (Who Owns Time?):** Part of the product is request-driven static CRUD (user clicks -> UI fetches/mutates data), while another part mirrors a living autonomous process (remote VM, AI agent, game/canvas loop, streaming worker, hardware device) that advances state on its own clock while the UI follows.
3. **Multi-Party Contention (Observation vs. Merge vs. Arbitration):** Multiple humans and/or autonomous agents operate concurrently on the same live context. Distinguish carefully between broadcast observation, commutative data edits (where CRDT/OT works), and non-commutative intents (where CRDT fails and explicit authority + sequential arbitration is mandatory).
4. **Immutable Invariant Core & Global Veto:** A strict correctness engine (double-entry financial ledger, compiler IR, deterministic geometry kernel, regulatory compliance engine) cannot be corrupted by UI workflows or external adapters.
5. **Blast-Radius & Churn Asymmetry:** Volatile third-party seams (integrations, connectors, settlement rails, vendor SDKs) or high-throughput execution workers change or fail at a completely different frequency from control-plane configuration.
6. **Wide Shallow CRUD Scale / Cohesive Domain Growth:** Many independent resource verticals share uniform list/create/configure/monitor lifecycles with minimal live cross-domain coupling, where team parallelism and low cognitive overhead are the primary pressures.

Read `references/02-discovery-gates-deep-dive.md` and study the contrasting trajectories in `references/04-case-studies.md`.

### Gate 3: Enforce One Defining Question per Tier (and Zero-Domain Purity)

Every depth-1 directory in the root topology must be governed by **one sharp, binary (Yes/No) classification question** that any engineer or coding agent can evaluate in under 10 seconds without tribal lore.

- **Mutual Exclusivity Check:** No module should reasonably answer "Yes" to two sibling tiers. If a module sits ambiguously between two folders, your tier questions are broken; redefine them.
- **Tier Rent Check (Minimality):** For every depth-1 folder, verify what breaks if it is merged into an adjacent tier. If nothing concrete breaks, delete the extra tier.
- **Lifecycle Honesty Check:** Code inside the same tier must share a compatible lifecycle (e.g., permanent account-level data must not live inside an ephemeral per-session process folder).
- **Zero-Domain Purity Check (for any neutral substrate tier — whatever its repo-appropriate name: `packages/`, `libs/`, `primitives/`, `design-system/`, `building-blocks/`):** Apply the **Open-Source Extraction Test**: *"Could we publish this module tomorrow to an unrelated company in another industry without renaming any business concepts?"* If no, domain logic has leaked into the neutral substrate and must be extracted.

### Gate 4: Audit Hidden First-Class Citizens (Purpose vs. Substrate Inversion)

Engineers naturally elevate hard technical infrastructure (networking, sockets, workers, renderers, storage engines) to the top level while burying the actual reason the product exists (or its highest-churn boundary) as a depth-2 subfolder inside it.

For every depth-2 folder inside your largest or most technically complex tier, run the **Inversion Audit**:

- *"If we deleted this subfolder, would the product lose its defining differentiator or expose the core to weekly third-party breakage?"*
- *"Does the parent tier actually exist solely as the technical substrate so this subfolder can function?"*

If yes, **invert the hierarchy**: promote the product's true purpose or volatile seam to a first-class depth-1 tier (using a name native to this product), and keep the technical mechanism as an explicit substrate tier. If no hidden citizen is buried, confirm "No inversion needed" and move on without adding extra folders.

### Gate 5: Expose Hidden Seams Between Tiers *(Conditional — Apply Only Triggered Seams)*

Clean-looking folder trees fail in production at the **boundaries between tiers**. Read the relevant sections of `references/03-hidden-boundaries-and-sync.md` for each seam that actually exists in this product:

1. **Cross-Tier Contracts & Live Authority Channels:** Whenever two isolated peer tiers must react to each other's state changes without direct peer imports, define the exact communication contract:
   - *Request-driven / eventual products:* Narrow, versioned contract DTOs, resource URNs, or async message envelopes inside a neutral contracts module are enough — **do not** invent a real-time authority bus.
   - *Mid-flight real-time enforcement (e.g., quota/credit exhaustion, permission revocation, compliance freeze, or policy kill-switch interrupting an active process):* Use a typed, domain-agnostic **Live Authority Bus / Contract Channel** inside the neutral substrate with explicit **Writer** (authority source) and **Enforcer** (local subscriber) roles so neither peer tier imports the other.
2. **Lifecycle & Navigation Handoff Boundaries *(Only if Static Views and Live Autonomous Processes coexist in one client)*:** Map the exact seam where a static CRUD route hands control to a persistent live process, where active instances live outside route unmounts so navigating away preserves background work, and what triggers clean teardown.
3. **Seam & Vendor Containment *(Only where volatile third-party SDKs/services exist)*:** Isolate volatile external libraries or external APIs/rails behind explicit project-owned adapter boundaries so swapping a vendor never touches core domain tiers.

### Gate 6: Classify Concurrency, Authority & Conflict Semantics *(Conditional)*

If the product is `[OBSERVED]` or `[USER-CONFIRMED]` single-actor request-driven CRUD (or isolated batch jobs with no shared live context), state `"Not applicable — single-actor workflow with no concurrent live contention"` explicitly and skip straight to Gate 7. **Never invent a collaboration or arbitration tier for a single-actor product.**

Only when multiple actors (humans, background workers, or AI agents) operate concurrently on the same live resource, explicitly map all three concurrent layers from `references/03-hidden-boundaries-and-sync.md`:

- **Layer A - Observation (Broadcast):** Append-only telemetry, logs, streams, status ticks. Pure fan-out; zero conflict; CRDT irrelevant.
- **Layer B - Commutative Data Edits (Merge):** Shared text files, vector canvas coordinates. CRDT/OT applies — *and* explicitly define authority if an autonomous agent acts as a **third writer** alongside human editors.
- **Layer C - Non-Commutative Intents (Arbitrate):** Irreversible side-effectful actions (deploying, rolling back, running shell commands, transferring funds, approving plans). Order changes real-world outcomes; merging causes corruption. Requires explicit **Presence**, **Authority** (who holds exclusive command rights + atomic handoff epochs), and **Sequential Intent Arbitration**.

### Gate 7: Adversarial Stress-Test & Seal Constitutional Prohibitions

Before writing the final ADR, attack your own topology with **3 to 5 adversarial scenarios** from `references/05-stress-test-bank.md` targeting this product's highest risks — **always including Test 10 (Anti-Anchoring, Stereotype Smell & Over-Engineering Check)**.

If any test exposes a circular import, forced duplication, ambiguous placement, or an unearned/borrowed tier, **revise the topology first** and re-test. Never paper over a failing test.

Then seal every tier with **Constitutional Prohibitions** written in concrete, violation-shaped language:

- **Allowed Knowledge:** Exact concepts this tier is authorized to model.
- **Prohibited Knowledge & Side Effects:** What this tier is constitutionally forbidden from knowing, mutating, or importing.
- **Dependency Direction Contract:** Exact `Allowed`, `Internal Only` / `Sibling Isolated`, `Via Contract/Sync Only`, and `Forbidden` rules against every other tier.

---

## Final Deliverables

Output the finalized topology using `assets/topology-adr-template.md` and `references/06-enforcement-and-migration.md`. Every deliverable must include:

1. **Product Ontology Card** - What the product fundamentally is, its confirmed structural tensions, why this exact minimal tier count was chosen, and rejected stereotypes (including any tempting borrowed architectures).
2. **Evidence & Assumption Ledger** - Table of `[OBSERVED]` facts, `[USER-CONFIRMED]` decisions, and zero unresolved blocking assumptions.
3. **Tier Contract Matrix** - Every depth-1 tier, its single binary defining question, allowed knowledge, constitutional prohibitions, and allowed outbound dependencies.
4. **Annotated Root ASCII Tree** - Depth 1-2 only (top-level tiers and immediate children), with sharp role annotations in the product's own vocabulary.
5. **Hidden Seams & Boundary Contracts** - Only the seams applicable to this product (cross-tier contracts/sync, lifecycle handoff if applicable, vendor containment if applicable), with crisp `N/A` notes for omitted seams.
6. **Concurrency & Authority Model** - Explicit classification of observation, commutative merges, and non-commutative intent arbitration (or 1-line `N/A` proof).
7. **Adversarial Stress-Test Report** - Concrete pass/fail trace of 3-5 tests from the stress-test bank (always including Test 10).
8. **Enforcement Blueprint** - Full Dependency Direction Matrix, ready-to-paste `AGENTS.md` governance snippet, and stack-matched static boundary check configuration (`dependency-cruiser`, `eslint-plugin-boundaries`, `import-linter`, Cargo crates, `depguard`, or `NetArchTest`).
9. **Brownfield Migration Path** *(Brownfield only)* - Incremental strangler-fig extraction sequence that keeps builds green at every step.

---

## Critical Gotchas

- **Reference-vocabulary anchoring:** Copying `runtime/`, `platform/`, `collaboration/`, `capabilities/`, or `packages/sync/` from the case studies into a repo that does not have those exact tensions is a direct violation of Core Rule 2. Earn every folder name from this product's reality.
- **Silent assumption creep:** The moment you think "they probably also want a CLI" or "they probably need a live runtime tier," STOP and log it as `[UNVERIFIED]` in the Confirmation Brief.
- **Over-tiering simple products:** A 2-tier or 3-tier repo with crystal-clear boundaries beats a speculative 6-tier repo every single time.
- **Naming tiers after temporary mental scaffolding:** Never ship `system1/`, `system2/`, `v2/`, `new-arch/`, or `frontend-core/`. Tier names must tell a newcomer what kind of product lives in the repo.
- **Declaring tiers "independent" without checking cross-tier mutations:** Independence without an explicit contract or sync channel breaks the first time one tier must react to a state change in another.
- **Drawing an unenforced diagram:** A beautiful ASCII tree without a dependency matrix and CI/`AGENTS.md` boundary rules rots within weeks. Always ship the enforcement rules with the tree.
