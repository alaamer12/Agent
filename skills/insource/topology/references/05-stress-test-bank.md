# Reference 05: Adversarial Topology Stress-Test Bank

Run **3 to 5 tests** from this bank during Gate 7 before declaring any topology finished. Pick the tests that attack the target product's sharpest structural risks, and **ALWAYS include Test 10 (Anti-Anchoring & Over-Engineering Check)**.

**Rule:** A stress test is not a rubber stamp. If your draft fails a test (requires circular imports, copy-pasting domain code, polluting the neutral substrate, violating a tier's defining question, or borrowing unearned folder names), **modify the topology until it passes** and document the adjustment.

---

## Test 1: The Second Consumer / Binary Shift

- **Attack:** Six months from now, leadership demands a second runnable entry point reusing 60% of the product (a CLI, desktop companion, mobile app, browser extension, or headless daemon).
- **Diagnostic Probes:**
  1. Can the new target import existing domain workflows without pulling in web routers, DOM globals, or shell layout code?
  2. Where do reusable workflows currently sit? Are they trapped inside a single UI entry point?
- **Failure Signature:** You have to copy-paste folders out of one entry point or create illegal target-to-target imports.
- **Pass Criterion:** Either multi-consumer reuse is cleanly supported by an explicit target-agnostic domain tier, OR the user `[USER-CONFIRMED]` permanent single-surface scope and explicitly accepted the extraction trade-off in exchange for simpler structure today.

---

## Test 2: The Mid-Flight Authority Mutation *(Relevant when decoupled peers share live authority)*

- **Attack:** While a live process, streaming job, collaborative session, or financial transfer is actively running:
  - Tenant quota/credits hit zero.
  - An admin revokes the active user's role or removes them from the workspace.
  - A policy changes or compliance triggers an account freeze.
- **Diagnostic Probes:**
  1. How fast must the active tier react? (Does it falsely rely on next-page refresh or DB polling when real-time enforcement was confirmed?)
  2. Does reacting require `<Writer Tier>` to directly import `<Enforcer Tier>`?
  3. What happens if the authority channel disconnects right when the mutation fires?
- **Failure Signature:** Direct peer-tier import, or "we'll just check the DB on the next button click" when real-time enforcement is required.
- **Pass Criterion:** Mutations flow through a neutral, versioned authority channel with explicit writer/enforcer contracts and reconnect reconciliation (OR `[USER-CONFIRMED]` next-request consistency proves no live channel is needed).

---

## Test 3: Non-Commutative Concurrency *(Relevant when multiple actors contend on live state)*

- **Attack:** Actor A, Actor B, and an autonomous worker/agent all act inside the same live context within the exact same second: Actor A triggers "Deploy", Actor B triggers "Cancel & Rollback", and the autonomous actor rewrites `config.ts`.
- **Diagnostic Probes:**
  1. Are read-only streams (broadcast), commutative edits (CRDT), and non-commutative intents (arbitration) cleanly separated?
  2. Who holds exclusive command authority, and how are stale-epoch intents rejected during an authority handoff?
  3. Does the autonomous actor bypass the human file-editing sync layer (the Third-Writer bug)?
- **Failure Signature:** Hand-waving "CRDT handles collaboration" or letting raw UI buttons send unarbitrated commands straight to the live transport.
- **Pass Criterion:** Explicit presence, authority, sequential intent arbitration, and third-writer file rules are owned by a clear boundary (or the product is `[USER-CONFIRMED]` single-actor).

---

## Test 4: The Background Navigation & State Preservation Test *(Relevant for dual-mode clients)*

- **Attack:** A user opens three live workspaces/sessions simultaneously, switches from Live View 1 to a static settings/billing screen, and switches back two minutes later.
- **Diagnostic Probes:**
  1. Did navigating to the static screen unmount the live connection or clear active buffers?
  2. While on the static screen, do 60Hz live stream updates cause the static form to lag or re-render?
  3. When the user explicitly closes Live View 2, is every listener, timer, and buffer cleanly destroyed (zero memory leaks)?
- **Failure Signature:** Live connection lifecycle is trapped inside a route component, OR raw stream events live in a single global context re-rendering the entire app.
- **Pass Criterion:** Clear handoff seam between the persistent Host Shell/Registry, detachable visual viewports, and background live-process handles.

---

## Test 5: The Hidden First-Class Citizen Inversion Test

- **Attack:** Inspect every depth-2 subfolder inside your largest or most technically impressive depth-1 tier.
- **Diagnostic Probes:**
  1. If you removed that depth-2 subfolder, would the product lose its defining identity or expose the core to high-churn external breakage?
  2. Does the parent tier actually exist solely as infrastructure serving that subfolder?
  3. If a stranger reads ONLY the depth-1 directory names, can they accurately describe what kind of product this repo builds?
- **Failure Signature:** The product's core differentiator or highest-churn external boundary is buried as an internal subfolder of a generic technical layer.
- **Pass Criterion:** Depth-1 directory names honestly express the product's primary modes of existence and purpose.

---

## Test 6: The Zero-Domain Leakage Audit (Neutral Substrate Purity)

- **Attack:** Try to publish every module inside your neutral substrate tier (except an explicitly designated thin boundary-contracts module) as a standalone open-source library for an unrelated company tomorrow.
- **Diagnostic Probes:**
  1. Does the pure UI module import analytics events, auth contexts, or business DTOs?
  2. Does a shared utils/helpers folder hold business schemas (`BillingPlan`, `InvoiceStatus`, `SessionState`) or domain state stores?
  3. Does a global `types/` module act as a coupling hub that forces every tier to rebuild when one domain changes an internal field?
- **Failure Signature:** Business nouns inside pure UI primitives, generic hooks, or neutral utility modules.
- **Pass Criterion:** Neutral substrate modules have zero product-domain imports and zero inbound knowledge of peer tiers.

---

## Test 7: The Junior Developer Blast-Radius Test

- **Attack:** A junior developer joins on Monday and is tasked with building a new settings screen, onboarding step, or standard CRUD endpoint without understanding distributed state machines, settlement invariants, or low-level engine internals.
- **Diagnostic Probes:**
  1. Using ONLY the Tier Contract Matrix, can they place every new file in under 10 seconds?
  2. Can a mistake in their PR accidentally corrupt live connections, accounting invariants, or sibling domains?
  3. Will CI automatically block them if they accidentally import a forbidden tier?
- **Failure Signature:** Juniors have to touch the same folder as the complex engine/invariant core, or boundary rules exist only in a wiki doc nobody reads.
- **Pass Criterion:** Repeatable product growth is quarantined in safe vertical lanes protected by automated static import checks.

---

## Test 8: The Third-Party Vendor Swap Test (Seam Containment)

- **Attack:** Next quarter, a critical vendor triples pricing or deprecates its API (editor engine, payment gateway, cloud sandbox, CRDT library, LLM SDK, or CRM connector).
- **Diagnostic Probes:**
  1. How many depth-1 tiers require code edits to complete the swap?
  2. Did vendor-specific types or error classes leak into core domain tiers or state machines?
- **Failure Signature:** Vendor SDK imports scattered across multiple top-level tiers.
- **Pass Criterion:** Vendor SDKs are completely sealed inside designated adapter/connector/rail boundaries behind project-owned interfaces.

---

## Test 9: The 5-Second Ambiguous File Placement Test

- **Attack:** Pick 5 tricky, boundary-straddling modules *specific to this product* (e.g., a status badge shown in global navigation, a resource picker shared between two domains, an error banner triggered by a cross-tier rule) and place each one using ONLY the Tier Contract Matrix.
- **Diagnostic Probes:**
  1. Does every module land unambiguously in one tier?
  2. Or do two tiers claim it equally?
- **Failure Signature:** "Well, it could go in either `<Tier A>` or `<Tier B>`, whichever feels right."
- **Pass Criterion:** Every tricky module has one deterministic home and an explicit cross-tier data flow with zero illegal peer imports.

---

## Test 10: The Anti-Anchoring, Stereotype Smell & Over-Engineering Check *(MANDATORY ON EVERY PROJECT)*

- **Attack:** Audit the proposed topology from the opposite direction: **did we borrow folder names from reference examples or invent unnecessary tiers?**
- **Diagnostic Probes:**
  1. **Vocabulary Anchoring Probe:** Check every depth-1 folder name. Did any name (`runtime/`, `platform/`, `collaboration/`, `capabilities/`, `apps/`, `packages/sync/`, `ledger-core/`, `domains/`) creep in simply because it appeared in the case studies? If so, prove the exact underlying tension is `[OBSERVED]`/`[USER-CONFIRMED]` AND test whether a simpler or more product-native name from this repo's own vocabulary is clearer.
  2. **Deletion Rent Probe:** Try deleting or merging each non-obvious depth-1 tier. What concrete breakage occurs today?
  3. **Junk-Drawer Probe:** Are any stereotype names (`utils/`, `misc/`, `common/`, `helpers/`, `system1/`, `v2/`) still surviving at root?
  4. **Speculation Probe:** Does any tier exist "just in case we need it someday" with zero confirmed tension behind it?
- **Failure Signature:** Borrowing a multi-tier naming scheme from an unrelated case study, wrapping a single-target app in `apps/` + `packages/` without justification, or keeping a tier with zero confirmed tension.
- **Pass Criterion:** Minimal, honest tier count where every single top-level directory uses product-native vocabulary and pays clear structural rent.
