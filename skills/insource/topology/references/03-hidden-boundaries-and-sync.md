# Reference 03: Hidden Boundaries, Live Sync, Concurrency & Lifecycle Seams

Most architecture documents look brilliant until two "independent" tiers have to interact in real time. The real engineering complexity lives **in the space between tiers**, not inside them.

Read this entire reference during Gates 5 and 6 to catch every subtle inter-tier edge case before writing the Topology ADR.

---

## Seam 1: Live Cross-Tier Authority & Sync Channels

### The Illusion of Independence

Suppose you cleanly separated `platform/` (billing, teams, permissions, playbooks) from `collaboration/` and `runtime/` (live remote VM sessions). You proudly declare: *"Platform and Runtime are completely independent!"*

Then production hits you with four real scenarios:

1. **Credit exhaustion mid-flight:** A user's credits hit zero while an agent is mid-deploy inside `runtime/`.
2. **Permission revocation mid-flight:** An org admin removes Alice from the team in `platform/team/` while Alice currently holds "the wheel" inside an active `collaboration/` session.
3. **Playbook / policy mutation mid-flight:** An admin edits an organization safety guardrail in `platform/playbooks/` while three agents are executing tasks.
4. **Account / compliance freeze:** A fraud trigger in `compliance/` freezes a tenant while API transfers and mobile payouts are in flight.

### Why Naive Solutions Fail

| Naive Fix | Why It Breaks |
| --- | --- |
| **Database + Periodic Polling** | Too slow and wasteful. Waiting 30 seconds (or until next page refresh) to stop a revoked user or zero-credit agent leaks compute money and creates a security hole. |
| **Direct Peer Import (`platform/billing` imports `runtime/connection`)** | Instantly destroys tier isolation. Now `platform/` knows about WebSockets and VM lifecycles, circular dependencies form, and a junior editing a billing button can break the live VM runtime. |
| **Global God Store (`packages/store/everything.ts`)** | Turns `packages/` into a monolithic shared state bucket where every tier mutates and reads every other tier's internal state with no ownership clarity. |

### The Honest Architecture: A Neutral Live Authority Channel (`packages/sync/` or `packages/authority/`)

Place a narrow, strictly typed **Authority Event Bus / Sync Channel** inside the neutral substrate tier (`packages/`). It contains **zero domain UI, zero business workflows, and zero imports from any peer tier**.

#### Exact Anatomy of a Live Authority Channel

```text
packages/sync/
├── contracts/
│   ├── authority-envelope.ts   # Versioned envelope: { id, seq, issuedAt, tenantId, kind, payload }
│   ├── credits.events.ts       # CreditsLow | CreditsExhausted | CreditsReplenished
│   ├── permissions.events.ts   # RoleChanged | MemberRevoked | SessionAccessRevoked
│   └── policy.events.ts        # PlaybookUpdated | ComplianceFreeze | KillSwitchTriggered
├── transport/
│   └── authority-stream.ts     # Server-pushed SSE / WebSocket / PubSub subscriber with reconnect + catch-up
└── index.ts                    # Typed publish (writer) and subscribe (enforcer) interfaces only
```

#### Strict Directionality: Writers vs. Enforcers

Every authority signal has **one authoritative writer** and **one or more local enforcers**:

- **Writer (`platform/billing/`):** When credits change on the server, the server broadcasts `CreditsExhausted` over the authority stream (and optionally optimistic local bus). `platform/` NEVER calls `runtime.pauseSession()`.
- **Enforcer 1 (`runtime/process-mirror/`):** Subscribes to `CreditsExhausted` -> immediately pauses agent execution and transitions the local state machine to `suspended_quota`.
- **Enforcer 2 (`collaboration/viewports/`):** Subscribes to `CreditsExhausted` -> shows a non-destructive top banner with a deep-link to replenish credits without unmounting the terminal buffer.
- **Result:** Neither `platform/` nor `collaboration/` nor `runtime/` ever imports the others. The neutral channel is the sole authority contract.

#### Subtle Production Edge Cases You Must Address in the ADR

1. **Client UI vs. Server Authority:** Never enforce security or billing *only* in frontend state. The server must enforce revocation/quota on the actual VM/API boundary, while `packages/sync/` keeps the live UI and local state machines immediately synchronized with server truth.
2. **Disconnect & Missed-Event Catch-Up:** What if a client's authority WebSocket/SSE drops for 10 seconds during the exact moment a member is revoked? Every authority event needs a monotonic sequence number (`seq`) or snapshot-on-reconnect handshake so reconnecting immediately reconciles current authority state.
3. **Degraded Mode Semantics:** Define explicitly whether losing the authority channel fails **closed** (e.g., fintech compliance freeze or security revocation -> pause actions until reconnected) or fails **open with warning** (e.g., non-critical UI preference sync).

---

## Seam 2: Concurrency & Arbitration Taxonomy (Why CRDT Is Not Universal)

When a product allows multiple users (or users + AI agents) inside the same live workspace, engineers routinely assume "real-time multiplayer = CRDT." That assumption causes catastrophic bugs whenever actions have real-world side effects.

### The Three Concurrent Layers Inside One Session

A single live collaborative workspace often runs **all three** concurrency models at the same time. Your topology must keep them strictly separated:

| Layer | Examples | Mathematical Property | Correct Mechanism | What Fails If Misclassified |
| --- | --- | --- | --- | --- |
| **1. Pure Observation** | Terminal stdout, build logs, agent thought stream, VM CPU status, browser video stream | Read-only broadcast | **Fan-Out Broadcast (`BroadcastBus`)** - server streams identical frames to all connected observers. | Using CRDT wastes CPU/bandwidth on append-only telemetry that has zero merge conflicts. |
| **2. Commutative Data Edits** | Two humans editing the same markdown/code file, moving shapes on a design canvas | Order-independent (`A + B == B + A` after convergence) | **CRDT / OT (`Yjs`, `Automerge`)** - automatic deterministic merge. | Using locking ruins UX; ignoring the *Agent-as-Third-Writer* case corrupts human edits (see below). |
| **3. Non-Commutative Intents** | "Deploy to prod" vs. "Rollback", running shell commands, approving a destructive migration, sending a bank transfer | Order-dependent & side-effectful (`A then B != B then A`; cannot undo real-world side effects) | **Explicit Authority + Sequential Arbitration (`SessionAuthority` + `IntentArbiter`)** | **CRDT completely breaks.** Merging or blindly racing two conflicting intents executes corrupted commands in the real world. |

### The Subtle Edge Case: Autonomous Agent as a "Third Writer"

Even inside Layer 2 (file editing where CRDT normally works between two humans), introducing an AI coding agent creates a hidden conflict:

- Human A is typing inside `auth.ts` (character-level CRDT ops).
- The AI Agent rewrites the entire `auth.ts` file on the remote VM filesystem via shell/patch tool.
- **Hidden trap:** If the filesystem writer bypasses the CRDT document, the agent silently overwrites Human A's unsaved keystrokes (or Human A's CRDT sync clobbers the agent's patch).
- **Architectural contract:** Explicitly decide and document in the ADR which model governs Human+Agent file edits:
  - *Option A (Unified CRDT Participant):* Agent edits are converted into CRDT diffs against the shared document.
  - *Option B (Explicit Turn / Lock Authority):* While the agent holds write lock on a file/branch, human editors drop into read-only observation or patch-proposal mode until the agent yields the wheel.

### Anatomy of Non-Commutative Collaboration (`collaboration/` Tier)

When Layer 3 exists, `collaboration/` needs four distinct internal responsibilities:

1. **`presence/` (`PresenceManager`):** Tracks who is currently connected to the session, what viewport they are looking at, and heartbeat/liveness (ephemeral state; dies on disconnect).
2. **`authority/` (`SessionAuthority`):** Explicit, **non-democratic** ownership of "the wheel":
   - **Driver:** Holds exclusive right to issue mutating intents to the agent/VM.
   - **Co-pilot / Observer:** Receives full broadcast streams, can comment or *request the wheel*, cannot fire conflicting commands directly.
   - **Wheel Handoff Protocol:** Request -> Driver Grant (or Org Admin Force-Takeover via `packages/sync/PermissionsBus`) -> Atomic authority epoch increment (`authorityEpoch++`).
3. **`arbitration/` (`IntentArbiter`):** Sequential queue and gatekeeper sitting in front of the agent/process:
   - Rejects any intent tagged with a stale `authorityEpoch` (prevents race conditions during wheel handoff).
   - Sequences valid intents one-at-a-time; blocks or prompts confirmation if a queued intent invalidates an in-flight plan.
4. **`viewports/`:** Shared lenses (terminal, editor, browser preview) that render streams from `runtime/broadcast/` and route user inputs through `authority/` + `arbitration/` rather than talking raw to the WebSocket.

---

## Seam 3: Static-to-Live Lifecycle & Navigation Handoff

One of the hardest frontend/desktop engineering feats (as seen in Devin AI or multi-tab IDEs) is switching seamlessly from a live process tab to a static settings/billing page and back without killing connections, losing scrollback, or freezing the UI.

### Where Naive Topologies Break

If `WorkspacePage` mounts the WebSocket inside a standard React route component:
- Navigating to `/billing` unmounts `WorkspacePage` -> kills the WebSocket -> loses live agent progress -> re-fetches everything on return.
- Trying to fix this by dumping everything into one giant React Context causes every terminal stdout chunk (60 events/sec) to re-render the billing table and sidebar!

### The Clean Handoff Contract Across Tiers

Define this exact 4-step lifecycle boundary in your Topology ADR whenever both static and live tiers exist:

1. **Creation / Selection (Static Tier - `platform/sessions/`):** A session card is purely a CRUD resource (ID, title, status metadata). Clicking "Open Session" does NOT spin up a WebSocket inside `platform/`. It emits a navigation/activation intent to the app shell (`apps/web/`).
2. **Activation & Registry (Shell Layer - `apps/web/` + `packages/shell/`):** The shell classifies routes into **Static Data Routes** (`platform/`) vs. **Live Process Routes** (`collaboration/`). A persistent **Session Registry** (living above route unmounts, outside React render trees) holds references to active `runtime/` instances by `sessionId`.
3. **Background Preservation (When Switching to `platform/billing/`):**
   - The `collaboration/viewports/` visual layer detaches or hides (stopping expensive DOM/Canvas repaints).
   - The underlying `runtime/connection/` + `runtime/process-mirror/` stays alive in the Session Registry, continuing to buffer events and respond to `packages/sync/` authority signals (like credit exhaustion) silently in the background.
   - **Crucial performance rule:** Subscriptions are scoped per `sessionId` and per slice (e.g., sidebar badge subscribes ONLY to `session.status`, never to raw terminal byte streams).
4. **Explicit Teardown (Process Death / Tab Close):** Only an explicit close/archive action, server termination event, or LRU idle eviction tears down the `runtime/` connection, clears buffers, and removes the entry from the Session Registry.

---

## Seam 4: Third-Party Vendor & Seam Containment

Third-party libraries and external services evolve on their own breaking schedules. Never let a vendor SDK type (`CodeMirror.EditorView`, `Stripe.Subscription`, `XTerm.Terminal`, `E2B.Sandbox`) cross into your core domain tiers.

- **Neutral UI/Infra Vendors** (xterm.js, CodeMirror, noVNC, Chart engines, OpenTelemetry): Seal inside `packages/adapters/` behind a narrow internal interface owned by your project.
- **Volatile Domain Integrations / External Rails** (GitHub, Slack, Linear, Stripe/ACH/SWIFT rails, data ingestion connectors): If vendor churn is a primary business tension, promote them to a dedicated `connectors/` or `rails/` tier with strict contract tests, idempotency wrappers, and retry/circuit-breaker boundaries.
