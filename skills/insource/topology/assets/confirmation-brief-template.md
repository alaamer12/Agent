# Topology Confirmation Brief (Zero-Assumption Checkpoint)

Present this checkpoint after inspecting the repository (or reading the product brief) and **BEFORE** finalizing the root directory tree or Topology ADR.

Keep every bullet crisp and evidence-linked so the user can confirm or correct your premises quickly.

---

## 1. Observed Evidence (`[OBSERVED]`)

*(Concrete facts verified directly from repo files, manifests, or explicit prompt statements. Never re-ask these unless contradictory.)*

- **Repository / Mode:** `<Greenfield | Brownfield>` - `<detected stack & workspace manager, e.g. pnpm + Turborepo / Cargo / uv>`
- **Entry points & targets found:** `<exact list with file paths, e.g. apps/web, apps/worker>`
- **Current root structure:** `<list of existing depth-1 folders>`
- **Detected state / process / concurrency signals:** `<e.g. WebSockets in X, XState in Y, Yjs in Z, or pure REST CRUD>`
- **Detected boundary leaks or pain points:** `<e.g. packages/shared mixes Button.tsx with useBillingStore.ts; features/workspace owns sockets + UI>`

---

## 2. Structural Hypotheses to Confirm

*(State your inferred architectural hypotheses explicitly so the user can reply with "Confirm / Change #2 to X" instead of guessing silently.)*

1. **Core Tension Hypothesis:** Based on `<evidence>`, the dominant structural tension appears to be `<tension>`. **Confirm, or is another pressure more central?**
2. **Consumer / Surface Scope:** Based on `<evidence>`, I assume `<single web surface | dual binary | future CLI/mobile>`. **Confirm?**
3. **Concurrency & Authority Model:** It appears `<single-actor CRUD | commutative CRDT | non-commutative multi-user/agent arbitration>` applies. **Confirm?**
4. **Live Cross-Tier Authority Freshness:** If `<Tier A event, e.g. billing quota or permission revocation>` mutates mid-flight, does `<Tier B>` need immediate real-time enforcement via a live authority channel, or is next-request consistency sufficient? **Confirm?**

---

## 3. Blocking Unknowns (`[UNVERIFIED]`)

*(List ONLY tier-shaping dimensions with zero evidence in the repo or brief. Omit this section if zero blocking unknowns remain.)*

- **`[UNVERIFIED]` `<Dimension>`:** `<One concrete question explaining why the answer changes the top-level tiers>`

---

**Next Step:** Reply with quick confirmations or corrections to the items above (for example: *"1 yes, 2 we also plan a CLI, 3 single-user only"*). Once confirmed, I will run the full 7 Discovery Gates, stress-test the topology, and deliver the complete Topology ADR with enforcement rules.
