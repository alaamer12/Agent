# Placement & Graduation Flow (`steering-tech`)

> Routes technical passages cleanly: first out to `steering-topology`, `steering-perception`, or Specialist Lenses when applicable; otherwise into the 4 thin `steering-tech/` folders. See [`index.md`](index.md).

## 1. Ordered Decision Flow

Evaluate each **passage** in order and stop at the first match:

1. **Graduation Check (Specialist Lens?):** Does this describe UI page inventory/routes (`pages/`), analytics/chart calculations (`analysis/`), test invariants/scenarios (`testing/`), or another adopted Specialist Lens?
   - **YES** → Write the spec inside that **Specialist Lens** obeying Viber `spec-grammar.md`. In `steering-tech/`, keep **at most one pointer line**.
2. **Topology Check (Static Structure?):** Does this define repository folder structure, architectural tiers, import/dependency boundaries, or Viber docs topology (`project-driven` vs `feature-driven`)?
   - **YES** → Route to **`steering-topology`**. Never create `structure/` inside `steering-tech/`.
3. **Rewrite Test (Business Truth?):** Would this remain true if the entire tech stack were rewritten tomorrow?
   - **YES** → Route up to **`steering-perception`** (`product/`, `domain/`, `capabilities/`, `policy/`).
4. **Remaining Non-Graduated Tech (after directory interview settles):**
   - Tools, runtimes, frameworks, services (*"We use X"*) → [`stack/`](stack.md)
   - System-wide technical runtime mechanisms (**steering function folder**) → [`function/`](function.md)
   - Concise engineering mandates (<1 page, no owning lens yet) → [`doctrine/`](doctrine.md)
   - Step-by-step operational recipes → [`playbook/`](playbook.md)

Apply the [Universal Scope Test](layout.md#universal-scope-test) before choosing `shared/` vs `<area>/`.

---

## 2. Passage-Level Splitting Example

- *"Wallet balance cannot go below zero"* → **`steering-perception/shared/policy/`** (Rewrite Test = Yes).
- *"Debits serialize via atomic row locks"* → **`steering-tech/shared/doctrine/`** (linking up to the policy file).
- *"Wallet invariant unit & integration tests"* → **Graduated to `testing/`** (if `testing/` lens is adopted; 1-line pointer here).
- *"Apps live under `apps/web` and `packages/ledger`"* → **`steering-topology`** (static layout & tier boundaries).
