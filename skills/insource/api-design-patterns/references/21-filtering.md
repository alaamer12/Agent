# 21: Filtering (Chapter 22)

## 1. First-Principles Motivation (The "Why")

Standard `Get` retrieves one known ID; standard `List` browses an entire collection. Without server-side filtering, finding every `ChatRoom` matching `title = "Engineering"` forces clients to paginate through **every single resource in the database** and discard 99.9% locally -- wasting massive server compute, client memory, and network bandwidth (especially when 0 items match!). Server-side filtering pushes predicate evaluation directly onto the API server.

---

## 2. Structural Decision: Unstructured String DSL vs. Structured JSON Filter

| Dimension | String Filter (`filter: string`) - **RECOMMENDED** | Structured Filter (`{ $or: [{ title: ... }] }`) |
|---|---|---|
| **Mental Model** | Sandboxed user predicate code (`if (/* filter */) return true;`) parsed & validated by server -- just like SQL `WHERE` clauses. | Client constructs pre-parsed AST/JSON schema (MongoDB-style). |
| **Evolution & Compatibility** | Adding new operators/functions requires **zero client schema/SDK updates** (server parser adds support + docs update). | Every new operator/combinator changes the typed API schema and forces client library upgrades (same rigidity trap as Enums in Ch 5!). |
| **Readability** | `(title = "new" AND userLimit >= 5) OR title = "old"` -- instantly readable to every engineer. | Deeply nested `$or` / `$and` / `$gt` trees become unreadable fast. |
| **Transport** | Fits natively inside `GET /chatRooms?filter=...` query strings! | Awkward or impossible in `GET` query params without ugly JSON-in-URL encoding. |

### Formal Contract

```typescript
abstract class ChatRoomApi {
  @get("/chatRooms")
  ListChatRooms(req: ListChatRoomsRequest): ListChatRoomsResponse;
}

interface ListChatRoomsRequest {
  filter?: string;     // String DSL (e.g., AIP-160 / CEL / SQL WHERE subset)
  maxPageSize?: number;
  pageToken?: string;
}

interface ListChatRoomsResponse {
  results: ChatRoom[];
  nextPageToken: string | null;
}
```

Do not invent a bizarre syntax from scratch -- adopt an established standard such as **Google Filtering (AIP-160)**, **Common Expression Language (CEL)**, **RQL**, or a strictly bounded SQL `WHERE` subset.

---

## 3. Four Mandatory Behavioral Invariants (`T1`)

### 3.1 Bounded Execution Time & Hermetic Single-Resource Evaluation
- **Single-Resource Context Rule:** Conceptualize filter evaluation strictly as `evaluate(filter: string, resource: ChatRoom): boolean`. The predicate has access ONLY to fields directly present on that single resource!
- **Hard Ban on External Dereferencing / Implicit Joins:** A filter MUST be **hermetic and isolated from external I/O**. If `ChatRoom.adminUserId` is a string reference (not embedded), filtering on `administrator.employer.name = "Apple"` MUST **FAIL**!
  - *Why:* Allowing joins across foreign services opens unbounded latency ("fetching from a server on the moon"), depth limits, caching/freshness bugs, and DoS amplification via crafted deep filter paths.

### 3.2 Ban on Array-Index Addressing (`tags[0] = "new"`)
- Just like `FieldMask` (Ch 8), **NEVER allow filtering by array index** (`tags[0] = "new"`). Indexing implies strict immutable array ordering across all writes.
- **Required Mechanism:** Support **membership / contains checks** (`tags: "new"` or `"new" in tags`), treating arrays as unordered sets. If ordering truly matters, store an explicit `position` field on items and filter on `item.position = 1 AND item.title = "new"`.

### 3.3 Strictness: Surface Errors Immediately -- NEVER Silently Guess! (`T1`)
- **Deliberate Contrast With Ch 8 (`FieldMask`):** In `FieldMask`, unknown fields resolve quietly to `undefined`. In `Filtering`, **strictly reject invalid expressions with `400 Bad Request`** and point to the exact error position (e.g., `Error: Invalid field specification at position 0 ("ttile")`)!
- **Why Strictness Is Life-or-Death Here:**
  1. **Typo Silence Bug:** If `ttile = "New"` silently evaluated `undefined == "New"` -> `false`, every resource would disappear and the caller would spend hours debugging an empty list.
  2. **Catastrophic `Purge` Coupling (Ch 19):** The exact same filter engine powers `:purge`. Loose parsing or silent fallback can cause false positives that destroy production data!
  3. **Zero Silent Type Coercion:** Comparing a numeric field to a string (`userCount = "string"`) MUST return **`400 Bad Request`**, NEVER silently evaluate to `false` or auto-coerce.
- **Dynamic Map Keys Edge Case (Exercise 3):** For **static schema fields**, unknown field names MUST throw `400`. For **dynamic map fields** (`settings.someKey`), keys legitimately vary per resource instance, so missing map keys evaluate as absent (`false` for equality, or testable via key-existence operator `settings.someKey:*`), while invalid map-field roots or malformed escaping still throw `400`.

### 3.4 Custom Functions ("Break-the-Glass" Escape Hatch)
Keep the core filter grammar tiny and predictable. When users genuinely need prefix/suffix matching, substring checks, or specialized computation (like ML image tag checks), **do NOT pollute the syntax with wildcards (`title = "*(new)"`)** that require complex escaping for literal `*`. Expose explicit, documented **custom functions** instead:
- `endsWith(title, "(new)")` (Exercise 4: `endsWith(name, "man")`)
- `substring(title, 0, 5) = "(new)"`
- `imageContains(profilePhoto, "dog") = true`

---

## 4. Trade-Offs & Anti-Use Cases

- **Server Compute vs. Network Waste:** Supporting server-side filtering adds parser/index work on the server, but prevents clients from scraping entire collections. Always support filtering on any collection that can grow into hundreds/thousands of items.
- **Security Note (Injection Defense):** Never interpolate raw `filter` strings directly into SQL `WHERE` clauses! Always parse the filter string into an **AST (Abstract Syntax Tree)** with an allowlist of filterable fields/operators and emit **parameterized queries**.

---

## 5. Cross-Chapter Contracts

- **Ch 22 -> Ch 8 (`FieldMask`):** Opposite handling of unknown fields (`400` in Filter vs. silent `undefined` in FieldMask); identical ban on array indices (`items[0]`).
- **Ch 22 -> Ch 10 (`LRO`):** `ListOperations` relies on filtering over `done` and `metadata.*`.
- **Ch 22 -> Ch 19 (`Purge`):** `Purge` reuses the exact same `filter` parser and semantics.
- **Ch 22 -> Ch 23 (`Export`):** `Export` supports `filter`; `Import` explicitly bans it.
- **Ch 22 -> Ch 25 (`Soft Delete`):** `filter` narrows results *after* `includeDeleted: true` expands the base set (`{ includeDeleted: true, filter: "deleted = true" }`).

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** `filter: string` parsed server-side into AST; single-resource hermetic evaluation; no array-index filtering; strict `400` errors on unknown static fields and type mismatches; custom functions instead of ad-hoc wildcards.
- **2026 Bridge:** Adopt **Google AIP-160** (with open-source parsers in Go/Python/TS/Rust) or **CEL** (`cel-go` / `cel-python`). Enforce AST depth/node-count limits (e.g., max 20 predicates) and restrict filterable fields to indexed columns on billion-row tables, returning `400` naming the allowed filterable fields if an unindexed scan is rejected.
- **Audit Codes:** `API-200` (Structured JSON filter object forced onto API instead of evolvable string DSL), `API-201` (Filter string concatenated directly into SQL/NoSQL query causing injection vulnerability), `API-202` (Filter silently returns empty list on unknown field typo or type mismatch instead of `400`), `API-203` (Filter allows array-index addressing like `tags[0]`), `API-204` (Filter performs external service calls or unbounded cross-resource joins), `API-205` (Ad-hoc wildcard syntax added without escaping instead of custom functions like `endsWith()`).
