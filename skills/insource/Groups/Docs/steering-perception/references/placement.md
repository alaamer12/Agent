# Placement: Routing Content Into `steering-perception`

> Governs which folder inside `steering-perception/` owns a passage—and when a passage belongs outside perception (`steering-topology`, `steering-tech`, or a Specialist Lens). See [`index.md`](index.md).

## 1. Ordered Decision Flow

Evaluate each **passage** in order and stop at the first match:

1. **Single-feature only?** *(Feature Deletion Test: if feature X were deleted, would this still hold?)* → Outside perception (`docs/features/<feature>/` or feature docs).
2. **General repo/agent instructions?** → `AGENTS.md`, `CONTRIBUTING.md`, or `README.md`.
3. **Wire schemas, ADRs, or glossary terms without entity relations?** → Reference docs, `docs/decisions/`, or `GLOSSARY.md`.
4. **Apply the Rewrite Test:** *"If the entire tech stack were rewritten tomorrow, would this passage still be true?"*
   - **NO** → Outside perception:
     - Folder trees, architectural tiers, doc topology → `steering-topology/`
     - Runtime stack, doctrine, playbooks → `steering-tech/`
     - UI routes (`pages/`), chart formulas (`analysis/`), test contracts (`testing/`) → owning Specialist Lens
   - **YES** → Route into `steering-perception/`:
     - Why the product exists, target audience, business goals → [`product/`](product.md)
     - Nouns, entities, roles, relationships, lifecycle states → [`domain/`](domain.md)
     - What the system does across features (system verbs) → [`capabilities/`](capabilities.md)
     - What is allowed/forbidden, or who holds authority (modal verbs) → [`policy/`](policy.md)

Apply the [Universal Scope Test](layout.md#universal-scope-test) before choosing `shared/` vs `<area>/`.

---

## 2. Passage-Level Splitting (Golden Rule)

Never dump an entire mixed requirement into one folder. Split by **passage**:

- *"A customer's virtual wallet balance can never go below zero."* → Survives any stack rewrite + constraint → **`steering-perception/shared/policy/non-negative-balance.md`**.
- *"Concurrent debit requests serialize via atomic row locks."* → Technical enforcement → route out to **`steering-tech/`** doctrine (which links *up* to the policy file).

---

## 3. Boundary Tests

| Pair | Rule |
|---|---|
| **`capabilities` vs `policy`** | System actions (*"updates standings every minute"*) = `capabilities`. Constraints/permissions (*"cannot trade during recalculation"*) = `policy`. |
| **`domain` vs `product`** | One-line audience/goal summary = `product`. Entity fields, tier definitions, relationships, lifecycle states = `domain`. |
| **`domain` vs `capabilities`** | Nouns and states (*"open, active, concluded"*) = `domain`. System transitions (*"closes league at end date"*) = `capabilities`. |
| **Strategic technical phrasing** | *"We keep an isolated database and domain from the partner platform"* is a business independence rule (`policy` or `product`), even though it mentions a database. |

---

## 4. Story vs. Feature vs. Journey vs. Perception

- **User Story / Feature Spec:** Belongs in backlog or feature docs, never in `steering-perception/`.
- **Cross-Feature User Journey:** Belongs alongside feature docs (or `testing/_journeys/` for E2E specs), linking to capabilities without duplicating them.
- **Perception:** Static product worldview, domain ontology, cross-feature capabilities, and invariant business rules.
