# Database Architecture Pillar

## 1. Overview & Philosophy

The **database** pillar defines how an application persists relational state. It treats the
database as a durable, atomic store and keeps business rules, validation, and derived values in the
application layer where they are versioned, testable, and portable. The deliverable is two
documents: conventions that govern every table, and a table reference that describes the schema as
it actually is.

The pillar's doctrine:

- **The database is a dumb store.** Rows, foreign keys, unique indexes, and explicit transactions.
  No triggers, stored procedures, business-logic views, or business rules living in the engine.
- **Business logic has one home.** Parsing, validation, state machines, and enrichment run in the
  application layer, under the language pillar's types and the error pillar's payloads.
- **Normalize deliberately.** Choose the target form (1NF through BCNF) and document every
  denormalization with its single source of truth and synchronization mechanism.
- **Atomic domains only.** No comma-separated lists, repeating groups, or relational data hidden in
  JSON columns. Opaque client settings are the narrow exception, documented as such.
- **ANSI SQL, parameterized always.** Engine-specific SQL is an explicit, reviewed exception;
  string-built queries are prohibited.
- **Timestamps come from the application**, in ISO-8601 UTC, so tests are deterministic and clock
  drift between app and database nodes cannot change behavior.
- **Transactions have boundaries.** The document names which operations are atomic and where the
  boundary sits; nested or implicit transactions are not left to chance.
- **Migrations are code.** Versioned, forward-only, reviewable, ordered, and applied by a named
  mechanism; the table reference is regenerated from the schema, never written from memory.

**Owns:** storage philosophy, normalization target, DDL and column standards, naming, keys and
constraints, transaction boundaries, migration policy, schema documentation, table reference.

**Does NOT own:** domain types and language strictness (`language/`), error contracts for
constraint failures (`error/`), fixture and generator design (`testing/`), ORM/driver containment
(`seams/`), migration gates and schema checks (`gates/`).

## 2. Directory Structure & Assets

```text
db/
├── method.md                                                  # This file: doctrine and workflow
├── assets/
│   └── templates/
│       ├── db-conventions-template.md                         # Phase 1: binding conventions
│       └── table-reference-template.md                        # Phase 2: schema reference
├── references/
│   └── database-architecture-principles.md                    # Dumb store, normalization, prohibitions
└── examples/
    └── db-walkthrough.md                                      # Phase 1 and Phase 2 worked example
```

## 3. Workflow & Conversational Discovery

When the parent `architecture` skill routes to this pillar:

1. **Confirm the Store:** Identify the engine and version (SQLite, PostgreSQL, MySQL, a serverless
   platform), the data-access layer, and whether persistence is actually in scope. If there is no
   database, stop and record why.
2. **Pre-Analysis:** Inspect existing schemas, migrations, ORM models, queries, indexes, and any
   business rules currently implemented in the engine.
3. **Contextual Interview:** Ask Step 4 of
   [`../references/discovery-interview.md`](../references/discovery-interview.md): engine and
   version, normalization target, identifier strategy, audit columns, timestamp source, transaction
   expectations, migration tooling, retention, and reporting needs.
4. **Live Web Research:** Verify engine-specific behavior before recommending it:
   `"<engine> <version> UUIDv7 indexing"`, `"<engine> <version> generated columns"`,
   `"<engine> partial index best practices"`, `"<migration tool> zero-downtime migration"`.
5. **Phase 1 — Conventions:** Author `<docs>/architecture/db-architecture.md` (or the agreed docs
   root) using [`assets/templates/db-conventions-template.md`](assets/templates/db-conventions-template.md):
   dumb-store rule, allowed vs restricted constructs, canonical column types, query safety, naming,
   transactions.
6. **Phase 2 — Table Reference:** Author `<docs>/architecture/table-reference.md` using
   [`assets/templates/table-reference-template.md`](assets/templates/table-reference-template.md):
   every table, column, type, nullability, default, key, constraint, index, and relationship.
7. **Cross-Check:** Confirm constraint violations map to error codes, generators satisfy the
   constraints, the ORM stays behind its seam, and schema checks have a gate.

## 4. Core Rules to Decide

| Decision | What the document must state | Failure it prevents |
|---|---|---|
| Dumb-store invariant | Prohibited engine constructs and the application alternative | Hidden logic; untestable side effects |
| Normalization target | Form per domain, documented denormalizations and sync owner | Update anomalies; silent duplicate truth |
| Identifiers | Type and generation point (application or database) | Distributed-id collisions; opaque joins |
| Canonical columns | Standard type, nullability, defaults, timestamps | Inconsistent rows; timezone bugs |
| Naming | Tables, columns, keys, indexes, constraints | Ambiguous schemas; migration churn |
| Query safety | Parameterization, projection rules, no `SELECT *` in contracts | Injection; accidental coupling |
| Transactions | Atomic operations and boundary ownership | Partial writes; race conditions |
| Migrations | Tool, ordering, rollback policy, review gate | Drift between environments |

## 5. Route Map

| File | Read when |
|---|---|
| [`references/database-architecture-principles.md`](references/database-architecture-principles.md) | Deciding the dumb-store rule, normalization target, or prohibited constructs |
| [`assets/templates/db-conventions-template.md`](assets/templates/db-conventions-template.md) | Authoring Phase 1 `db-architecture.md` |
| [`assets/templates/table-reference-template.md`](assets/templates/table-reference-template.md) | Authoring Phase 2 `table-reference.md` |
| [`examples/db-walkthrough.md`](examples/db-walkthrough.md) | A worked Phase 1 → Phase 2 execution would help |

## 6. Cross-Pillar Reconciliation

- **`language/`** — row and repository types obey the typing tiers; identifiers are branded or
  semantic types, not bare integers at the domain boundary.
- **`error/`** — unique/foreign-key/check violations map to domain errors at the repository
  boundary; raw driver exceptions never escape.
- **`testing/`** — generators produce valid aggregates that satisfy every constraint; the database
  used in a test is declared by the testing pillar's lanes.
- **`seams/`** — the ORM, query builder, or driver is a vendor capability behind a seam; the
  database pillar decides schema and SQL, the seam decides who may know the vendor.
- **`gates/`** — schema drift, migration ordering, and destructive-change checks get a gate row or
  are explicitly advisory.
- **`plugin/`** — extension storage uses the same conventions; a plugin's private tables are still
  part of the table reference.

## 7. Evidence Standard

The evidence is the schema itself: DDL excerpts or migration files, the table reference generated
from the live schema, a parity check that every table and column appears in both, constraint
coverage, the transaction boundary list, and query plans for declared hot paths. A database document
that quotes "the schema is normalized" without the DDL, the reference, and the migration list is a
claim about intent, not a description of the store.
