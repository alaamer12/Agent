# Topology Architecture Decision Record (ADR)

Use this template for the final deliverable after passing the Confirmation Checkpoint and all applicable Discovery Gates.

**Template Discipline:** Replace every `<placeholder>` with names earned from THIS product's own ontology. Omit or write a 1-line `N/A` proof for any conditional section that does not apply — never invent tiers or seams to fill blank sections.

---

# Project Topology ADR: `<Project Name>`

- **Status:** Confirmed / Proposed
- **Mode:** Greenfield / Brownfield Migration
- **Primary Stack:** `<observed or confirmed stack>`

---

## 1. Product Ontology Card

- **What this product fundamentally is:** `<1-2 crisp sentences defining the product's core reality beneath its UI>`
- **Dominant structural tensions:**
  - **`<Tension 1>`:** `<exact reason this pressure shapes the root directories>`
  - **`<Tension 2 (if any)>`:** `<exact reason>`
- **Why this exact tier count (Minimality Proof):** `<1-2 sentences proving why every depth-1 tier earns its rent and why fewer tiers would break>`
- **Rejected stereotypes & borrowed patterns:**
  - **`<Rejected pattern, e.g. generic features/, Clean Architecture, or an unrelated multi-tier topology>`:** `<exact reason it fails or over-engineers this product>`

---

## 2. Evidence & Assumption Ledger

| Dimension | Fact / Decision | Status | Source / Evidence |
| --- | --- | --- | --- |
| Runnable targets / binaries | `<e.g. Single web app / Dual binary / API + worker>` | `[OBSERVED]` / `[USER-CONFIRMED]` | `<file path or user confirmation>` |
| Execution & time model | `<e.g. Request-driven CRUD / Autonomous live process / Batch pipeline>` | `[OBSERVED]` / `[USER-CONFIRMED]` | `<evidence>` |
| Concurrency & authority | `<e.g. Single-actor / Commutative CRDT / Non-commutative arbitration>` | `[OBSERVED]` / `[USER-CONFIRMED]` | `<evidence>` |
| Cross-tier freshness & contracts | `<e.g. Standard contracts / Async envelopes / Immediate live authority bus>` | `[OBSERVED]` / `[USER-CONFIRMED]` | `<evidence>` |
| Team & blast-radius needs | `<e.g. Isolated vertical lanes / Invariant protection / Small core team>` | `[OBSERVED]` / `[USER-CONFIRMED]` | `<evidence>` |

*(If the user requested proceeding without pausing on an unknown, mark that row `[ASSUMED - VERIFY BEFORE IMPLEMENTING]` and state how the topology changes if the assumption flips.)*

---

## 3. Tier Contract Matrix

*(Include only the exact number of tiers earned by this product — whether 2, 3, 4, or more.)*

| Tier | Single Defining Question (Binary Yes/No) | Allowed Knowledge | Constitutional Prohibitions (Forbidden Knowledge / Actions) | Allowed Outbound Dependencies |
| --- | --- | --- | --- | --- |
| `<tier-1>/` | `<5-second placement question>` | `<What it models>` | `<Violation-shaped prohibitions>` | `<Allowed tiers>` |
| `<tier-2>/` | `<5-second placement question>` | `<What it models>` | `<Violation-shaped prohibitions>` | `<Allowed tiers>` |
| `<neutral-substrate>/` | `Does this have zero product-domain knowledge?` | `<Pure primitives, neutral envelopes, sealed adapters>` | `Zero business nouns, tenant schemas, or upper-tier imports` | `Internal acyclic DAG only` |

---

## 4. Annotated Root ASCII Tree (Depth 1-2 Only)

```text
<project-root>/
├── <tier-1>/                    # <Ontological role derived from defining question>
│   ├── <child-a>/               # <Specific responsibility>
│   └── <child-b>/               # <Specific responsibility>
├── <tier-2>/                    # <Ontological role derived from defining question>
│   └── ...
└── <neutral-substrate>/         # <Zero-domain substrate & typed cross-tier contracts (if needed)>
    └── ...
```

---

## 5. Hidden Seams & Cross-Tier Contracts

*(Include ONLY the sub-sections applicable to this product. Write a crisp 1-line `N/A` proof for any sub-section not triggered by confirmed tensions.)*

### 5.1 Cross-Tier Contracts / Live Authority Channel

*(If request-level contracts or typed IDs/envelopes suffice, document the contract boundary simply and explicitly state "No live real-time authority bus required." If mid-flight real-time authority propagation is confirmed, specify it below:)*

- **Contract / Channel Location:** `<neutral contract/channel module path>`
- **Communication Mechanism & Degraded Semantics:** `<Typed DTOs / Async envelopes / Fail-closed or fail-open live stream + reconnect catch-up>`
- **Cross-Tier Signals / Contracts:**

| Signal / Contract | Authoritative Producer / Writer | Consumer / Local Enforcer(s) | Server / Core Guarantee |
| --- | --- | --- | --- |
| `<Signal or Contract A>` | `<Owning Tier / Module>` | `<Consuming Tier(s)>` | `<Authoritative enforcement rule>` |
| `<Signal or Contract B>` | `<Owning Tier / Module>` | `<Consuming Tier(s)>` | `<Authoritative enforcement rule>` |

### 5.2 Static-to-Live Lifecycle & Navigation Handoff *(Conditional — Omit or mark N/A if no client-side live autonomous process exists)*

- **Creation / Selection:** `<How static screens hand an entity ID to the host shell without opening live connections>`
- **Background Preservation:** `<Where active live instances survive outside route unmounts; how high-frequency streams avoid re-rendering static views>`
- **Teardown & Eviction:** `<Exact conditions that destroy connections and clear buffers>`

### 5.3 Third-Party Vendor Seam Containment *(Conditional — Omit or mark N/A if no volatile external SDKs/rails exist)*

- **Neutral infrastructure adapters:** `<Sealed wrapper location and owned interface boundary>`
- **Volatile domain integrations / external rails:** `<Dedicated boundary with idempotency & versioned contracts>`

---

## 6. Concurrency & Authority Model

*(If confirmed single-actor request-driven workflow, write: "N/A — single-actor workflow with no concurrent live contention." Otherwise classify all applicable layers:)*

- **Layer 1 - Pure Observation (Broadcast):** `<Read-only fan-out streams with zero conflicts>`
- **Layer 2 - Commutative Data Edits (CRDT/OT):** `<Automatic convergence scope + rule for autonomous third-writer if applicable>`
- **Layer 3 - Non-Commutative Intents (Arbitration):** `<Presence, explicit command authority, atomic handoff epoch rules, and sequential arbitration contract>`

---

## 7. Adversarial Stress-Test Report

*(Must run 3-5 product-relevant tests from the Stress-Test Bank, ALWAYS including Test 10: Anti-Anchoring & Over-Engineering Check.)*

| # | Adversarial Test (from Stress-Test Bank) | Probe & Impact on This Topology | Structural Adjustment Made (If Any) | Verdict |
| --- | --- | --- | --- | --- |
| 1 | `Test 10: Anti-Anchoring & Over-Engineering Check` | `<Verify every tier name is product-native, zero borrowed boilerplate, and every tier pays rent>` | `<None / Exact change made>` | Pass |
| 2 | `<Relevant Test Name>` | `<Concrete trace showing how tiers absorb the attack>` | `<None / Exact change made>` | Pass |
| 3 | `<Relevant Test Name>` | `<Concrete trace>` | `<None / Exact change made>` | Pass |
| 4 | `<Relevant Test Name>` | `<Concrete trace>` | `<None / Exact change made>` | Pass |

---

## 8. Enforcement Blueprint

### 8.1 Dependency Direction Matrix

| From \ To | `<tier-1>/` | `<tier-2>/` | `<neutral-substrate>/` |
| --- | --- | --- | --- |
| `<tier-1>/` | Internal Only | `<Allowed / Forbidden / Via Contract Only>` | Allowed |
| `<tier-2>/` | Forbidden | `<Internal Only / Sibling Isolated>` | Allowed |
| `<neutral-substrate>/` | Forbidden | Forbidden | Internal Acyclic DAG |

### 8.2 Ready-to-Paste `AGENTS.md` Governance Snippet

```markdown
<!-- Tailored governance rules for this exact repository -->
```

### 8.3 Stack-Matched Static Boundary Check

- **Tool:** `<stack-matched tool: dependency-cruiser / eslint-plugin-boundaries / import-linter / Cargo workspace / depguard / NetArchTest>`
- **CI Rule Configuration:**

```text
<!-- Concrete runnable rule blocking every Forbidden cell above -->
```

---

## 8.4 Viber Documentation Topology & Pattern-First Authority

- **Documentation Topology:** `<project-driven | feature-driven>` at `<docs-root>/` (mirroring `AGENTS.md ## Viber`).
- **Promotion Law (if `feature-driven`):** Shared `_<primitive>/` owners referenced by 2+ features live strictly in `<docs-root>/_shared/<lens>/_*` (never copied per feature).
- **Tree Authority Label:** Root trees above are `<Observed current snapshot | Approved target | Illustrative example>`; growable folders marked `...` state their exact extension rule.

---

## 9. Brownfield Strangler-Fig Migration Plan *(Brownfield Only - Omit for Greenfield)*

1. **Phase 1 (Freeze):** Add Topology ADR, `AGENTS.md` snippet, and CI boundary check in baseline/ratchet mode so zero new violations enter.
2. **Phase 2 (Substrate):** Purify `<neutral-substrate>/` and establish `<contract-seam>/` so peer tiers have a legal boundary for shared contracts.
3. **Phase 3 (Highest Tension First):** Extract `<highest-tension tier>` behind a clean public entry point while keeping builds green.
4. **Phase 4 (Drain Baseline):** Move remaining modules slice-by-slice until legacy violation baseline hits 0.
5. **Phase 5 (Delete Legacy):** Remove old stereotype folders and switch CI boundary checks to strict zero-violation mode.
