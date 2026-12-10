# Topology Architecture Decision Record (ADR)

Use this template for the final deliverable after passing the Confirmation Checkpoint and all 7 Discovery Gates.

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
  - **`<Tension 2>`:** `<exact reason, if applicable>`
- **Rejected stereotypes and why they fail here:**
  - **`<Rejected pattern, e.g. features/ or generic 2-tier monorepo>`:** `<exact structural failure mode on this product>`

---

## 2. Evidence & Assumption Ledger

| Dimension | Fact / Decision | Status | Source / Evidence |
| --- | --- | --- | --- |
| Runnable targets / binaries | `<e.g. Web app + Worker daemon>` | `[OBSERVED]` / `[USER-CONFIRMED]` | `<file path or user confirmation>` |
| Control & time ownership | `<Static CRUD vs. Live process>` | `[OBSERVED]` / `[USER-CONFIRMED]` | `<evidence>` |
| Concurrency & authority | `<Single-actor / CRDT / Non-commutative arbitration>` | `[OBSERVED]` / `[USER-CONFIRMED]` | `<evidence>` |
| Cross-tier live freshness | `<Immediate authority bus vs. Eventual/next-request>` | `[OBSERVED]` / `[USER-CONFIRMED]` | `<evidence>` |
| Team & blast-radius needs | `<e.g. Safe vertical lanes for juniors>` | `[OBSERVED]` / `[USER-CONFIRMED]` | `<evidence>` |

*(If the user requested proceeding without pausing on an unknown, mark that row `[ASSUMED - VERIFY BEFORE IMPLEMENTING]` and state how the topology changes if the assumption flips.)*

---

## 3. Tier Contract Matrix

| Tier | Single Defining Question (Binary Yes/No) | Allowed Knowledge | Constitutional Prohibitions (Forbidden Knowledge / Actions) | Allowed Outbound Dependencies |
| --- | --- | --- | --- | --- |
| `<tier-1>/` | `<5-second placement question>` | `<What it models>` | `<Violation-shaped prohibitions>` | `<Allowed tiers>` |
| `<tier-2>/` | `<5-second placement question>` | `<What it models>` | `<Violation-shaped prohibitions>` | `<Allowed tiers>` |
| `<tier-3>/` | `<5-second placement question>` | `<What it models>` | `<Violation-shaped prohibitions>` | `<Allowed tiers>` |
| `<neutral>/` | `Does this have zero product-domain knowledge?` | `<Pure primitives, neutral envelopes, sealed adapters>` | `Zero business nouns, tenant schemas, or upper-tier imports` | `Internal acyclic DAG only` |

---

## 4. Annotated Root ASCII Tree (Depth 1-2 Only)

```text
<project-root>/
├── <tier-1>/                    # <Ontological role derived from defining question>
│   ├── <child-a>/               # <Specific responsibility>
│   └── <child-b>/               # <Specific responsibility>
├── <tier-2>/                    # <Ontological role derived from defining question>
│   └── ...
└── <neutral>/                   # <Zero-domain substrate & typed cross-tier contracts>
    └── ...
```

---

## 5. Hidden Seams, Live Authority Sync & Lifecycle Handoff

### 5.1 Live Cross-Tier Authority & Sync Channel

*(If Gate 5 proved strict request-level independence, state "No live authority channel required" and explain why. Otherwise specify every live cross-tier signal explicitly:)*

- **Neutral Channel Location:** `<e.g. packages/sync/ or packages/authority/>`
- **Disconnect / Degraded Semantics:** `<Fail-closed vs. Fail-open with warning + sequence catch-up on reconnect>`
- **Authority Signals:**

| Event / Signal | Authoritative Writer | Local Enforcer(s) | Server-Side Enforcement Guarantee |
| --- | --- | --- | --- |
| `<e.g. CreditsExhausted>` | `<e.g. platform/billing/>` | `<e.g. runtime/, collaboration/>` | `<e.g. VM gateway halts execution independently of UI>` |
| `<e.g. MemberRevoked>` | `<e.g. platform/team/>` | `<e.g. collaboration/authority/>` | `<e.g. Socket token invalidated immediately>` |

### 5.2 Static-to-Live Lifecycle & Navigation Handoff *(Omit if no live process tier exists)*

- **Creation / Selection:** `<How static tier hands an entity ID to the shell without opening connections>`
- **Background Preservation:** `<Where active runtime instances live outside route unmounts; how high-frequency streams avoid re-rendering static screens>`
- **Teardown & Eviction:** `<Exact conditions that destroy connections and clear buffers>`

### 5.3 Third-Party Vendor Seam Containment

- **Neutral infrastructure adapters:** `<e.g. packages/adapters/ sealing xterm, CodeMirror, noVNC>`
- **Volatile domain seams:** `<e.g. connectors/ or rails/ with idempotency & versioned contracts>`

---

## 6. Concurrency & Authority Model

*(State "Single-actor synchronous CRUD - no concurrent live contention" if confirmed; otherwise classify all three layers:)*

- **Layer 1 - Pure Observation (Broadcast):** `<What streams fan out read-only with zero conflicts>`
- **Layer 2 - Commutative Data Edits (CRDT/OT):** `<Where automatic merging applies + explicit rule for Agent-as-Third-Writer if applicable>`
- **Layer 3 - Non-Commutative Intents (Arbitration):** `<Presence tracking, explicit driver/co-pilot authority, wheel handoff epoch rules, and sequential IntentArbiter contract>`

---

## 7. Adversarial Stress-Test Report

| # | Adversarial Test (from Stress-Test Bank) | Probe & Impact on This Topology | Structural Adjustment Made (If Any) | Verdict |
| --- | --- | --- | --- | --- |
| 1 | `<Test Name>` | `<Concrete trace showing how tiers absorb the attack>` | `<None / Exact change made>` | Pass |
| 2 | `<Test Name>` | `<Concrete trace>` | `<None / Exact change made>` | Pass |
| 3 | `<Test Name>` | `<Concrete trace>` | `<None / Exact change made>` | Pass |
| 4 | `<Test Name>` | `<Concrete trace>` | `<None / Exact change made>` | Pass |

---

## 8. Enforcement Blueprint

### 8.1 Dependency Direction Matrix

| From \ To | `<tier-1>/` | `<tier-2>/` | `<tier-3>/` | `<neutral>/` |
| --- | --- | --- | --- | --- |
| `<tier-1>/` | Internal Only | `<Allowed / Forbidden / Via Sync>` | `<Allowed / Forbidden>` | Allowed |
| `<tier-2>/` | Forbidden | `<Internal Only / Sibling Isolated>` | `<Allowed / Forbidden>` | Allowed |
| `<tier-3>/` | Forbidden | Forbidden | Internal Only | Allowed |
| `<neutral>/` | Forbidden | Forbidden | Forbidden | Internal Acyclic DAG |

### 8.2 Ready-to-Paste `AGENTS.md` Governance Snippet

```markdown
<!-- Tailored governance rules for this exact repository -->
```

### 8.3 Stack-Matched Static Boundary Check

- **Tool:** `<e.g. dependency-cruiser / import-linter / Cargo workspace / depguard / NetArchTest>`
- **CI Rule Configuration:**

```text
<!-- Concrete runnable rule blocking every Forbidden cell above -->
```

---

## 9. Brownfield Strangler-Fig Migration Plan *(Brownfield Only - Omit for Greenfield)*

1. **Phase 1 (Freeze):** Add Topology ADR, `AGENTS.md` snippet, and CI boundary check in baseline/ratchet mode so zero new violations enter.
2. **Phase 2 (Substrate):** Purify `<neutral>/` and introduce `<packages/sync>` / `<packages/contracts>`.
3. **Phase 3 (Highest Tension First):** Extract `<highest-tension tier>` behind a public barrel while keeping builds green.
4. **Phase 4 (Drain Baseline):** Move remaining verticals slice-by-slice until legacy violation baseline hits 0.
5. **Phase 5 (Delete Legacy):** Remove old stereotype folders (`features/`, `common/`, `utils/`) and enforce strict zero-violation CI mode.
