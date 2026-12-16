# Steering Tech — Master Index (Thin Edition)

> Entry point for `{docs-root}/steering-tech/`: stack, **steering function folder**, concise doctrine, and operational playbooks. Structural layouts belong to `steering-topology`; deep domain specs belong to Specialist Lenses.

Update this map whenever a reference file is added, moved, or removed.

---

## Reference Documents

| Document | What It Governs |
|---|---|
| [`index.md`](index.md) | Master overview of thin `steering-tech` and the Graduation Rule |
| [`stack.md`](stack.md) | Languages, frameworks, databases, and services (*"We use X"*) |
| [`function.md`](function.md) | **steering function folder** (`function/`): system-wide technical runtime mechanisms |
| [`doctrine.md`](doctrine.md) | Concise engineering mandates (only where no Specialist Lens owns the domain) |
| [`playbook.md`](playbook.md) | Step-by-step operational recipes and safety runbooks |
| [`layout.md`](layout.md) | Thin 4-folder layout, Graduation pointer format, Universal Scope Test, shared/area contracts |
| [`placement.md`](placement.md) | Graduation & topology gate + 4-folder routing flow |
| [`conventions.md`](conventions.md) | Authoring rules, `Pending (Drafting)` lifecycle, and mandatory 4-directory interview gate |

---

## The Four Folders

| Folder | Question It Answers | Sentence Shape |
|---|---|---|
| [`stack`](stack.md) | What tools and runtimes build this project? | *"We use X for Y"* |
| [`steering function folder`](function.md) | How does the platform work technically across features? | *"The platform executes mechanism X"* |
| [`doctrine`](doctrine.md) | What concise engineering invariants apply? | *"When implementing X, satisfy invariant Y"* |
| [`playbook`](playbook.md) | How do I execute or configure this task? | *"To execute X: step 1, step 2..."* |

## Standing Invariants

- **Graduation Rule:** Once any Specialist Lens (`pages/`, `analysis/`, `testing/`, etc.) exists for a domain, delete duplicated prose here and leave a single 1-line pointer link to that lens's `index.md`.
- **No `structure/` folder:** Repo folder trees, tiers, and doc topologies belong exclusively to `steering-topology`.
- **Upward Links Only:** `steering-tech/` links *up* to `steering-perception/` when implementing business rules; `steering-perception/` never links down here.
