# Reference 04: Six Contrasting Topology Case Studies (With Failure Evolution)

Every case study below is completely self-contained so an engineer or agent with zero prior context can follow the reasoning from broken first draft to final discovered topology.

**Warning:** Never copy folder names from these cases unless the target project's `[OBSERVED]` and `[USER-CONFIRMED]` tensions match. Study the *method of discovery*, not the folder labels.

---

## Case 1: Cadence - Dual-Binary Agentic IDE (Ownership Uncertainty)

*(Pseudonymized real-world pattern for a dual-binary developer workspace.)*

### 1. Product Reality & Core Tension

Cadence ships **two runnable binaries** from a single monorepo:
- **Binary 1 (`desktop-ide`):** An interactive graphical developer workspace.
- **Binary 2 (`companion-host`):** A lightweight autonomous/agent runtime binary.

As development progressed, core capabilities (code editing, terminal execution, AI orchestration, file management, extensions, user identity) repeatedly moved between binaries or needed to run inside both.

- **Dominant Tension:** **Epistemological ("We don't know"-driven) ownership uncertainty.** At design time, the team honestly cannot predict which binary will own a capability six months from now.

### 2. Why Standard Patterns Failed

- **Failed Draft A - Standard 2-Tier Monorepo (`apps/` + `packages/`):**
  - Putting `ai-orchestration` inside `apps/desktop-ide/` made `apps/companion-host/` unable to consume it without copying code or creating illegal app-to-app imports.
  - Pushing `ai-orchestration` down into `packages/` polluted pure domain-free primitives (`ui/`, `primitives/`, `adapters/`) with heavy business state, turning `packages/` into an untestable junk drawer.
- **Failed Draft B - Feature-Sliced (`src/features/`):**
  - Feature slices implicitly assume one owning host app. Every time Binary 2 needed a slice, the team had to perform an invasive extraction refactor.

### 3. Discovered Topology: The Trilogy (`apps/` + `capabilities/` + `packages/`)

| Tier | Single Defining Question | Constitutional Prohibitions | Allowed Outbound |
| --- | --- | --- | --- |
| `apps/` | Is this a runnable binary entry point that composes capabilities for a target? | Never implements reusable domain logic; only wires, configures, and boots. | `capabilities/`, `packages/` |
| `capabilities/` | Does this deliver a cohesive domain function without caring which binary hosts it? | Never assumes a specific binary; never imports `apps/`; peer capability communication goes through typed contracts in `packages/bridge/`. | `packages/` |
| `packages/` | Does this have zero product-domain knowledge and pass the Open-Source Extraction Test? | Never imports `capabilities/` or `apps/`; zero business terminology or tenant state. | Internal `packages/` DAG only |

```text
cadence-workspace/
├── apps/                        # Thin runnable consumers; pick from capabilities menu
│   ├── desktop-ide/             # Composes editing + execution + ai-orchestration + shell
│   └── companion-host/          # Composes execution + ai-orchestration + file-management
├── capabilities/                # Organized by WHAT it does, never WHO owns it
│   ├── ai-orchestration/        # Agent planning, tool calling, context management
│   ├── configuration/           # Settings registry and validation
│   ├── editing/                 # Editor workflows and language tooling orchestration
│   ├── execution/               # Terminal & command runner workflows
│   ├── extensions/              # Plugin loader and lifecycle
│   ├── file-management/         # Workspace filesystem operations
│   ├── user-identity/           # Auth flows and profile state
│   └── welcome-onboarding/      # First-run setup experience
└── packages/                    # Zero domain knowledge; pure neutral substrate
    ├── adapters/                # Sealed third-party wrappers (editor engine, xterm, etc.)
    ├── bridge/                  # IPC / cross-process transport & typed contract envelopes
    ├── config/                  # Shared build/env primitives
    ├── core/                    # Generic DI / lifecycle / error primitives
    ├── data/                    # Generic storage & query primitives
    ├── patterns/                # Reusable domain-free architectural helpers
    ├── primitives/              # Pure behavioral & layout UI primitives
    ├── shared/                  # Pure cross-runtime utilities (no business logic)
    ├── shell/                   # Window/pane/tab layout frame with zero domain knowledge
    ├── toolkit/                 # Generic dev/diagnostic helpers
    └── ui/                      # Design tokens and visual components
```

### 4. Concrete Composition Proof

```ts
// apps/companion-host/src/boot.ts - picks ONLY what it needs, zero refactoring
import { createExecutionCapability } from '@cadence/capability-execution';
import { createAiOrchestration } from '@cadence/capability-ai-orchestration';
import { createFileManagement } from '@cadence/capability-file-management';
```

Adding a third binary tomorrow (e.g., `apps/cli-runner/`) requires **zero changes** to `capabilities/` or `packages/`.

---

## Case 2: Devin AI - Collaborative Cloud Engineering Workspace

### 1. Product Reality & Core Tensions

Devin AI runs autonomous software engineering agents inside cloud VMs. Users manage billing, teams, knowledge wikis, playbooks, and integrations like a standard SaaS app, **and** enter live remote machines exposing terminal, editor, browser preview, and agent chat. Crucially, engineering teams join the **same live session** together to watch, co-edit, and direct the agent.

Four interlocking tensions emerge:
1. **Inversion of Control:** Static SaaS CRUD (user drives UI) vs. Live remote VM (remote machine acts continuously on its own clock).
2. **Hidden Cross-Tier Authority:** Billing credits hitting zero or team role revocations in SaaS settings must immediately govern active sessions mid-flight.
3. **Non-Commutative Multi-User Concurrency:** Two teammates directing an agent ("deploy" vs. "rollback") cannot be CRDT-merged; they require presence, explicit driver/co-pilot authority, and sequential intent arbitration.
4. **First-Class Purpose vs. Substrate:** Without collaboration, a live VM is just a remote terminal with a chatbot. The runtime engine exists *as the substrate* so humans and agents can collaborate through it.

### 2. Evolution Through 3 Failed Drafts (What the Gates Caught)

- **Draft 1 (`src/features/workspace` beside `src/features/billing`):**
  - *Hidden failure:* Stuffed WebSocket reconnects, XState VM mirrors, terminal adapters, and agent chat into one massive feature folder. Navigating to `/billing` risked unmounting the live VM, and juniors could not safely tell static CRUD apart from distributed process code. **Caught by Gate 2 (Inversion of Control).**
- **Draft 2 (`system1/` + `system2/`):**
  - *Hidden failure:* Used meaningless numbered names, pretended one product was two disconnected systems, and left no mechanism for `billing` to halt a live session when credits hit zero. **Caught by Gate 1 (Stereotype/Scaffolding Ban) and Gate 5 (Hidden Sync).**
- **Draft 3 (`platform/` + `runtime/` with `runtime/collaboration/` inside):**
  - *Hidden failure:* Subordinated collaboration as an internal sub-feature of the VM engine. Treated the engine as the hero and human/agent teamwork as a plugin. **Caught by Gate 4 (First-Class Citizen Audit).**

### 3. Final Discovered Topology (4 Product/Infra Tiers + Neutral `packages/`)

| Tier | Single Defining Question | Constitutional Prohibitions | Allowed Outbound |
| --- | --- | --- | --- |
| `apps/` | Is this the web shell entry point classifying static vs. live routes and hosting the persistent Session Registry? | Never owns domain CRUD or live VM state machines directly. | `platform/`, `collaboration/`, `packages/` |
| `platform/` | Does this exist independently with zero running sessions or VMs? | Never opens VM sockets; never imports `collaboration/` or `runtime/`. | `packages/` (writes authority events to `packages/sync/`) |
| `collaboration/` | Does this govern humans and agents working together inside a live session? | Never owns SaaS CRUD (billing, onboarding, settings); never imports `platform/`. | `runtime/`, `packages/` (subscribes to `packages/sync/`) |
| `runtime/` | Is this the pure engine substrate keeping a remote VM connected, mirrored, and broadcast? | Never decides team permissions, driver/co-pilot rules, or billing policies; never imports `collaboration/` or `platform/`. | `packages/` (subscribes to `packages/sync/`) |
| `packages/` | Does this have zero product-domain knowledge (including neutral sync envelopes and vendor adapters)? | Never imports `apps/`, `platform/`, `collaboration/`, or `runtime/`. | Internal `packages/` DAG only |

```text
devin-workspace/
├── apps/
│   └── web/                     # Entry point, static-vs-live route classifier, Session Registry
├── platform/                    # Exists with 0 running VMs (safe vertical slices for juniors)
│   ├── sessions/                # CRUD resource list: list, create, archive session metadata
│   ├── knowledge/               # Wiki + semantic search
│   ├── playbooks/               # Saved instruction sets
│   ├── integrations/            # GitHub, Linear, Slack setup
│   ├── billing/                 # Plans, usage, credit top-ups
│   ├── team/                    # Members, roles, invites
│   ├── settings/
│   └── onboarding/
├── collaboration/               # FIRST-CLASS CITIZEN: working together on a live process
│   ├── presence/                # PresenceManager: who is inside the session right now
│   ├── authority/               # SessionAuthority: driver vs. co-pilot ("who holds the wheel")
│   ├── arbitration/             # IntentArbiter: sequential queue for non-commutative agent intents
│   ├── agent-channel/           # Shared conversation, interactive plans, approval gates
│   └── viewports/               # Shared observation & co-edit lenses (terminal, editor, browser)
├── runtime/                     # Engine substrate that collaboration sits on top of
│   ├── connection/              # WebSocket lifecycle, heartbeat, exponential reconnect machine
│   ├── process-mirror/          # Mirrors remote VM state (XState process state machine)
│   └── broadcast/               # Fans out process stdout/events to all observers equally
└── packages/                    # Zero domain knowledge
    ├── sync/                    # Live Authority Channel (CreditsBus, PermissionsBus, PlaybookBus, SessionAuthorityBus)
    ├── adapters/                # Sealed vendor seams: xterm.js, CodeMirror, noVNC
    ├── shell/                   # Persistent chrome: sidebar, topbar, tab-bar (domain-free)
    └── ui/                      # Design tokens and pure primitives
```

### 4. Hidden Seam Walkthrough: Credits Hitting Zero Mid-Session

1. Server detects credit balance == 0 and pushes a `CreditsExhausted` envelope over the `packages/sync/` authority stream.
2. `platform/billing/` updates its billing indicator independently.
3. `runtime/process-mirror/` receives `CreditsExhausted` -> pauses live agent execution locally (matching server-side enforcement) without unmounting buffers.
4. `collaboration/viewports/` receives `CreditsExhausted` -> displays a non-destructive top banner ("Session paused - replenish credits").
5. **Zero direct imports** ever exist between `platform/` and `collaboration/` or `runtime/`.

---

## Case 3: Cloud Resource Control Plane (Azure / AWS Console Style)

### 1. Product Reality & Core Tension

Operators manage dozens of independent cloud resource domains (compute VMs, storage buckets, virtual networks, managed databases, IAM policies, metric alerts). Nearly every screen follows the same wide, shallow mental model: **list resources -> create resource -> configure settings -> monitor telemetry**.

- **Dominant Tension:** **Horizontal team scale across 30+ domains** without cross-team merge conflicts or shared global state bottlenecks.
- **What is NOT present:** No live VM desktop mirroring inside the UI, no multi-user agent intent arbitration, no dual-binary ownership uncertainty.

### 2. Why Exotic Tiers Would Be a Mistake Here

Inventing `capabilities/`, `collaboration/`, and `runtime/` here would be pure over-engineering. Vertical slices (`domains/`) are the honest, optimal discovery.

### 3. Discovered Topology: Honest Isolated Vertical Slices

```text
cloud-portal/
├── shell/                       # Persistent portal chrome, blade/tab navigator, global resource search
├── domains/                     # Independent vertical slices (1 squad per domain; zero sibling imports)
│   ├── compute/                 # Pages, forms, queries, domain types for VMs
│   ├── storage/                 # Buckets, replication, lifecycle policies
│   ├── networking/              # VPCs, firewalls, DNS zones
│   ├── databases/               # Clusters, backups, connection strings
│   └── monitoring/              # Alerts, metric dashboards, log queries
├── platform-services/           # Cross-cutting control-plane infra (auth, RBAC guard, API client, audit)
└── design-system/               # Domain-free UI primitives, virtualized tables, chart adapters, tokens
```

**Hidden Seam Solved:** Sibling domains (`compute/` needing a VPC ID from `networking/`) NEVER import each other's UI or state stores. They exchange only **typed Resource URNs** through `platform-services/resource-picker/` and navigate via `shell/` route intents.

---

## Case 4: Local-First Multiplayer Design Canvas (Vector / Whiteboard Tool)

### 1. Product Reality & Core Tension

Designers manipulate 10,000+ vector objects at 60-120fps, offline or online, seeing teammates' live cursors and simultaneous shape edits. Meanwhile, team folders, templates, comments, permissions, and billing behave like standard async SaaS.

- **Dominant Tensions:**
  1. **Deterministic High-Frequency Engine** (cannot wait for React renders or network round-trips).
  2. **Commutative Offline-First Convergence** (vector operations are commutative -> CRDT legitimately applies!).
  3. **Live Permission Downgrade Seam** (if an admin changes a user from "Editor" to "Viewer" in `workspace/` while their canvas is open, `studio/` must lock mutations immediately).

### 2. Discovered Topology

```text
canvas-studio/
├── apps/
│   └── web/                     # Route shell separating workspace dashboard from open studio
├── engine/                      # Pure deterministic scene graph, geometry, hit-testing, WebGL/Canvas renderer
│                                # PROHIBITED: zero network, zero React/DOM framework, zero user/billing concepts
├── sync/                        # Local-first CRDT document store, IndexedDB op-log, WebSocket delta sync, undo stack
│                                # PROHIBITED: zero pixel rendering, zero UI chrome
├── studio/                      # Interactive canvas workspace: toolbars, property inspectors, multiplayer cursors
│                                # PROHIBITED: never bypasses sync/ to mutate persisted state directly
├── workspace/                   # Async SaaS product: file browser, teams, sharing modals, templates, billing
│                                # PROHIBITED: never imports engine/ internals
└── packages/
    ├── authority/               # Live permission & plan-limit bus connecting workspace -> studio/sync
    ├── math/                    # Pure 2D/3D vectors, matrices, R-tree spatial indexing
    └── ui/                      # Pure primitives & tokens
```

**Key Contrast with Devin AI:** Here, `sync/` legitimately uses CRDT because canvas geometry operations commute and converge offline. Unlike Devin, there is no remote shell process with irreversible side effects requiring sequential intent arbitration.

---

## Case 5: Multi-Tenant Workflow & Data Ingestion Platform

### 1. Product Reality & Core Tension

Tenants build ETL/automation DAGs in a web console (`control-plane`), while horizontally scaled worker daemons execute millions of jobs under strict memory and rate-limit bounds (`execution-plane`), pulling/pushing across 40+ volatile third-party APIs (`connectors`), while operators trace failures and replay dead-letter queues (`observability`).

- **Dominant Tension:** **Blast-radius isolation and churn asymmetry.** Third-party APIs break weekly; worker traffic spikes 100x; control-plane configuration and billing must stay rock-solid through both.

### 2. Discovered Topology

```text
pipeline-platform/
├── apps/                        # Independently scaled deployables
│   ├── control-api/             # REST/GraphQL API for tenant configuration
│   ├── web-console/             # DAG builder, schedule config, observability UI
│   └── worker-daemon/           # Stateless queue consumer scaling on execution load
├── control-plane/               # Pipeline definitions, schedules, tenant quotas, secret references
├── execution-plane/             # Deterministic DAG scheduler, backpressure, checkpointing, retry engine
├── connectors/                  # Strictly sealed third-party seams (Stripe, Postgres, S3, HubSpot, Webhooks)
│                                # Each connector implements one versioned ConnectorContract; zero cross-connector imports
├── observability/               # Run timelines, structured failure diagnostics, dead-letter queue replay
└── packages/
    ├── contracts/               # Versioned schemas & control-to-execution command envelopes (sole shared boundary)
    ├── telemetry/               # OpenTelemetry tracing & metrics wrappers
    └── ui/                      # Pure visual primitives
```

**Hidden Seam Solved:** `control-plane/` never imports `execution-plane/` code directly; it publishes versioned execution envelopes defined in `packages/contracts/`. A broken third-party SDK inside `connectors/hubspot/` can never crash `control-plane/` or corrupt `execution-plane/` scheduling invariants.

---

## Case 6: Regulated Multi-Surface Fintech Ledger

### 1. Product Reality & Core Tension

Money moves across three distinct surfaces (consumer mobile app, merchant web portal, partner REST API) and settles across external banking rails (ACH, SWIFT, card networks) under strict KYC/AML regulation.

- **Dominant Tension:** **Unbreakable accounting invariants and global compliance veto.** A bug in a product feature or a partner API must be *structurally incapable* of mutating account balances directly or bypassing a compliance freeze.

### 2. Discovered Topology

```text
fintech-core/
├── surfaces/                    # Delivery channels (consumer-app, merchant-portal, partner-api)
│                                # PROHIBITED: zero direct ledger writes or rail calls
├── products/                    # Business workflows (p2p-transfers, cards, payouts, subscriptions)
│                                # Submits typed TransferIntents only; never computes/mutates balances directly
├── ledger-core/                 # SOVEREIGN TIER: sole writer of double-entry postings & balance invariants
├── compliance/                  # SOVEREIGN TIER: KYC/AML screening, velocity limits, global freeze veto
├── rails/                       # Idempotent external settlement adapters (ACH, SWIFT, card-networks)
│                                # PROHIBITED: never executes settlement without a signed ledger+compliance token
└── packages/
    ├── money/                   # Exact integer/decimal currency value objects (zero IEEE-754 floats)
    ├── audit/                   # Append-only tamper-evident audit log primitives
    └── authority/               # Fail-closed compliance freeze broadcast bus across all surfaces and rails
```

**Hidden Seam Solved:** Compliance freeze propagation uses a **fail-closed** authority contract (`packages/authority/`): if a surface or rail cannot verify compliance clearance, settlement halts immediately rather than failing open.
