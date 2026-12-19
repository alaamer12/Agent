---
name: steering-topology
version: 1.0.0
state: stable
last_updated_at: 2026/12/17
derived: topology
author: Amr
specialized: none
description: 'Structural backbone skill for Viber v2, derived from topology. Discovers and enforces root folder topology, top-level architectural tiers, dependency boundaries, and Viber documentation topology (project-driven vs feature-driven with _shared/{lens}/ promotion) from a product''s real ontology under a strict Zero-Assumption Protocol and Minimum-Viable-Tiers law. Replaces legacy steering tech/structure/ so steering-tech remains layout-free. Use when designing repository layouts, partitioning runnable targets, settling docs topology, or invoking /steering-topology.'
when_to_use: Designing repo root layout, settling architectural tiers/boundaries, configuring Viber docs topology (project-driven vs feature-driven), replacing legacy steering structure/, or on /steering-topology.
argument-hint: "[project path, 'greenfield' | 'brownfield', or 'docs-topology']"
---

# Steering Topology — Structural Backbone (Derived from `topology`)

Owns repository root layout, architectural tiers, dependency boundaries, **and** Viber documentation topology (`{docs-root}/steering-topology/`). Keeps `steering-tech` completely free of directory-tree dumps.

Structure is **discovered from real tensions, not pasted from templates**.

---

## 1. Zero-Assumption Protocol (Hard Checkpoint)

Never invent tiers, monorepos (`apps/`/`packages/`), real-time buses, or concurrency layers silently.

1. **Inspect first:** Read root tree, workspace manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`), entrypoints, IPC/realtime signals, and existing `AGENTS.md` / `README.md`.
2. **Tag every premise:** `[OBSERVED]` (directly read), `[USER-CONFIRMED]` (explicitly confirmed), or `[UNVERIFIED]` (ambiguous/unknown).
3. **Hard Stop Checkpoint:** Present [`assets/confirmation-brief-template.md`](assets/confirmation-brief-template.md) summarizing `[OBSERVED]` facts, structural hypotheses, `[UNVERIFIED]` blockers, and Viber docs topology before authoring final trees or ADRs.

---

## 2. Anti-Anchoring & Minimum-Viable-Tiers Law

1. **Zero Borrowed Vocabulary:** Never reflexively paste `features/`, `modules/`, `Clean Architecture`, `runtime/`, `platform/`, or `apps/packages` without proving concrete structural need.
2. **Minimum Viable Tiers:** Start from the smallest viable layout (2–3 tiers or a clean modular monolith). Every depth-1 tier must prove what breaks if merged or removed.
3. **Skip Non-Applicable Machinery:** Mark irrelevant conditional gates `N/A` in one sentence rather than manufacturing speculative tiers.

---

## 3. Gate Applicability Router & Discovery Gates

| Gate | Requirement | Scope |
|---|---|---|
| **Gate 1 — Ban Stereotypes** | Always | Reject borrowed templates unless ontologically proven. |
| **Gate 2 — Ontology & Tensions** | Always | Identify the 1–3 real pressures (multi-binary, control inversion, contention, invariant core, seam churn, wide CRUD). |
| **Gate 3 — One Question / Tier & Purity** | Always | Each depth-1 folder gets one binary Yes/No placement test; neutral substrates pass the Open-Source Extraction Test. |
| **Gate 4 — First-Class Citizen Audit** | Always Check | Run Inversion Audit on deep technical tiers to uncover buried defining differentiators or volatile seams. |
| **Gate 5 — Hidden Seams & Sync** | Conditional | Only if cross-tier live authority, static-to-live handoff, or volatile external vendors exist. |
| **Gate 6 — Concurrency & Authority** | Conditional | Single-actor CRUD → `N/A`. Multi-actor live contention → map Broadcast vs CRDT/OT vs Non-Commutative Arbitration. |
| **Gate 7 — Stress-Test & Seal** | Always | Run 3–5 adversarial probes from bank (always Test 10 Anti-Anchoring) and seal Dependency Direction Contracts. |
| **Gate 8 — Viber Docs Topology** | Always (Viber) | Settle `project-driven` vs `feature-driven` (`docs/_shared/{lens}/`) and pattern-first tree labels (`references/07-viber-docs-topology.md`). |

---

## 4. Reference Map & Asset Templates (Load by Phase)

| Phase | Load |
|---|---|
| Phase 0 — Inspect, Evidence Tag & Confirmation Brief | [`references/01-anti-assumption-protocol.md`](references/01-anti-assumption-protocol.md) · [`assets/confirmation-brief-template.md`](assets/confirmation-brief-template.md) |
| Gates 1–4 — Ontology, Minimality & Case Studies | [`references/02-discovery-gates-deep-dive.md`](references/02-discovery-gates-deep-dive.md) · [`references/04-case-studies.md`](references/04-case-studies.md) |
| Gates 5–6 — Conditional Seams & Concurrency | [`references/03-hidden-boundaries-and-sync.md`](references/03-hidden-boundaries-and-sync.md) *(only triggered seams)* |
| Gate 7 — Adversarial Stress-Test Bank | [`references/05-stress-test-bank.md`](references/05-stress-test-bank.md) |
| Gate 8 — Viber Docs Topology & Pattern-First Trees | [`references/07-viber-docs-topology.md`](references/07-viber-docs-topology.md) |
| Deliverable & Brownfield Strangler Migration | [`references/06-enforcement-and-migration.md`](references/06-enforcement-and-migration.md) · [`assets/topology-adr-template.md`](assets/topology-adr-template.md) |

---

## 5. Critical Gotchas

- Never place `structure/` inside `steering-tech/`; `steering-topology` owns both codebase structure and Viber doc topology.
- Label every documented tree as **Observed snapshot**, **Approved target**, or **Illustrative example**, using `...` + membership rule only for growable sets.
- Always ship static import/dependency boundary enforcement alongside the ADR (`AGENTS.md` snippet + stack boundary tool).
