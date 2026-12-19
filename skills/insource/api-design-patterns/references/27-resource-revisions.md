# 27: Resource Revisions (Chapter 28)

## 1. First-Principles Motivation (The "Why")

Standard resources only store their **present state** -- every update overwrites the past. For legal contracts, purchase orders, ad campaigns, configuration files, or collaborative documents, discarding history makes debugging regressions impossible and prevents rolling back to a known-good state. **Resource Revisions** preserve timestamped, uniquely identified snapshots of a resource using the **exact same resource interface** (just two extra output-only fields!), enabling point-in-time retrieval, history browsing, atomic rollback, and targeted revision erasure.

---

## 2. Formal Contract

```typescript
abstract class ChatRoomApi {
  // Standard Get handles BOTH latest (`messages/2`) AND specific revision (`messages/2@abcd`)!
  @get("/{id=chatRooms/*/messages/*}")
  GetMessage(req: GetMessageRequest): Message;

  // Explicit revision creation (omit if revisions are strictly implicit!)
  @post("/{id=chatRooms/*/messages/*}:createRevision")
  CreateMessageRevision(req: CreateMessageRevisionRequest): Message;

  // Atomic rollback: creates a BRAND-NEW latest revision copied from `revisionId`!
  @post("/{id=chatRooms/*/messages/*}:restoreRevision")
  RestoreMessageRevision(req: RestoreMessageRevisionRequest): Message;

  // Hard-deletes a single historical revision (HTTP DELETE + custom `:deleteRevision`!)
  @delete("/{id=chatRooms/*/messages/*}:deleteRevision")
  DeleteMessageRevision(req: DeleteMessageRevisionRequest): void;

  // Paginated history listing attached to the resource (`id`, NOT `parent`!)
  @get("/{id=chatRooms/*/messages/*}:listRevisions")
  ListMessageRevisions(req: ListMessageRevisionsRequest): ListMessageRevisionsResponse;
}

interface Message {
  id: string;
  content: string;
  // Adding just these 2 fields makes ANY resource revisable (no duplicate Revision interface!)
  revisionId: string;         // Always populated (even at initial creation!)
  revisionCreateTime: Date;   // Timestamp when snapshot was persisted
}

interface RestoreMessageRevisionRequest {
  id: string;
  revisionId: string;
}

interface ListMessageRevisionsRequest {
  id: string;                 // Target resource ID (NOT `parent`!)
  maxPageSize?: number;
  pageToken?: string;
}
```

---

## 3. Deep Edge-Case Dissection & Exercise Traps (Ch 28.5)

### 3.1 Revision Identifiers: Random 60-Bit Base32 + Checksum (NEVER Sequential or Timestamps!)
Why NOT use incrementing integers (`1, 2, 3, 4`) or Unix timestamps (`1601562420`)?
- **Sequential Numbers Fail on Deletion:** Deleting revision `3` leaves an obvious gap (`1, 2, 4`), leaking that history was scrubbed!
- **Timestamps Risk Concurrent Collisions:** High-concurrency writes in the same second/millisecond can collide.
- **Canonical Rule:** Reuse Ch 6's **random Crockford Base32 + Mod-37 checksum**, sized at **60 bits (12 chars + 1 checksum = 13 chars)** since one resource has far fewer revisions than a global table has resources. Keep the checksum so typos (`400`) stay distinguishable from deleted revisions (`404`). Chronological ordering comes strictly from `revisionCreateTime`.

### 3.2 Creating Revisions: Implicit vs. Explicit
- **Rule of Consistency:** Pick ONE primary strategy across all revisable resources in an API (do not mix arbitrarily).
- **Mandatory Creation Invariant (`T1`):** Regardless of implicit or explicit strategy, **when a revisable resource is first created, it MUST immediately populate `revisionId` and `revisionCreateTime`!** Never leave initial resources revision-less.
- **Implicit Revisions:** Server auto-snapshots on every update (Google Docs / GitHub Issues -- safest default), on a schedule (end-of-day if modified), or on domain milestones (e.g., `PublishBlogPost()`).
- **Explicit Revisions:** Caller explicitly invokes `POST /{id}:createRevision` to checkpoint the current state.

### 3.3 Retrieving Specific Revisions (`@` Separator & The "You Get What You Ask For" Invariant!)
Use `@` to attach a revision ID directly inside the standard `Get` request's `id` field: `GET /chatRooms/1/messages/2@abcd`.
- **The Sacred Invariant (`assert(GetResource({ id }).id === id)`):**
  - Requesting `GET /chatRooms/1/messages/2` (latest alias) returns `{ id: "chatRooms/1/messages/2", revisionId: "abcd", ... }` (**no `@` in `id`**, `revisionId` populated!).
  - Requesting `GET /chatRooms/1/messages/2@abcd` returns `{ id: "chatRooms/1/messages/2@abcd", revisionId: "abcd", ... }` (**`@abcd` preserved in `id`**!).
  - Never alter the returned `id` away from what the caller requested!

### 3.4 Restoring a Previous Revision (`:restoreRevision` -- Append-Only Copy!)
- **NEVER rewrite history** by bumping an old revision's timestamp to the top!
- `:restoreRevision` MUST **atomically copy** the target old revision's data into a **brand-new revision** with a **brand-new `revisionId`** and current `revisionCreateTime` at the top of the stack (like photocopying page 2 and placing the photocopy on top).
- **Why Custom Method Over DIY Client Loop?** Client-side `Get(id@old) -> Update(id) -> CreateRevision(id)` takes 3 non-atomic round-trips vulnerable to concurrent overwrites.
- **Restoring When Already Equivalent (Exercise 4):** Still create a new revision (or return cleanly if documented as no-op -- creating a new revision preserves an unambiguous audit record that a restore event occurred at timestamp T).

### 3.5 Deleting Revisions (`:deleteRevision` -- Three Mandatory Safety Rules!)
Why support deleting revisions at all? **Accidental PII/secret leakage** (credit cards, SSNs, API keys stored in a past edit stay exposed forever unless erasable).
1. **Separate Custom Method (`DELETE /{id}@rev:deleteRevision`) -- NEVER Overload Standard `DELETE`!** Overloading standard `DELETE /{id}` to accept `@revId` creates a lethal footgun: one missing `@revId` variable substitution wipes the **entire resource and all history** instead of one revision!
2. **Deleting the Current (Most Recent) Revision -> `412 Precondition Failed`!** Allowing deletion of the active revision would covertly turn `:deleteRevision` into a rollback operation AND leave undefined behavior on the sole remaining revision. Reject with `412` (caller must restore another revision or delete the resource first).
3. **NEVER Soft-Delete Revisions (`T1`):** Even if the parent resource supports Soft Deletion (Ch 25), `:deleteRevision` MUST always **hard-delete** permanently (and `:restoreRevision` may restore a non-deleted revision over a soft-deleted resource if allowed by policy).

### 3.6 Handling Child Resources (Avoid Hierarchy-Aware Revisions!)
Keep revisions scoped to a **single resource and its inline fields** by default. Snapshotting an entire parent + thousands of child resources (`ChatRoom` + all `Messages`) causes explosive storage and restore complexity. Only build hierarchy-aware revisions when legally/strictly required and `:export`/backup cannot satisfy the need.

---

## 4. Trade-Offs & Anti-Use Cases

- **Storage & Complexity Tax:** Tracking revisions multiplies storage footprint and surface area (4 extra custom methods). Avoid revisions unless history/audit/rollback is a real domain requirement.

---

## 5. Cross-Chapter Contracts

- **Ch 28 -> Ch 6 (IDs):** Uses 60-bit Crockford Base32 + Mod-37 checksum for `revisionId`.
- **Ch 28 -> Ch 21 (Pagination):** `:listRevisions` obeys full `maxPageSize` / `pageToken` / `nextPageToken` pagination.
- **Ch 28 -> Ch 25 (Soft Delete):** Revisions are strictly hard-deleted even on soft-deletable resources.

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** `revisionId` (60-bit random Base32 + checksum) + `revisionCreateTime` on same resource interface; `GET id@revId` preserving `res.id == req.id`; `:listRevisions` (`GET` with `id`), `:createRevision` (`POST`), `:restoreRevision` (`POST`, append-only new revision), `:deleteRevision` (`DELETE`, hard-delete only, `412` on current).
- **2026 Bridge:** Mirrors **Google AIP-162** (Resource Revisions, `CommitRevision` / `ListRevisions` / `Rollback` / `DeleteRevision`, using `@` delimiter). For large binary/JSON resources, store revisions internally using immutable content-addressed blocks or delta compression while presenting full snapshots on the API surface.
- **Audit Codes:** `API-260` (Revision IDs use sequential integers `1,2,3` or timestamps instead of random IDs), `API-261` (Standard `DELETE /{id}` overloaded to delete single revisions instead of dedicated `:deleteRevision`), `API-262` (`:deleteRevision` allows deleting the current active revision instead of `412`), `API-263` (`:restoreRevision` mutates old revision timestamp instead of appending a new revision), `API-264` (`GET id@revId` strips `@revId` from returned `resource.id`), `API-265` (Individual revisions soft-deleted instead of hard-deleted), `API-266` (Newly created revisable resource leaves `revisionId` null/empty).
