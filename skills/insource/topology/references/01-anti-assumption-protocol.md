# Reference 01: The Zero-Assumption & Forensic Inspection Protocol

Agents fail at architecture for three reasons:

1. **Silent Guessing:** Inventing requirements, future clients, or concurrency rules that the user never asked for, producing an over-engineered or misaligned topology.
2. **Lazy Interrogation:** Asking the user basic questions ("What language is this?", "Is it a monorepo?", "Do you use WebSockets?") whose answers are already sitting in the repository.
3. **Reference Anchoring:** Importing a favorite folder layout (`apps/` + `packages/`, `runtime/` + `platform/` + `collaboration/`, `capabilities/`, etc.) from another project before checking whether this project actually needs it.

This protocol eliminates all three failures.

---

## Part 1: Forensic Repository Inspection Playbook (Brownfield)

Before asking a single question on an existing codebase, gather concrete evidence systematically. Record every finding with the exact file path that proves it.

### 1.1 Workspace & Target Surface Scan

Inspect these files to discover how many runnable targets and packages exist today:

| Ecosystem | Files to Inspect | What They Prove |
| --- | --- | --- |
| JS / TS | `package.json` (`workspaces`), `pnpm-workspace.yaml`, `turbo.json`, `nx.json`, `apps/*/package.json`, `src/` | Single app vs. monorepo workspace, build graph, number of runnable targets, current internal dependencies |
| Python | `pyproject.toml`, `uv.lock` / `poetry.lock`, `manage.py`, entry scripts, `services/` or package roots | Monolith vs. multi-service, worker daemons (Celery/Temporal/Dramatiq), CLI entry points |
| Rust | Root `Cargo.toml` (`[workspace]` or single `[package]`), `crates/*/Cargo.toml`, `[[bin]]` targets | Exact crate DAG, number of binaries, compile-time boundary enforcement already present |
| Go | `go.mod`, `go.work`, `cmd/*`, `internal/*`, `pkg/*` | Number of binaries under `cmd/`, existing encapsulation under `internal/` |
| C# / .NET | `*.sln`, `*/*.csproj` (`<ProjectReference>`) | Existing assembly graph, desktop/web/worker split, circular or leaky project references |

### 1.2 Live Process, Concurrency & State Signals

Scan dependencies and key directories for structural pressure signals (absence of these signals is equally important evidence — do not assume they exist):

- **Real-time & remote process signals:** `ws`, `socket.io`, `EventSource`/SSE, WebRTC, `xterm`, `noVNC`, `xstate`, `e2b`, `dockerode`, Kubernetes SDKs, Tauri/Electron IPC bridges.
  - *Signal meaning:* Potential **Inversion of Control** (a living remote or local process advancing on its own clock).
- **Multiplayer & synchronization signals:** `yjs`, `automerge`, `liveblocks`, `partykit`, `electric-sql`, `replicache`, presence stores, optimistic queues.
  - *Signal meaning:* Potential **Multi-Party Contention**; must verify whether actions are commutative (CRDT) or non-commutative (requires arbitration).
- **High-churn seam signals:** Multiple third-party SDK folders (Stripe, GitHub, Slack, Linear, Postgres/S3 connectors, LLM provider clients) imported directly inside UI or business-logic folders.
  - *Signal meaning:* Potential **Vendor Seam Leakage** requiring isolated adapter/connector/rail boundaries.
- **Domain leakage signals inside shared folders:** Inspect `packages/shared`, `libs/common`, `src/utils`, `src/core`. Look for imports of business entities (`User`, `Order`, `BillingPlan`, `Session`, `Invoice`), API endpoints, or app-specific stores living beside pure UI primitives (`Button`, `Modal`) or pure utilities.
  - *Signal meaning:* **Junk-Drawer Substrate** violating Zero-Domain Purity.

### 1.3 Existing Governance & Tribal Vocabulary

Read `AGENTS.md`, `CLAUDE.md`, `README.md`, `ARCHITECTURE.md`, and `docs/adr/*`.

- Note the team's **existing product vocabulary** — root tier names should feel native to how the team already talks about the product, not imported from an unrelated textbook.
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

## Part 3: The 11 Forbidden Silent Assumptions

You are strictly forbidden from assuming any of the following without `[OBSERVED]` evidence or `[USER-CONFIRMED]` validation:

| # | Forbidden Silent Assumption | Why Guessing Wrong Breaks the Topology | How to Verify / Confirm Instead |
| --- | --- | --- | --- |
| 1 | **Future Client / Binary Count** ("They will probably add a CLI or mobile app later") | Prematurely forces a multi-target capability split on a permanent single-app repo, OR traps reusable domain logic inside one app entry point when a second binary is actually planned. | Confirm: "I see 1 runnable target (`<path>`). Are any other targets (desktop, CLI, mobile, worker) planned to share domain logic, or is this strictly single-surface?" |
| 2 | **Single-Actor vs. Multi-Actor Live Contexts** | Completely changes whether a dedicated live coordination/arbitration boundary is needed or pure over-engineering. | Confirm: "Will multiple humans (or humans + autonomous agents) ever join and direct the same live context simultaneously?" |
| 3 | **Commutative vs. Non-Commutative Concurrency** ("Multiplayer = CRDT") | Applying CRDT to non-commutative commands (deploy, execute shell, approve transfer) causes silent real-world corruption. | Confirm: "When two actors act concurrently, can their edits be merged automatically (like text/canvas), or do actions trigger irreversible side effects that must be arbitrated sequentially?" |
| 4 | **Real-Time Cross-Tier Authority Freshness** | Decides whether a dedicated live authority channel is mandatory or if standard request/DB reads or async envelopes suffice. | Confirm: "If an account limit, permission, or policy changes while work is in flight, must active execution react immediately mid-flight, or is enforcement on the next request/step sufficient?" |
| 5 | **Ownership of Compute / Engine Layer** | Rented external APIs vs. self-hosted execution engines vs. browser-local WASM engines have vastly different structural boundaries. | Confirm: "Does this repository own the compute/engine execution itself, or consume it strictly as an external remote/rented seam?" |
| 6 | **Offline / Local-First Requirement** | True local-first apps require separating deterministic local state engines and op-logs from async cloud workflows. | Confirm: "Must core editing/workflows function fully offline with later convergence, or is an active server connection always assumed?" |
| 7 | **Compliance / Invariant Veto Power** | Regulated or high-correctness domains (fintech, healthcare, compilers) require elevating an invariant core above product workflows so no feature can bypass it. | Confirm: "Are there hard financial, safety, or regulatory invariants that must hold global veto authority over all product features?" |
| 8 | **Team Shape & Junior Isolation Needs** | A team with junior developers needs clearly quarantined, repeatable vertical lanes physically walled off from complex engines or sovereign cores. | Confirm: "Will different engineers or junior developers work independently on standard screens/workflows without touching the complex core?" |
| 9 | **Hard Isolation vs. Shared-Process Monolith** | Determines whether tiers communicate through in-process typed contracts or distributed queues/envelopes across independently deployed services. | Confirm: "Are all tiers deployed in one runtime/process, or split across independently scaled deployables (e.g., API + worker daemons)?" |
| 10 | **Refactoring Appetite (Brownfield)** | A team mid-launch may need an incremental strangler-fig migration; a pre-launch repo can restructure top-level folders immediately. | Confirm: "Are we designing an incremental migration that keeps current builds green, or is a clean top-level restructure acceptable now?" |
| 11 | **Monorepo Wrapper & Borrowed Tier Names** ("Every real repo uses `apps/` + `packages/` or `platform/` + `runtime/`") | Adds gratuitous nesting and cognitive overhead to focused single-app repos, or pastes unrelated architectural vocabulary onto a clean product. | Derive workspace shape from `[OBSERVED]` target count and confirm the team's own domain terms before naming any depth-1 folder. |

---

## Part 4: Hypothesis Confirmation vs. Blind Questioning

Always prefer **evidence-backed confirmation hypotheses** over open-ended interrogations.

### Bad (Lazy / Blind Questioning)

> "Can you tell me about your project? How many apps do you have? Do you need real-time features? What architecture do you prefer?"

### Good Example A (Dual-Binary Tool — Brownfield)

> **Observed:** Your workspace (`Cargo.toml`) declares two `[[bin]]` targets (`desktop-shell` and `headless-agent`) plus a single `shared/` crate that currently mixes pure logging utilities with editor state and AI tool runners.
>
> **Hypotheses to Confirm:**
> 1. Both binaries need to compose overlapping domain workflows, and you cannot lock down permanently which binary owns which workflow. **Confirm?**
> 2. This is a single-user local developer tool with no multi-user real-time session arbitration or SaaS billing tier. **Confirm?**
> 3. **Unverified:** Do you want an incremental migration keeping current builds green, or is a direct workspace split acceptable now?

### Good Example B (Single-App SaaS — Brownfield)

> **Observed:** `package.json` defines a single Next.js web application (`src/`) with standard REST/database CRUD across 8 business areas (`invoices`, `clients`, `projects`, etc.) and no WebSocket, worker daemon, or CRDT dependencies.
>
> **Hypotheses to Confirm:**
> 1. This repo will remain a single deployable web application (no separate desktop/CLI binaries sharing domain code). **Confirm?**
> 2. All workflows are request-driven with no live autonomous background processes needing mid-flight UI mirroring. **Confirm?**
> 3. **Unverified:** Are there hard accounting/compliance invariants that must sit in a sovereign core above product screens, or are standard isolated domain slices sufficient?

### When to Proceed vs. When to Stop

- **Proceed directly to the full ADR** ONLY when all tier-shaping dimensions are `[OBSERVED]` or `[USER-CONFIRMED]`.
- **Stop at the Confirmation Brief** whenever 1 or more tier-shaping dimensions are `[UNVERIFIED]`. Keep the checkpoint brief (under 15 lines of bullets) so the user can reply with "1 yes, 2 yes, 3 isolated slices" in ten seconds.
- **Explicit Override:** If the user says "don't ask questions, just give me your best proposal now," proceed, but visibly tag every unconfirmed premise as `[ASSUMED - VERIFY BEFORE IMPLEMENTING]` inside the ADR's Evidence & Assumption Ledger and explain how the topology changes if that assumption flips.
