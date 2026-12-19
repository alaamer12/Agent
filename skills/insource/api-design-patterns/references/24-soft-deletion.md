# 24: Soft Deletion (Chapter 25)

## 1. First-Principles Motivation (The "Why")

Standard `Delete` (Ch 7) permanently destroys data ("hard delete"). Just as Windows 95 introduced the Recycle Bin to protect humans from accidental deletion, production APIs need a recoverable safety net when a faulty filter, wrong script target, or change of heart deletes valuable data (e.g., petabytes of user records). **Soft Deletion** marks resources as deleted, hides them from normal listings, and exposes explicit `:undelete` (restore) and `:expunge` (permanent removal) operations.

---

## 2. Formal Contract & State Machine

```typescript
abstract class ChatRoomApi {
  // Modified standard Delete: soft-deletes and RETURNS the updated resource!
  @delete("/{id=chatRooms/*}")
  DeleteChatRoom(req: DeleteChatRoomRequest): ChatRoom;

  // Modified standard List: hides soft-deleted by default; opt-in via includeDeleted
  @get("/chatRooms")
  ListChatRooms(req: ListChatRoomsRequest): ListChatRoomsResponse;

  // Unchanged standard Get: STILL returns the resource even when deleted === true!
  @get("/{id=chatRooms/*}")
  GetChatRoom(req: GetChatRoomRequest): ChatRoom;

  // Custom restore method
  @post("/{id=chatRooms/*}:undelete")
  UndeleteChatRoom(req: UndeleteChatRoomRequest): ChatRoom;

  // Custom permanent deletion method (returns void)
  @post("/{id=chatRooms/*}:expunge")
  ExpungeChatRoom(req: ExpungeChatRoomRequest): void;
}

interface ChatRoom {
  id: string;
  // ...
  deleted: boolean;        // OUTPUT-ONLY (ignored if sent in Create/Update!)
  expireTime: Date | null; // Set on Delete (e.g., now + 30d); reset to null on Undelete!
}

interface ListChatRoomsRequest {
  pageToken?: string;
  maxPageSize?: number;
  filter?: string;
  includeDeleted?: boolean; // Default: false
}
```

### Soft-Deletion Lifecycle State Machine

```text
                                 CreateChatRoom
                                       |
                                       v
                         +---------------------------+
                         | ACTIVE                    |
                         | deleted = false           |
          +------------->| expireTime = null         |-------------+
          |              +---------------------------+             |
          |                |                       |               |
    :undelete              | DELETE                | :expunge      |
  (412 if ACTIVE!)         | (returns resource,    | (works on     |
  resets expireTime=null   |  412 if already del!) |  ACTIVE too!) |
          |                v                       |               |
          |  +---------------------------+         |               |
          +--| SOFT-DELETED              |         |               |
             | deleted = true            |         |               |
             | expireTime = now + TTL    |         |               |
             | (GET=200, List hides)     |         |               |
             +---------------------------+         |               |
               |                         |         |               |
        :expunge                    now >= expire  |               |
               |                         |         |               |
               v                         v         v               |
             +---------------------------------------+             |
             | HARD-DELETED / EXPUNGED (GET = 404)   |<------------+
             +---------------------------------------+
```

---

## 3. Deep Edge-Case Dissection & Exercise Traps (Ch 25.5)

### 3.1 `deleted: boolean` vs. Reusing a `state` Field (Critical Trap!)
- **Prefer `deleted: boolean` (Output-Only):** Defaults to `false`. Because it is output-only, `PATCH /chatRooms/1 { deleted: true }` **does NOT error -- it silently ignores `deleted`** so the resource stays active (mutations MUST go through `DELETE` or `:undelete`).
- **The `state = "deleted"` Restore Trap:** If a resource has states `pending_approval -> active -> suspended` and you overload `state = "deleted"`, **when someone calls `:undelete`, which state does it return to?** Was it `active` or `suspended` before deletion? You lost that information! Therefore, even on stateful resources, **keeping a separate orthogonal `deleted: boolean` alongside `state`** is usually far cleaner than overloading `state`!

### 3.2 Exact Changes to Standard Methods
1. **`Create` & `Update`:** Unchanged (`deleted` and `expireTime` are output-only and ignored if supplied).
2. **`Get`:** **Still returns `200 OK` with the resource (showing `deleted: true`)!** NEVER return `404` on `Get` for a soft-deleted resource -- knowing the exact ID means the caller may specifically be checking whether it is soft-deleted or inspecting it before undeleting.
3. **`List` (`includeDeleted` vs. `filter`):**
   - Excludes `deleted === true` by default.
   - Adds `includeDeleted?: boolean` (NOT handled solely inside `filter`) because **(a)** not all `List` methods support `filter`, and **(b)** `includeDeleted` and `filter` are orthogonal (`includeDeleted` *expands* the universe; `filter` *narrows* it).
   - **To list ONLY soft-deleted resources (Exercise 2):** Combine both: `ListChatRooms({ includeDeleted: true, filter: "deleted = true" })`!
4. **`Delete`:**
   - Return type changes from `void` to **`ChatRoom`** (returning the updated resource with `deleted: true` and `expireTime`).
   - Calling `Delete` on an **already soft-deleted** resource MUST fail with **`412 Precondition Failed`** (imperative consistency -- distinguishes "this call soft-deleted it" from "it was already soft-deleted").

### 3.3 `:undelete` & `:expunge` Rules
- **`:undelete`:** Returns the restored resource (`deleted: false`, `expireTime: null`). Calling `:undelete` on an **active (non-deleted)** resource MUST fail with **`412 Precondition Failed`**.
- **Why `:expunge` MUST Be a Separate Custom Method (Not `DELETE /x?expunge=true`):**
  1. A query flag on `DELETE` must not radically flip recoverable soft-delete into irreversible destruction.
  2. **IAM Separation:** Granting a user `DeleteChatRoom` while denying `ExpungeChatRoom` is trivial with two methods and painful with query-flag ACL inspection.
- **`:expunge` Works on Active Resources Directly (Exercise 3):** NEVER require callers to soft-delete first before calling `:expunge` -- that is just an annoying speed bump turning 1 call into 2. Calling `:expunge` on an active OR soft-deleted resource permanently erases it and returns `void` (`404` if nonexistent).

### 3.4 Expiration (`expireTime`)
- Compute and stamp `expireTime` at the **moment of soft-deletion** (e.g., `now + 30 days`), and reset `expireTime = null` on `:undelete`.
- **Policy-Change Benefit:** If you later change your retention policy from 30 days to 45 days, previously soft-deleted resources cleanly keep their stamped 30-day `expireTime`, while new deletions automatically get 45 days.
- Background sweeper logic is trivial: `if (resource.deleted && Date.now() >= resource.expireTime) hardDelete(resource)`.

### 3.5 Referential Integrity, Batch Inheritance & Versioning
- **Referential Integrity:** Soft deletion MUST enforce the **exact same** referential-integrity rule as hard deletion (Ch 13/14) -- do not allow broken references only to fail surprises when `expireTime` fires 30 days later.
- **Batch Inheritance:** `BatchDelete` inherits soft-delete behavior automatically; permanent bulk removal uses `BatchExpunge`.
- **Adding Soft Delete Across Versions:** Usually **backward incompatible** (changes `Delete` return value from `void` to resource, keeps `Get` returning `200`, delays erasure for regulated data) -- increment major version unless confirmed harmless for your audience.

---

## 4. Trade-Offs & Anti-Use Cases

- **Strict Data-Erasure Regulations (GDPR Right to Erasure):** If regulations demand immediate permanent destruction upon `Delete`, skip soft deletion and rely on compliant backup/recovery policies instead.
- **Strict Legal Retention (Financial/Medical):** Conversely, if regulations forbid permanent destruction, implement soft deletion WITHOUT `:expunge` and WITHOUT `expireTime` expiration!

---

## 5. Cross-Chapter Contracts

- **Ch 25 -> Ch 6 (Tombstoning):** Soft deletion naturally guarantees deleted IDs are never reused.
- **Ch 25 -> Ch 12 (Singletons):** Parent soft-deletion keeps singleton sub-resources alive until expunged/expired.
- **Ch 25 -> Ch 28 (Revisions):** Individual resource revisions are NEVER soft-deleted (always hard-deleted).

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** Output-only `deleted: boolean` + `expireTime`, `Get` returns soft-deleted resource, `List` hides unless `includeDeleted: true`, `Delete` returns resource and throws `412` on already-deleted, `:undelete` throws `412` on active, `:expunge` works on both active and soft-deleted.
- **2026 Bridge:** Aligns closely with **Google AIP-164** (Soft Delete, which uses `delete_time` + `expire_time` + `show_deleted`). Ensure database unique constraints (like `email` or `Membership(userId, groupId)`) explicitly decide whether soft-deleted rows hold or release unique slots (partial unique index `WHERE deleted = false` if re-registration is allowed).
- **Audit Codes:** `API-230` (`deleted` field writable directly via `PATCH` instead of output-only), `API-231` (Overloading `state="deleted"` loses pre-deletion state on `:undelete`), `API-232` (`Get` returns `404` on soft-deleted resource instead of returning resource with `deleted: true`), `API-233` (`List` returns soft-deleted items by default or lacks `includeDeleted`), `API-234` (Repeat soft-delete or undelete of active resource returns `200` instead of `412`), `API-235` (Permanent delete implemented via `DELETE ?expunge=true` flag instead of `POST :expunge`), `API-236` (`:expunge` rejects active resources forcing two-step delete), `API-237` (`expireTime` not cleared to `null` upon `:undelete`).
