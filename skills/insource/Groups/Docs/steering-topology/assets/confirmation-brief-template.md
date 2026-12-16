# Topology Confirmation Brief (Zero-Assumption Checkpoint)

Present this checkpoint after inspecting the repository (or reading the product brief) and **BEFORE** finalizing the root directory tree or Topology ADR.

Keep every bullet crisp and evidence-linked so the user can confirm or correct your premises quickly. Do not pre-propose borrowed folder names before confirming the underlying tensions.

---

## 1. Observed Evidence (`[OBSERVED]`)

*(Concrete facts verified directly from repo files, manifests, or explicit prompt statements. Never re-ask these unless contradictory.)*

- **Repository / Mode:** `<Greenfield | Brownfield>` - `<detected stack & workspace/build tool, e.g. single Vite app / pnpm workspace / Cargo workspace / Python uv / .NET solution>`
- **Entry points & runnable targets found:** `<exact list with file paths, e.g. src/main.ts (single app) OR cmd/api + cmd/worker>`
- **Current root structure:** `<list of existing depth-1 folders>`
- **Detected state / process / concurrency / external-seam signals:** `<e.g. pure REST CRUD; OR multi-binary IPC; OR background queue workers + 3rd-party SDKs; OR WebSockets/CRDT>`
- **Detected boundary leaks or pain points:** `<exact observed coupling, e.g. shared/ mixes pure UI primitives with business stores; or domain modules reach into each other's internals>`
- **Existing domain vocabulary:** `<key product terms already used in docs/code that root tier names should honor>`

---

## 2. Structural Hypotheses to Confirm

*(State ONLY hypotheses relevant to this project so the user can reply with "Confirm / Change #2 to X" instead of guessing silently. Omit irrelevant questions.)*

1. **Core Tension Hypothesis:** Based on `<evidence>`, the dominant structural tension(s) appear to be `<1-2 specific tensions>`. **Confirm, or is another pressure more central?**
2. **Consumer / Target Scope:** Based on `<evidence>`, I assume `<single deployable surface | multiple runnable targets sharing domain logic | separate API + worker deployables>`. **Confirm?**
3. **Complexity & Minimalism Scope:** Based on `<evidence>`, I hypothesize `<no live autonomous process / no multi-actor live contention | live process exists | multi-actor concurrency exists>`. **Confirm?**
4. **Cross-Tier Freshness *(only if multiple decoupled domains/processes exist)*:** When `<upstream state change>` occurs, does `<downstream boundary>` need immediate real-time mid-flight enforcement, or are standard request/event contracts sufficient? **Confirm?**

---

## 3. Blocking Unknowns (`[UNVERIFIED]`)

*(List ONLY tier-shaping dimensions with zero evidence in the repo or brief. Omit this section if zero blocking unknowns remain.)*

- **`[UNVERIFIED]` `<Dimension>`:** `<One concrete question explaining why the answer changes the top-level tiers>`

---

## 4. Viber Documentation Topology Check

- **Docs Root & Mode:** Confirm `<docs-root>` (`docs/` default or `.viber/docs/`) and Viber docs topology (`project-driven` default vs `feature-driven` with `<docs-root>/_shared/<lens>/`).

---

**Next Step:** Reply with quick confirmations or corrections to the items above (for example: *"1 yes, 2 we also plan a CLI, 3 strictly single-user CRUD, 4 project-driven docs/"*). Once confirmed, I will run the applicable Discovery Gates, stress-test the topology (including an anti-anchoring and minimalism check), and deliver the complete Topology ADR with enforcement rules.
