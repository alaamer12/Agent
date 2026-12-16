# Steering Perception — Master Index

> Entry point for the standalone **Perception Backbone** (`{docs-root}/steering-perception/`). Captures conceptual and business truth that survives complete technical rewrites.

Update this map whenever a reference file is added, moved, or removed.

---

## Reference Documents

| Document | What It Governs |
|---|---|
| [`index.md`](index.md) | Master overview of `steering-perception` and its four folders |
| [`product.md`](product.md) | Why the product exists, target audience summary, and measurable business goals |
| [`domain.md`](domain.md) | Business nouns, entities, roles, lifecycle states, and structural relationships |
| [`capabilities.md`](capabilities.md) | System-level functional behaviors provided across features |
| [`policy.md`](policy.md) | Permissions, prohibitions, constraints, and decision authority |
| [`layout.md`](layout.md) | Folder tree, `index.md` convention, Universal Scope Test, shared/area contracts |
| [`placement.md`](placement.md) | Ordered Decision Flow, boundary tests, and passage-level splitting |
| [`conventions.md`](conventions.md) | One-way link isolation, authoring style, and `Pending (Drafting)` lifecycle |
| [`migration.md`](migration.md) | Rules and mapping table for migrating legacy product/business docs |

---

## The Four Folders at a Glance

| Folder | Question It Answers | Sentence Shape |
|---|---|---|
| [`product`](product.md) | Why does this product exist, for whom, and what are the objectives? | *"We serve X so that Y"* |
| [`domain`](domain.md) | What things exist in this world and how do they relate? | *"An X is a Y that belongs to Z"* |
| [`capabilities`](capabilities.md) | What does the system provide or do? | *"The system does X"* |
| [`policy`](policy.md) | What is allowed, forbidden, and who decides? | *"must / must not / may / only / who decides"* |

## Standing Invariants

- **Rewrite Test:** Keep only passages that remain true if the entire tech stack is replaced. Route tech/structural passages out to `steering-topology`, `steering-tech`, or Specialist Lenses.
- **One-Way Link Direction:** Technical docs may link up to `steering-perception/`; perception files **never** link to technical docs or code.
