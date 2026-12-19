---
name: steering-tech
version: 1.0.0
state: stable
last_updated_at: 2026/12/17
author: Amr
specialized: none
description: 'Thin technical-runtime steering backbone for Viber v2. Captures ONLY stack, system-wide runtime mechanisms (steering function folder), concise engineering doctrine principles, and operational playbooks under {docs-root}/steering-tech/. Contains NO structure/ directory (owned by steering-topology) and strictly enforces the Graduation Rule: any technical topic adopted by a Specialist Lens (pages, analysis, testing, etc.) graduates out, leaving a single one-line pointer link. Uses mandatory per-directory interviews and anti-assumption discipline.'
when_to_use: Documenting tech stack, system-wide runtime mechanisms, concise engineering doctrine, or operational playbooks under steering-tech/, enforcing the Graduation Rule, or on /steering-tech.
argument-hint: "[project path, tech area, or 'migrate']"
---

# Steering Tech — Thin Runtime & Doctrine Backbone

Captures `{docs-root}/steering-tech/` cleanly and minimally. Evolvable across versions (`tech/v1/`, `tech/v2/`) without duplicating repository topology or deep Specialist Lens specifications.

> **Terminology rule (mandatory).** The directory `function/` in `steering-tech/` is always referred to as the **steering function folder** in prose, headings, indexes, commit messages, and agent output — never just "function" or "the function folder". Full rule: [`references/function.md`](references/function.md).

---

## 1. Hard Scope Boundaries & The Graduation Rule

1. **ONLY Four Folders Live Here:** `stack/`, `function/` (**steering function folder**), `doctrine/`, `playbook/`.
2. **NO `structure/` Folder or Repo Trees:** Codebase layouts, architectural tiers, import boundaries, and Viber docs topology (`project-driven` vs `feature-driven`) belong exclusively to **`steering-topology`**.
3. **NO Deep Specialist Lens Specs:** Never author page route trees (`pages/`), chart formulas/metrics (`analysis/`), test suites/invariants/fixtures (`testing/`), or any other adopted Specialist Lens domain inside `steering-tech/`.
4. **The Graduation Rule:** A technical principle lives in `steering-tech/doctrine/` as a concise rule (<1 page) **only** while no Specialist Lens owns it. The moment a project adopts a Specialist Lens for that domain, **delete the duplicated prose** from `steering-tech` and leave **one single pointer line** linking to that lens's `index.md`.

---

## 2. Anti-Assumption & Per-Directory Interview Gate

Never invent stack versions, runtime mechanisms, engineering mandates, or runbooks from silent guesses.
**Every existing or planned `{area}/{stack, function, doctrine, playbook}/` directory must complete its own Tech Directory Interview before authoring** ([`references/conventions.md`](references/conventions.md#mandatory-tech-directory-interview-and-authoring-gate)). Code and configs are evidence to question, not a waiver.

---

## 3. The Four Folders

| Folder | Question Answered | Sentence Shape | Spec |
|---|---|---|---|
| **`stack/`** | What languages, tools, and services build this project? | *"We use X for Y"* | [`references/stack.md`](references/stack.md) |
| **`function/`** (**steering function folder**) | What system-wide runtime mechanisms span features? | *"The platform executes mechanism X"* | [`references/function.md`](references/function.md) |
| **`doctrine/`** | What concise engineering mandates govern non-graduated parts? | *"When implementing X, satisfy invariant Y"* | [`references/doctrine.md`](references/doctrine.md) |
| **`playbook/`** | What step-by-step recipes operate or seed a task? | *"To execute X: step 1, step 2..."* | [`references/playbook.md`](references/playbook.md) |

---

## 4. Four-Phase Interactive Workflow

1. **Contextual Intake & Per-Directory Interview:** Inspect manifests/configs/code, build the 4-directory Decision Ledger (only existing/planned directories among `stack/`, steering function folder, `doctrine/`, `playbook/`), interview each via `grill-me`, and mark each **Settled** only on explicit user confirmation.
2. **Graduation Check & Placement:** Run [`references/placement.md`](references/placement.md) per passage: route directory layouts to `steering-topology`, business rules to `steering-perception`, adopted lens domains to their Specialist Lens (pointer only here), and remaining runtime facts into the 4 folders.
3. **Distribution Plan Approval Gate:** Verify every in-scope directory is **Settled**, show the minimal `{docs-root}/steering-tech/` tree and source-passage table, and pause for approval.
4. **Materialization & Index Sync:** Write thin files linking *up* to `steering-perception` (never copy business policies), keep `index.md` updated in every directory (never `README.md`), and close all `Pending (Drafting)` markers before Draft `[DR]` finishes.

---

## 5. Reference Library

| File | Governs |
|---|---|
| [`references/index.md`](references/index.md) | Master map of thin `steering-tech`, 4 folders, Graduation Rule |
| [`references/stack.md`](references/stack.md) | `stack/` scope, interview questions, strategic-boundary rule |
| [`references/function.md`](references/function.md) | **steering function folder** scope, interview questions, terminology rule |
| [`references/doctrine.md`](references/doctrine.md) | `doctrine/` concise mandates, Graduation Rule, interview questions |
| [`references/playbook.md`](references/playbook.md) | `playbook/` operational runbooks and safety interview questions |
| [`references/layout.md`](references/layout.md) | Thin 4-folder layout, Graduation pointers, Universal Scope Test, shared/area contracts |
| [`references/placement.md`](references/placement.md) | Graduation gate, topology redirect, and 4-folder routing flow |
| [`references/conventions.md`](references/conventions.md) | Authoring rules, `Pending (Drafting)` lifecycle, and 4-directory interview gate |
