# 12: Cross References (Chapter 13)

## 1. First-Principles Motivation (The "Why")

Resources rarely live in isolation. One resource frequently points to another resource in the same API, in a sibling API from the same provider, or anywhere on the internet. While storing a string ID pointer looks trivial, leaving **naming, referential integrity on deletion, and pass-by-reference vs. pass-by-value semantics** undefined creates circular deletion deadlocks, cascading write stampedes, and stale-data confusion.

---

## 2. Formal Contract: Static & Dynamic References

```typescript
// Static reference: target type is fixed and conveyed by field name (<name>Id)
interface Book {
  id: string;
  authorId: string;   // Suffix `Id` signals a reference pointer, NOT embedded data
  title: string;
}

interface Author {
  id: string;
  name: string;
}

// Dynamic reference: target resource type varies per instance
interface ChangeLogEntry {
  id: string;
  targetId: string;   // Unique identifier of target resource (e.g., "authors/1234")
  targetType: string; // Explicit type URI/name (e.g., "api.mycompany.com/Author")
  description: string;
}
```

### Naming Rules
- **Static Reference:** String field ending in **`Id`** (`authorId`, `billingAddressId`). Using strings allows pointing seamlessly to local resources, cross-service resources, or external URIs.
- **Embedded Value Copy:** Omit the `Id` suffix (`author: Author`) so callers immediately know whether they have a pointer or a data copy.
- **Dynamic Reference:** Pair `targetId: string` with `targetType: string` whenever one field can point to multiple distinct resource types (e.g., audit logs, activity feeds, generic comments).

---

## 3. Deep Edge-Case Dissection: Referential Integrity (`T1` Design Trade-Off)

Suppose `Book` references `authorId: "authors/1"`, and someone calls `DeleteAuthor("authors/1")`. What are the 3 options, and why do options 1 and 2 fail at scale?

| Option | Behavior on `DeleteAuthor` | Why It Fails in Large-Scale Web APIs |
|---|---|---|
| **1. Restrict / Block Deletion** | Throw error if any `Book` still points to `Author`. | **(a)** Forces users to delete 10,000 books just to remove 1 author. **(b) Circular Reference Deadlock:** If `Author.favoriteBookId` points to their own `Book` and `Book.authorId` points back to `Author`, **neither resource can EVER be deleted!** |
| **2. Cascade Nullify (`SET NULL`)** | Delete `Author` and set `Book.authorId = null` everywhere. | **Write Stampede & Broken Atomicity:** If a prolific entity is referenced by 10M records, one standard `DELETE` triggers 10M writes, cannot complete atomically, violates Ch 7's zero-side-effect rule, and leaves partial dangling pointers on mid-flight failure. |
| **3. Decoupled / Tolerate Dangling Pointers (Recommended)** | Allow `DeleteAuthor` cleanly; leave `Book.authorId` untouched. Consumers expect references may resolve to `404`. | Keeps `Delete` fast, atomic, side-effect-free, immune to circular deadlocks, and horizontally scalable across services and external APIs. |

### Value vs. Reference (Pass-by-Value vs. Pass-by-Reference)
Why not embed `author: Author` directly on `Book` to avoid the 2nd network call (`GetBook` -> `GetAuthor`)?

1. **Backend Compute vs. Stale Cache Dilemma:** Populating `author` live via SQL `JOIN` burdens the DB on every `GetBook`; caching a copy inside `Book` creates a painful cache-invalidation problem whenever `Author` updates.
2. **Unbounded Payload Bloat:** Every new field added to `Author` (and `Publisher`, etc.) bloats `GetBook` and `ListBooks` responses forever.
3. **Mutation Ambiguity:** On `CreateBook({ author: { id } })`, setting only `id` inside a full `Author` object feels bizarre; worse, on `UpdateBook({ author: { name: "New Name" } })`, callers cannot tell whether updating `Book` mutates the global `Author` resource or fails!
- **Canonical Choice:** Use **references (`authorId`)** by default. Only store an inline value copy when you explicitly want a **frozen historical snapshot** (e.g., billing address on a finalized `Invoice`, or `Execution.job` in Ch 11) and document its staleness clearly!

### Exercise Traps (Ch 13.5)
- **Exercise 3 (Dropping a Referential Integrity Guarantee Later):** If v1 promises "we guarantee all references remain valid" and v1.5 drops that guarantee at scale, **that is a severe backward-incompatible breaking change (Ch 24)** because existing client code was written without `404` handling on dereferenced IDs and will crash in production. Never promise global referential integrity unless you can uphold it forever!

---

## 4. Trade-Offs & Anti-Use Cases

- **N+1 Round-Trips:** Pure references require extra calls (`GetBook` + `GetAuthor`). Mitigate with `BatchGet` (Ch 18), client-side caching, or a **GraphQL / BFF** composition layer rather than embedding mutable foreign resources.

---

## 5. Cross-Chapter Contracts

- **Ch 13 -> Ch 4 (Scope & Hierarchy):** Explains *why* Ch 4 bans "In-Line Everything" for shared mutable entities.
- **Ch 13 -> Ch 14 (Association Resources):** Extends the referential-integrity table (`Cascade`, `Restrict`, `Set Null`, `Do Nothing`) to many-to-many join resources.
- **Ch 13 -> Ch 25 (Soft Delete):** Soft deletion MUST preserve whatever referential-integrity rule hard deletion already enforces (never diverge!).

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** String `*Id` references (plus `targetType` for dynamic targets), decoupled lifecycle tolerating dangling pointers, avoid inline copies of mutable foreign resources.
- **2026 Bridge:** If your API is strictly internal/low-fanout and requires convenience expansion, an optional explicit `expand` / `include` query pattern (Stripe-style) is a clean `T3` alternative ONLY if updates still strictly accept `*Id` strings (never nested foreign mutations) and expansion depth is hard-capped at 1-2 levels.
- **Audit Codes:** `API-110` (Reference field missing `Id` suffix or embedded copy misleadingly suffixed `Id`), `API-111` (Dynamic reference missing `targetType` discriminator), `API-112` (Circular reference deadlock caused by strict `Restrict` delete rules), `API-113` (Unbounded cascading `SET NULL` write storm inside standard `Delete`), `API-114` (Mutable foreign resource embedded inline allowing ambiguous nested updates), `API-115` (Undocumented promise of referential integrity dropped in a minor version).
