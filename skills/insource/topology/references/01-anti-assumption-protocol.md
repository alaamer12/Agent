# Reference 01: The Zero-Assumption & Forensic Inspection Protocol

Agents fail at architecture for two opposite reasons:

1. **Silent Guessing:** Inventing requirements, future clients, or concurrency rules that the user never asked for, producing an over-engineered or misaligned topology.
2. **Lazy Interrogation:** Asking the user basic questions ("What language is this?", "Is it a monorepo?", "Do you use WebSockets?") whose answers are already sitting in the repository.

This protocol eliminates both failures.

---

## Part 1: Forensic Repository Inspection Playbook (Brownfield)

Before asking a single question on an existing codebase, gather concrete evidence systematically. Record every finding with the exact file path that proves it.

### 1.1 Workspace & Target Surface Scan

Inspect these files to discover how many runnable targets and packages exist today:

| Ecosystem | Files to Inspect | What They Prove |
| --- | --- | --- |
| JS / TS | `package.json` (`workspaces`), `pnpm-workspace.yaml`, `turbo.json`, `nx.json`, `apps/*/package.json` | Exact workspace layout, build graph, number of runnable apps/binaries, current package dependencies |
| Python | `pyproject.toml`, `uv.lock` / `poetry.lock`, `manage.py`, entry scripts, `services/` or `apps/` | Monolith vs. multi-service, worker daemons (Celery/Temporal/Dramatiq), CLI entry points |
| Rust | Root `Cargo.toml` (`[workspace]`), `crates/*/Cargo.toml`, `[[bin]]` targets | Exact crate DAG, number of binaries, compile-time boundary enforcement already present |
| Go | `go.mod`, `go.work`, `cmd/*`, `internal/*`, `pkg/*` | Number of binaries under `cmd/`, existing encapsulation under `internal/` |
| C# / .NET | `*.sln`, `*/*.csproj` (`<ProjectReference>`) | Existing assembly graph, desktop/web/worker split, circular or leaky project references |

### 1.2 Live Process, Concurrency & State Signals

Scan dependencies and key directories for structural pressure signals:

- **Real-time & remote process signals:** `ws`, `socket.io`, `EventSource`/SSE, WebRTC, `xterm`, `noVNC`, `xstate`, `e2b`, `dockerode`, Kubernetes SDKs, Tauri/Electron IPC bridges.
  - *Signal meaning:* Potential **Inversion of Control** (a living remote or local process advancing on its own clock).
- **Multiplayer & synchronization signals:** `yjs`, `automerge`, `liveblocks`, `partykit`, `electric-sql`, `replicache`, presence stores, optimistic queues.
  - *Signal meaning:* Potential **Multi-Party Contention**; must verify whether actions are commutative (CRDT) or non-commutative (requires arbitration).
- **High-churn seam signals:** Multiple third-party SDK folders (Stripe, GitHub, Slack, Linear, Postgres/S3 connectors, LLM provider clients) imported directly inside UI or business-logic folders.
  - *Signal meaning:* Potential **Vendor Seam Leakage** requiring isolated adapter/connector/rail boundaries.
- **Domain leakage signals inside shared folders:** Inspect `packages/shared`, `libs/common`, `src/utils`, `src/core`. Look for imports of business entities (`User`, `BillingPlan`, `Session`, `Invoice`), API endpoints, or app-specific Zustand/Redux stores living beside pure UI primitives (`Button`, `Modal`) or pure utilities.
  - *Signal meaning:* **Junk-Drawer Substrate** violating Zero-Domain Purity.

### 1.3 Existing Governance & Tribal Vocabulary

Read `AGENTS.md`, `CLAUDE.md`, `README.md`, `ARCHITECTURE.md`, and `docs/adr/*`.

- Note any existing naming conventions, explicit product constraints, or architectural decisions the team already ratified.
- Flag contradictions between what `docs/` claims the architecture is and what actual imports in the codebase do.

---

## Part 2: The Evidence Tagging System (Assumption Ledger)

Every statement that shapes the root topology MUST be tracked in an explicit **Assumption Ledger** with one of three statuses:

| Tag | Definition | Rule |
| --- | --- | --- |
| `[OBSERVED]` | Proven directly by inspected files, manifests, code imports, or explicit user statements. | State as fact with source path/evidence. Do NOT re-ask unless contradictory evidence exists. |
| `[USER-CONFIRMED]` | A hypothesis or ambiguity explicitly confirmed or corrected by the user during this session. | Locked as a binding architectural input. |
| `[UNVERIFIED]` | A tier-shaping dimension that cannot be proven from files or the prompt. | **BLOCKING.** Must be surfaced in the Confirmation Brief. Never silently assume an answer. |

---

## Part 3: The 10 Forbidden Silent Assumptions

You are strictly forbidden from assuming any of the following without `[OBSERVED]` evidence or `[USER-CONFIRMED]` validation:

| # | Forbidden Silent Assumption | Why Guessing Wrong Breaks the Topology | How to Verify / Confirm Instead |
| --- | --- | --- | --- |
| 1 | **Future Client / Binary Count** ("They will probably add a CLI or mobile app later") | Prematurely forces a `capabilities/` tier on a permanent single-app repo, OR traps code inside `apps/web/` when a second binary is actually planned next quarter. | Confirm: "I see 1 web entry point (`apps/web`). Are any other targets (desktop, CLI, mobile, worker) planned to share domain logic, or is this strictly single-surface?" |
| 2 | **Single-User vs. Multi-User Live Sessions** | Completely changes whether `collaboration/` (presence, authority, arbitration) is a first-class tier or nonexistent. | Confirm: "Will multiple humans (or humans + agents) ever join and direct the same live session simultaneously?" |
| 3 | **Commutative vs. Non-Commutative Concurrency** ("Multiplayer = CRDT") | Applying CRDT to non-commutative commands (deploy, execute shell, approve transfer) causes silent real-world corruption. | Confirm: "When two actors act concurrently, can their edits be merged automatically (like text/canvas), or do actions trigger irreversible side effects that must be arbitrated sequentially?" |
| 4 | **Real-Time Cross-Tier Authority Freshness** | Decides whether a dedicated live authority channel (`packages/sync/`) is mandatory or if next-request DB reads suffice. | Confirm: "If credits hit zero or a user's permission is revoked while a live process/session is running, must the active session react immediately mid-flight, or only on the next action/request?" |
| 5 | **Ownership of Compute / Engine Layer** | Rented sandbox APIs vs. self-hosted VM orchestrators vs. browser-local WASM engines have vastly different runtime boundaries. | Confirm: "Does this repository own the compute/engine execution itself, or consume it strictly as an external remote/rented seam?" |
| 6 | **Offline / Local-First Requirement** | True local-first apps require separating deterministic `engine/` and local `sync/` logs from async cloud `workspace/` tiers. | Confirm: "Must core editing/workflows function fully offline with later convergence, or is an active server connection always assumed?" |
| 7 | **Compliance / Invariant Veto Power** | Regulated domains (fintech, healthcare, legal) require elevating `ledger-core/` and `compliance/` above product workflows so no feature can bypass invariants. | Confirm: "Are there hard financial, safety, or regulatory invariants that must hold global veto authority over all product features?" |
| 8 | **Team Shape & Junior Isolation Needs** | A team with junior developers needs clearly quarantined, repeatable vertical lanes (e.g., `platform/` or `domains/`) physically walled off from complex distributed engines. | Confirm: "Will different engineers or junior developers work independently on product screens without touching the live engine/core?" |
| 9 | **Hard Isolation vs. Shared Database Monolith** | Determines whether tiers communicate through in-process typed buses/contracts or distributed queues/envelopes across deployables. | Confirm: "Are all tiers deployed in one runtime/process, or split across independently scaled deployables (e.g., web control plane + worker daemons)?" |
| 10 | **Refactoring Appetite (Brownfield)** | A team mid-launch may need an incremental strangler-fig migration; a pre-launch rewrite can move directories immediately. | Confirm: "Are we designing an incremental migration that keeps current builds green, or is a clean top-level restructure acceptable now?" |

---

## Part 4: Hypothesis Confirmation vs. Blind Questioning

Always prefer **evidence-backed confirmation hypotheses** over open-ended interrogations.

### Bad (Lazy / Blind Questioning)

> "Can you tell me about your project? How many apps do you have? Do you need real-time features? What architecture do you prefer?"

### Good (Inspect-First Hypothesis Confirmation)

> **Observed:** Your workspace (`pnpm-workspace.yaml`) defines `apps/web` and `apps/worker`, plus `packages/shared` which currently mixes UI primitives (`Button.tsx`) with billing hooks (`useQuota.ts`) and WebSocket session handlers.
>
> **Hypotheses to Confirm:**
> 1. `apps/web` handles both SaaS account/billing management and live streaming agent sessions, while `apps/worker` runs background execution. **Confirm?**
> 2. Because `useQuota.ts` sits next to WebSocket handlers, I hypothesize that quota exhaustion in billing must pause active worker/session execution immediately in real time rather than waiting for the next HTTP request. **Confirm, or is next-request enforcement enough?**
> 3. **Unverified:** Will multiple team members ever collaborate inside the same live session simultaneously, or is each session strictly single-user?

### When to Proceed vs. When to Stop

- **Proceed directly to the full ADR** ONLY when all tier-shaping dimensions are `[OBSERVED]` or `[USER-CONFIRMED]`.
- **Stop at the Confirmation Brief** whenever 1 or more tier-shaping dimensions are `[UNVERIFIED]`. Keep the checkpoint brief (under 15 lines of bullets) so the user can reply with "1 yes, 2 real-time, 3 multi-user" in ten seconds.
- **Explicit Override:** If the user says "don't ask questions, just give me your best proposal now," proceed, but visibly tag every unconfirmed premise as `[ASSUMED - VERIFY BEFORE IMPLEMENTING]` inside the ADR's Evidence & Assumption Ledger and explain how the topology changes if that assumption flips.
