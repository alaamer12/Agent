---
name: steering-perception
version: 1.0.0
state: stable
last_updated_at: 2026/12/17
author: Amr
specialized: none
description: 'Standalone business-understanding steering backbone for Viber v2. Captures version-stable perception knowledge under {docs-root}/steering-perception/ (product, domain, capabilities, policy) with minimalist shared-plus-area splitting, passage-level role extraction, strict one-way link isolation (perception never links to technical implementation), and four gated phases with anti-assumption discipline. Use when structuring business requirements, clarifying product scope/domain/policies, or migrating legacy business docs.'
when_to_use: Structuring business/product understanding into steering-perception/, separating domain/policy truth from technical implementation, migrating legacy business docs, or on /steering-perception.
argument-hint: "[project path, raw requirements, or 'migrate']"
---

# Steering Perception — Business Understanding Backbone

Organizes version-stable business and product truth into `{docs-root}/steering-perception/`. Everything here answers *what the product is, who it serves, what concepts exist, what it does, and what rules govern it*—and survives complete technical rewrites untouched.

---

## 1. Core Laws (Non-Negotiable)

1. **Rewrite Test:** *"If the entire technology stack were rewritten tomorrow, would this passage still be true?"* Yes → belongs in `steering-perception/`. No → route out to `steering-topology/`, `steering-tech/`, or a Specialist Lens (`pages/`, `analysis/`, `testing/`).
2. **One Fact, One File:** Every concept, rule, or capability lives in one canonical file; other documents link rather than copy.
3. **Strict One-Way Link Isolation:** `steering-perception/` **never** links to `steering-tech/`, `steering-topology/`, code paths, or technical schemas. Technical docs link *up* to perception.
4. **Anti-Assumption & No Silent Pending:** Never invent business policies, entity states, or user tiers. Disclose newly discovered gaps immediately and mark explicit deferrals only with the structured `Pending (Drafting)` marker (`references/conventions.md`).
5. **Minimalist Shared + Area Delta:** Admit content into `shared/` only when every confirmed area needs the identical fact without qualification ([Universal Scope Test](references/layout.md#universal-scope-test)). Area files link to `shared/` and record only their local delta.

---

## 2. The Four Folders

| Folder | Question Answered | Sentence Shape | Spec |
|---|---|---|---|
| **`product/`** | Why does this product exist, for whom, and what are the objectives? | *"We serve X so that Y"* | [`references/product.md`](references/product.md) |
| **`domain/`** | What entities, roles, and lifecycle states exist and relate? | *"An X is a Y that belongs to Z"* | [`references/domain.md`](references/domain.md) |
| **`capabilities/`** | What does the system provide or do across features? | *"The system does X"* | [`references/capabilities.md`](references/capabilities.md) |
| **`policy/`** | What is allowed, forbidden, and who holds authority? | *"must / must not / may / only / who decides"* | [`references/policy.md`](references/policy.md) |

*(Mnemonic: `product` = why & who; `domain` = nouns; `capabilities` = system verbs; `policy` = modal rules & authority.)*

---

## 3. Four-Phase Interactive Workflow

1. **Contextual Intake & Business Interview:** Inspect `IDEA.md`, existing docs, and prompts. Surface contradictions and unanswered business questions (`grill-me` / `close-topics`); never settle assumptions silently.
2. **Rewrite Test & Passage-Level Splitting:** Split mixed requirements at the **passage** level (`references/placement.md`). Keep only version-stable business truths; hand technical/structural passages out to `steering-topology`, `steering-tech`, or Specialist Lenses.
3. **Distribution Plan Approval Gate:** Present the proposed `{docs-root}/steering-perception/` tree (`shared/` + confirmed `{area}/` deltas) and source-passage mapping table; pause for explicit user confirmation.
4. **Materialization & Index Sync:** Write concise, plain-prose files, add `index.md` in every folder (never `README.md`), verify zero outbound technical links, and close any remaining `Pending (Drafting)` markers before declaring Draft `[DR]` complete.

---

## 4. Reference Library

| File | Governs |
|---|---|
| [`references/index.md`](references/index.md) | Master map of `steering-perception`, folder roster, and Rewrite Test |
| [`references/product.md`](references/product.md) | `product/` scope, tests, and one-sentence audience rule |
| [`references/domain.md`](references/domain.md) | `domain/` entities, roles, states, and relation tests |
| [`references/capabilities.md`](references/capabilities.md) | `capabilities/` system verbs and policy/domain boundaries |
| [`references/policy.md`](references/policy.md) | `policy/` permissions, prohibitions, and authority boundaries |
| [`references/layout.md`](references/layout.md) | Directory tree, `index.md` rules, Universal Scope Test, shared/area contracts |
| [`references/placement.md`](references/placement.md) | Ordered Decision Flow, passage-level splitting, boundary tests |
| [`references/conventions.md`](references/conventions.md) | Authoring rules, one-way isolation, and `Pending (Drafting)` lifecycle |
| [`references/migration.md`](references/migration.md) | Rules and mapping table for migrating legacy business documentation |
