# domain

> Defines `domain/`: business concepts, entities, roles, lifecycle states, and vocabulary carrying relationships and behavior. Lives in `steering-perception/`; see [`index.md`](index.md).

**Scope rule.** Default to `<area>/domain/`; use `shared/domain/` only after the [Universal Scope Test](layout.md#universal-scope-test) passes. Area files link to shared facts and write only their local delta.

**Holds.** Entities, roles, lifecycle states, and concepts with business meaning and relationships (sentence shape: *"An X is a Y that belongs to Z"*).

**Shape.** Topic-named Markdown files (e.g., `user-tiers.md`, `leagues.md`, `portfolio-concepts.md`).

**Does not hold.**
- Why the product exists or its audience summary ([`product.md`](product.md)).
- What actions the system performs ([`capabilities.md`](capabilities.md)).
- Permissions, constraints, or authority boundaries ([`policy.md`](policy.md)).
- Bare dictionary terms with no relationships (glossary outside steering; see [`placement.md`](placement.md)).
- Technical database tables, columns, or wire schemas (reference docs outside perception).

**The test.** Nouns and relationships.
- *Goal-change test:* If business goals or marketing segments change, `product/` changes while `domain/` holds steady. When a new business entity or state is introduced, `domain/` changes.
- *Reference test:* If other docs link to a passage to understand what a term means and how it connects to other entities, it belongs in `domain/`.

**Example (`<area>/domain/user-tiers.md`).**
"A user tier represents the experience and autonomy level of an account holder. There are three tiers. The youngest tier is managed by a guardian account, which has oversight of the child's progress and savings goals."

**Example (`<area>/domain/group-competitions.md`).**
"A competition group is an association of users competing on shared return metrics. A group belongs to an institution or family, has a membership roster, and progresses through three lifecycle states: open, active, and concluded."
