# Reference 05: Adversarial Topology Stress-Test Bank

Run at least **3 to 5 tests** from this bank during Gate 7 before declaring any topology finished. Pick the tests that attack the target product's sharpest structural risks.

**Rule:** A stress test is not a rubber stamp. If your draft fails a test (requires circular imports, copy-pasting domain code, polluting `packages/`, or violating a tier's defining question), **modify the topology until it passes** and document the adjustment.

---

## Test 1: The Second Consumer / Binary Shift

- **Attack:** Six months from now, leadership demands a second runnable entry point reusing 60% of the product (a CLI, desktop companion, mobile app, browser extension, or headless daemon).
- **Diagnostic Probes:**
  1. Can the new target import existing domain workflows without pulling in web routers, DOM globals, or shell layout code?
  2. Where do reusable workflows currently sit? Are they trapped inside `apps/web/`?
- **Failure Signature:** You have to copy-paste folders out of `apps/web/` or reach across apps (`apps/cli` importing `apps/web`).
- **Pass Criterion:** Either multi-consumer reuse is cleanly supported (e.g., via `capabilities/`), OR the user `[USER-CONFIRMED]` single-surface scope and explicitly accepted the extraction trade-off.

---

## Test 2: The Mid-Flight Authority Mutation

- **Attack:** While a live process, streaming job, collaborative session, or financial flow is actively running:
  - Tenant credits/quota hit zero.
  - An admin revokes the active user's role or removes them from the workspace.
  - An org policy/playbook changes or compliance triggers an account freeze.
- **Diagnostic Probes:**
  1. How many milliseconds until the active tier reacts? (Does it falsely rely on next-page refresh or DB polling?)
  2. Does reacting require Tier A (e.g., `platform/`) to directly import Tier B (e.g., `runtime/` or `collaboration/`)?
  3. What happens if the sync channel disconnects right when the mutation fires?
- **Failure Signature:** Direct peer-tier import, or "we'll just check the DB on the next button click" when real-time enforcement is required.
- **Pass Criterion:** Mutations flow through a neutral, versioned authority/sync channel (`packages/sync/` or `packages/authority/`) with explicit writer/enforcer contracts and reconnect reconciliation.

---

## Test 3: Non-Commutative Concurrency (Two Humans + One Autonomous Agent)

- **Attack:** Human A, Human B, and an autonomous agent (or background worker) all act inside the same live session within the exact same second: Human A clicks "Deploy", Human B types "Cancel & Rollback", and the Agent rewrites `config.ts`.
- **Diagnostic Probes:**
  1. Are read-only streams (broadcast), commutative edits (CRDT), and non-commutative intents (arbitration) cleanly separated?
  2. Who holds "the wheel" (explicit authority), and how are stale-epoch intents rejected during a wheel handoff?
  3. Does the Agent bypass the human file-editing sync layer (the Third-Writer bug)?
- **Failure Signature:** Hand-waving "CRDT handles collaboration" or letting raw UI buttons send unarbitrated commands straight to the WebSocket.
- **Pass Criterion:** Explicit presence, authority, sequential intent arbitration, and third-writer file rules are owned by a clear tier (or the product is `[USER-CONFIRMED]` strictly single-actor).

---

## Test 4: The Background Navigation & State Preservation Test

- **Attack:** A user opens three live sessions/workspaces simultaneously, switches from Session 1 to `/billing` to update a credit card, and switches back to Session 1 two minutes later.
- **Diagnostic Probes:**
  1. Did navigating to `/billing` unmount the live WebSocket or clear terminal/editor scrollback?
  2. While the user is on `/billing`, do 60Hz terminal stdout frames cause the billing form to lag or re-render?
  3. When the user explicitly closes Session 2, is every listener, timer, and buffer cleanly destroyed (zero memory leaks)?
- **Failure Signature:** Live connection lifecycle is trapped inside a route page component, OR raw stream events live in a single global context re-rendering the entire app.
- **Pass Criterion:** Clear handoff seam between the persistent Shell/Session Registry, the detachable visual viewport, and the background `runtime/` process mirror.

---

## Test 5: The Hidden First-Class Citizen Inversion Test

- **Attack:** Inspect every depth-2 subfolder inside your largest or most technically impressive depth-1 tier.
- **Diagnostic Probes:**
  1. If you removed that depth-2 subfolder, would the product lose its defining identity?
  2. Does the parent tier actually exist solely as infrastructure serving that subfolder?
  3. If a stranger reads ONLY the depth-1 directory names, can they accurately describe what kind of product this repo builds?
- **Failure Signature:** `collaboration/`, `compliance/`, or `connectors/` buried inside `runtime/`, `backend/`, or `features/`.
- **Pass Criterion:** Depth-1 directory names honestly express the product's primary modes of existence and purpose.

---

## Test 6: The Zero-Domain Leakage Audit (`packages/` Purity)

- **Attack:** Try to publish every folder inside `packages/` (except explicitly designated thin `contracts/`/`sync/` boundary envelopes) as a standalone open-source library for an unrelated company tomorrow.
- **Diagnostic Probes:**
  1. Does `packages/ui/` import analytics events, auth contexts, or business DTOs?
  2. Does `packages/shared/` hold `BillingPlan`, `SessionStatus`, or domain Zustand stores?
  3. Does `packages/types/` act as a global coupling hub that forces every tier to rebuild when one feature changes a field?
- **Failure Signature:** Business nouns inside `packages/ui/`, `packages/hooks/`, or `packages/utils/`.
- **Pass Criterion:** Neutral substrate packages have zero product-domain imports and zero inbound knowledge of peer tiers.

---

## Test 7: The Junior Developer Blast-Radius Test

- **Attack:** A junior developer joins on Monday and is tasked with building a new settings screen, onboarding step, or standard CRUD view without understanding distributed systems, WebSockets, XState machines, or ledger math.
- **Diagnostic Probes:**
  1. Using ONLY the Tier Contract Matrix, can they place every new file in under 10 seconds?
  2. Can a mistake in their PR accidentally corrupt live VM connections, accounting invariants, or sibling domains?
  3. Will CI automatically block them if they accidentally import a forbidden tier?
- **Failure Signature:** Juniors have to touch the same folder as the live runtime/engine, or boundary rules exist only in a wiki doc nobody reads.
- **Pass Criterion:** Repeatable product growth is quarantined in safe vertical tiers protected by automated static import checks.

---

## Test 8: The Third-Party Vendor Swap Test (Seam Containment)

- **Attack:** Next quarter, a critical vendor triples pricing or deprecates its API (CodeMirror -> Monaco, Stripe -> Adyen, e2b -> Modal, Yjs -> Automerge, OpenAI SDK -> multi-provider gateway).
- **Diagnostic Probes:**
  1. How many depth-1 tiers require code edits to complete the swap?
  2. Did vendor-specific types or error classes leak into core domain tiers or state machines?
- **Failure Signature:** Vendor SDK imports scattered across `platform/`, `collaboration/`, and `runtime/`.
- **Pass Criterion:** Vendor SDKs are completely sealed inside `packages/adapters/`, `connectors/`, or `rails/` behind project-owned interfaces.

---

## Test 9: The 5-Second Ambiguous File Placement Test

- **Attack:** Pick 5 tricky, boundary-straddling modules for this specific product (e.g., "Session status dot shown in the global sidebar", "Playbook selector dropdown inside an active agent chat", "Permission error toast during a live transfer") and place each one using ONLY the Tier Contract Matrix.
- **Diagnostic Probes:**
  1. Does every module land unambiguously in one tier?
  2. Or do two tiers claim it equally?
- **Failure Signature:** "Well, it could go in either `platform/` or `runtime/`, whichever feels right."
- **Pass Criterion:** Every tricky module has one deterministic home and an explicit cross-tier data flow (e.g., shell reads status summary via `packages/sync/`, never importing `runtime/` internals).

---

## Test 10: The Stereotype Smell & Over-Engineering Check

- **Attack:** Audit the proposed topology from the opposite direction: **did we invent unnecessary tiers?**
- **Diagnostic Probes:**
  1. Try deleting each non-obvious depth-1 tier. What concrete breakage occurs?
  2. Are there any junk-drawer names (`utils/`, `misc/`, `common/`, `helpers/`, `system1/`, `v2/`) still surviving?
  3. Is every tier backed by an `[OBSERVED]` or `[USER-CONFIRMED]` tension rather than speculative future-proofing?
- **Failure Signature:** A tier exists "just in case we need it someday" with zero confirmed tension behind it.
- **Pass Criterion:** Minimal, honest tier count where every single top-level directory earns its existence.
