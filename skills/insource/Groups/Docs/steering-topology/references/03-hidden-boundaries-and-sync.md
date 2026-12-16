# Reference 03: Conditional Hidden Seams — Cross-Tier Sync, Concurrency & Lifecycle Handoffs

Most complex architecture documents look brilliant until two "independent" tiers have to interact under real-world pressure. The hardest engineering complexity often lives **in the space between tiers**, not inside them.

**Applicability Gate (Read First):**
Do **NOT** force all four seams below onto every repository. Only read and apply the seams triggered by your product's `[OBSERVED]` or `[USER-CONFIRMED]` tensions:

- **Seam 1 (Cross-Tier Contracts & Live Authority):** Apply *Lightweight Contracts* for request-driven apps; apply a *Live Authority Channel* **only** when a mutation in one tier must interrupt an active process or rail mid-flight.
- **Seam 2 (Multi-Actor Concurrency & Arbitration):** Apply **only** when multiple actors (humans, background workers, AI agents) contend on the same live context. Otherwise mark `N/A`.
- **Seam 3 (Static-to-Live Client Handoff):** Apply **only** when one client UI hosts both static request-driven screens and persistent live process viewports. Otherwise mark `N/A`.
- **Seam 4 (Vendor & External Seam Containment):** Apply whenever volatile third-party SDKs, APIs, or settlement rails exist.

---

## Seam 1: Cross-Tier Contracts & Live Authority Channels

### Level 1: Standard Cross-Tier Contracts (Default for Request-Driven & Multi-Binary Products)

When peer tiers must stay isolated without live mid-flight interruption, **do not over-engineer a real-time event bus**. Use the simplest contract that preserves boundary integrity:

- **Isolated vertical domains** (e.g., `compute/` referencing a resource owned by `networking/`): exchange narrow **typed Resource URNs / IDs** and navigate via shell route intents — never import a sibling domain's internal state or UI.
- **Multi-binary capability composition** (e.g., two domain capabilities coordinating across desktop/headless targets): communicate through a narrow, typed **bridge / contract interface** in the neutral substrate so capabilities never hard-couple to each other's internals.
- **Control plane vs. execution workers**: publish versioned, immutable **command/job envelopes** through a shared contracts module.

### Level 2: Live Cross-Tier Authority Channels *(Only When Mid-Flight Enforcement Is Confirmed)*

When two isolated tiers operate at different clocks and an authority change in `<Authority Writer Tier>` must interrupt active execution in `<Live Execution Tier>` immediately (not on the next page refresh or 30-second poll):

- **Fintech example:** A fraud trigger in `<Compliance Tier>` freezes an account while transfers are mid-settlement in `<Settlement Rails Tier>`.
- **Data pipeline example:** A tenant hits a hard compute quota or triggers a kill-switch in `<Control Plane Tier>` while workers are streaming jobs in `<Execution Plane Tier>`.
- **Collaborative workspace example:** Credits hit zero or a member's role is revoked in `<Account/Admin Tier>` while a live agent session is running in `<Live Execution Tier>`.

#### Why Naive Solutions Fail

| Naive Fix | Why It Breaks |
| --- | --- |
| **Database + Periodic Polling** | Too slow and wasteful. Waiting 30 seconds to stop a frozen transfer, revoked user, or runaway worker leaks compute/money and creates a security hole. |
| **Direct Peer Import (`<Writer Tier>` imports `<Live Execution Tier>`)** | Instantly destroys tier isolation, creates circular dependencies, and lets routine admin edits break live execution lifecycles. |
| **Global God Store (`shared/store/everything.ts`)** | Turns the neutral substrate into a monolithic shared state bucket with zero ownership clarity. |

#### The Honest Architecture: A Neutral Live Authority Channel

Place a narrow, strictly typed **Authority Event Bus / Contract Channel** inside your neutral substrate (for example: `<neutral-substrate>/authority/` or `<neutral-substrate>/contracts/`). It contains **zero domain UI, zero business workflows, and zero imports from any peer tier**.

```text
<neutral-substrate>/<authority-channel>/
├── envelopes/
│   ├── authority-envelope.ts   # Versioned envelope: { id, seq, issuedAt, scopeId, kind, payload }
│   └── <signal-group>.ts       # Narrow, typed domain-boundary events (e.g. QuotaExhausted, AccessRevoked, AccountFrozen)
├── transport/
│   └── authority-stream.ts     # Server-pushed SSE / WebSocket / PubSub subscriber with reconnect + catch-up
└── index.ts                    # Typed publish (writer) and subscribe (enforcer) interfaces only
```

#### Strict Directionality: Writers vs. Enforcers

Every authority signal has **one authoritative writer** and **one or more local enforcers**:

- **Writer (`<Authority Writer Tier>`):** Publishes the typed authority event when server truth changes. It **never** imports or invokes methods on `<Live Execution Tier>`.
- **Enforcer (`<Live Execution Tier>` / `<Active Viewport Tier>`):** Subscribes to the neutral channel and transitions its own local state machine (e.g., pausing execution, halting settlement, locking edits, or displaying a non-destructive notice).
- **Result:** Peer tiers maintain zero direct imports while reacting in real time.

#### Subtle Production Edge Cases to Address in the ADR

1. **Client UI vs. Server Authority:** Never enforce security, billing, or compliance *only* in client state. The server/core must enforce revocation or freeze on the actual API/worker/rail boundary, while the live authority channel keeps local state machines immediately synchronized with server truth.
2. **Disconnect & Missed-Event Catch-Up:** Every authority event needs a monotonic sequence number (`seq`) or snapshot-on-reconnect handshake so a brief disconnect never misses a revocation or freeze signal.
3. **Degraded Mode Semantics:** Define explicitly whether losing the authority channel fails **closed** (e.g., compliance freeze or security revocation -> halt mutating actions until reconnected) or fails **open with warning** (e.g., non-critical preference sync).

---

## Seam 2: Concurrency & Arbitration Taxonomy *(Conditional — Multi-Actor Live Contexts Only)*

When a product allows multiple actors (humans, workers, or AI agents) inside the same live context, teams routinely assume "real-time multiplayer = CRDT." That assumption causes catastrophic bugs whenever actions have irreversible real-world side effects.

### The Three Concurrent Layers

A single live collaborative context can run **one, two, or all three** concurrency models simultaneously. Your topology must keep them separated:

| Layer | Examples | Mathematical Property | Correct Mechanism | What Fails If Misclassified |
| --- | --- | --- | --- | --- |
| **1. Pure Observation** | Live logs, terminal stdout, telemetry ticks, video/screen stream, worker progress | Read-only broadcast | **Fan-Out Broadcast** — server streams identical frames to all connected observers. | Using CRDT wastes CPU/bandwidth on append-only telemetry that has zero merge conflicts. |
| **2. Commutative Data Edits** | Two humans editing the same markdown/code file, moving shapes on a design canvas | Order-independent (`A + B == B + A` after convergence) | **CRDT / OT (`Yjs`, `Automerge`)** — automatic deterministic merge. | Using hard locks ruins UX; ignoring the *Autonomous Third-Writer* case corrupts human edits (see below). |
| **3. Non-Commutative Intents** | "Deploy to prod" vs. "Rollback", running shell commands, approving a destructive migration, executing a transfer | Order-dependent & side-effectful (`A then B != B then A`; cannot undo real-world side effects) | **Explicit Authority + Sequential Arbitration** | **CRDT completely breaks.** Merging or blindly racing two conflicting intents executes corrupted real-world actions. |

### The Subtle Edge Case: Autonomous Agent / Worker as a "Third Writer"

Even inside Layer 2 (where CRDT works cleanly between two humans), introducing an autonomous agent or background job creates a hidden conflict:

- Human A is typing inside a shared document (character-level CRDT ops).
- An autonomous agent patches the underlying file directly on disk.
- **Hidden trap:** If the autonomous writer bypasses the CRDT document, it silently clobbers Human A's unsaved edits (or CRDT sync overwrites the agent's patch).
- **Architectural contract:** Explicitly choose and document one model in the ADR:
  - *Option A (Unified CRDT Participant):* Autonomous edits are applied as CRDT diffs against the shared document.
  - *Option B (Explicit Turn / Lock Authority):* While the autonomous actor holds a write lease on a resource, human editors switch to read-only observation or patch-proposal mode until the lease yields.

### Anatomy of Non-Commutative Coordination *(Only When Layer 3 Exists)*

When Layer 3 is confirmed, your coordination boundary (named in your product's own vocabulary) needs four explicit responsibilities:

1. **Presence:** Tracks who is currently connected, what view they are watching, and heartbeat/liveness (ephemeral state; dies on disconnect).
2. **Explicit Authority:** Non-democratic ownership of command rights ("who holds the wheel"):
   - **Driver / Controller:** Holds exclusive right to issue mutating intents.
   - **Co-pilot / Observer:** Receives broadcast streams, can comment or request control, cannot fire conflicting commands directly.
   - **Atomic Handoff Protocol:** Request -> Grant (or Admin Force-Takeover via the authority channel) -> Atomic authority epoch increment (`authorityEpoch++`).
3. **Sequential Intent Arbitration:** Gatekeeper sitting in front of the execution target:
   - Rejects any intent tagged with a stale `authorityEpoch` (prevents race conditions during handoff).
   - Sequences valid intents one at a time; blocks or prompts confirmation if a queued intent invalidates an in-flight action.
4. **Shared Viewports / Lenses:** Render read-only streams from the execution substrate and route user inputs through Authority + Arbitration rather than talking raw to the transport socket.

---

## Seam 3: Static-to-Live Lifecycle & Navigation Handoff *(Conditional — Dual-Mode Clients Only)*

Apply this seam **only** when one frontend/desktop application must switch cleanly between live autonomous process screens and static CRUD screens (e.g., billing, settings, resource lists) without killing active connections, losing buffers, or freezing static views.

### Where Naive Topologies Break

If a live WebSocket or engine loop is mounted inside a standard route component:
- Navigating to `/settings` unmounts the route -> kills the live connection -> loses scrollback and in-flight state.
- Moving everything into one giant global React/Vue Context causes 60Hz live stream updates to re-render static forms and sidebars on every frame.

### The Clean 4-Step Handoff Contract Across Tiers

1. **Creation / Selection (`<Static Views Tier>`):** A list item (session card, job card, project row) is purely a CRUD record. Clicking "Open" does NOT spin up sockets inside the static tier — it emits a navigation/activation intent to the host shell.
2. **Activation & Registry (`<Host Shell>`):** The shell distinguishes **Static Routes** from **Live Process Routes**. A persistent **Active Instance Registry** (living above route unmounts, outside UI render trees) holds live process handles keyed by ID.
3. **Background Preservation (When Navigating to a Static Route):**
   - The visual viewport detaches or hides (stopping expensive DOM/Canvas repaints).
   - The underlying live connection/mirror stays alive inside the Registry, buffering events and responding to authority signals silently in the background.
   - **Performance invariant:** UI chrome (e.g., sidebar status dots) subscribes *only* to coarse status summaries, never to raw high-frequency byte/frame streams.
4. **Explicit Teardown:** Only an explicit close/archive action, server termination event, or LRU idle eviction tears down the connection, clears buffers, and removes the handle from the Registry.

---

## Seam 4: Third-Party Vendor & Seam Containment

Third-party libraries and external services evolve on their own breaking schedules. Never let a vendor SDK type (`CodeMirror.EditorView`, `Stripe.Subscription`, `XTerm.Terminal`, `E2B.Sandbox`, `OpenAI.ChatCompletion`) leak into core domain tiers.

- **Neutral UI / Infra Vendors** (editors, terminal emulators, chart engines, telemetry SDKs): Seal inside your neutral substrate's adapters folder behind a narrow interface owned by your project.
- **Volatile Domain Integrations / External Rails** (GitHub, Slack, payment rails, bank networks, ETL data sources): When third-party churn is a primary business tension, elevate them to a dedicated boundary tier with contract tests, idempotency wrappers, and retry/circuit-breaker isolation.
