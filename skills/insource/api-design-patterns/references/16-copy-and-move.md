# 16: Copy and Move (Chapter 17)

## 1. First-Principles Motivation (The "Why")

In an ideal world, resource hierarchies are perfectly designed and users never misplace or misname resources. In reality, users occasionally need to **duplicate** a resource (`:copy`) or **relocate/rename** a resource (`:move`). Because IDs are immutable under standard `Update` (Ch 6 & 7), both operations MUST be **custom methods** (`POST`) -- yet behind their deceptively tiny signatures hide some of the hardest distributed-systems invariants in API design (cascading children, internal/external references, binary data copying, inherited policy conflicts, and snapshot atomicity).

---

## 2. Formal Contract & Identifier Rules

```typescript
abstract class ChatRoomApi {
  @post("/{id=chatRooms/*}:copy")
  CopyChatRoom(req: CopyChatRoomRequest): ChatRoom; // Or Operation<ChatRoom, ...> if large!

  @post("/{id=chatRooms/*/messages/*}:move")
  MoveMessage(req: MoveMessageRequest): Message;    // Or Operation<Message, ...> if large!
}

interface CopyChatRoomRequest {
  id: string;
  destinationId?: string;     // ONLY expose if API permits user-specified IDs!
}

interface CopyMessageRequest {
  id: string;
  destinationParent: string;  // Required for child resources (may equal source parent)
  destinationId?: string;     // ONLY if user-specified IDs are allowed; blank = server-generated
}

interface MoveMessageRequest {
  id: string;
  destinationId: string;      // Single complete target ID (parent + local ID)
}
```

### Critical Identifier Rules
1. **Copy Mirrors `Create` ID Policy (`T1`):** If `Create` bans user-chosen IDs, `:copy` MUST also ban `destinationId` -- otherwise callers exploit `:copy` as a loophole to pick custom IDs!
2. **Copy Collision (`409 Conflict`):** If `destinationId` is allowed and already taken, **abort with `409 Conflict`**. NEVER silently fall back to a server-generated ID.
3. **Move Uses One `destinationId` Field:**
   - If user-specified IDs are allowed, any valid full ID (rename and/or reparent) is accepted.
   - If server-generated IDs only, `destinationId` may ONLY change the **parent prefix** while keeping the local ID segment identical (`chatRooms/1234/messages/abcd` -> `chatRooms/5678/messages/abcd`).
4. **Top-Level Resource + Server-Generated IDs -> NO `:move` Method:** Moving either renames or reparents. A top-level resource has no parent; if IDs cannot be user-chosen, `:move` is completely meaningless and MUST NOT exist.

---

## 3. Deep Edge-Case Dissection (The 5 Hidden Traps)

### Trap 1: Child Resources (Mandatory Cascading)
Copying or moving a `ChatRoom` MUST recursively copy or move ALL child `Message` resources under the new parent (`chatRooms/old/messages/2` -> `chatRooms/new/messages/2`). Leaving children behind produces a broken duplicate that violates predictability. (Because work scales with child count, large hierarchies often require returning an LRO per Ch 10.)

### Trap 2: Related Resources (Internal vs. External References)
- **Moving -> Internal Referential Integrity:** If `MessageReviewReport.messageId` points to `chatRooms/old/messages/2`, moving that message (directly OR via moving its parent `ChatRoom`!) MUST update every internal referencing record to `chatRooms/new/messages/2`. *(This extreme complexity is the #1 reason to avoid `:move` whenever possible!)*
- **Copying -> Case-by-Case Design Decision:** Never blindly duplicate all referencing resources! When copying a `ChatRoom`, NEVER duplicate `User` members. For `MessageReviewReport`, decide whether the report stays tied to the original or references both.
- **External Internet References:** Do NOT attempt to guarantee referential integrity for external links across the open web (`GET /files/*`). External URLs are best-effort; `404` after a move is accepted internet reality.

### Trap 3: External Binary Data (Copy-on-Write!)
When a `File` resource points to multi-gigabyte raw bytes in object storage:
- **On `:move`:** Relocate only the metadata/control-plane record; leave the underlying raw bytes untouched.
- **On `:copy`:** Never expose live copy-by-reference semantics (where editing copy B silently mutates original A!). Use **Copy-on-Write (CoW)**: initially share the underlying immutable blob pointer, and materialize a physical byte copy only if either resource's bytes are later modified. Document semantics clearly.

### Trap 4: Inherited Metadata / Policy Conflicts (`T1`)
Suppose `ChatRoom A` allows 200-char messages and `ChatRoom B` enforces `messageLengthLimit: 100`. What happens when copying/moving a 140-char `Message` into `ChatRoom B`?
- **BANNED Option 1 (Allow Invalid State):** Creates a "zombie" resource inside `ChatRoom B` whose future `PATCH` calls all fail validation until its length is shrunk.
- **BANNED Option 2 (Silent Truncation):** Silently destroys user data (unpredictable, irreversible).
- **MANDATORY Rule:** **Reject and abort the entire copy/move operation** (`400`/`412`) with clear details listing every violating resource (including violations discovered inside cascaded children) so the user decides whether to relax destination policy or edit/remove offending items.
- **Security Policy Inheritance (Exercise 4):** A moved resource inherits the **new parent's** access control policy (consistent with hierarchical IAM in Ch 4); validate caller permissions on *both* source (read/delete) and destination (create) before executing!

### Trap 5: Atomicity & The Write-Lock DoS Vulnerability
- **Best Solution:** Execute `:copy` and `:move` inside a **database transaction or point-in-time snapshot**.
- **If Snapshots Are Unavailable:**
  - *For `:copy`:* Document honestly that the copy may be a **time smear** of concurrent edits (never silently promise snapshot consistency you lack).
  - *For `:move`:* Ignoring concurrency is **much worse than a smear** -- if someone updates `MessageReviewReport` concurrently while `:move` rewrites references, `:move` can **clobber committed user edits**!
  - **WARNING Against Global Write Locks:** Locking the API/DB for writes during `:copy`/`:move` turns the endpoint into a trivial **Denial-of-Service (DoS) attack vector** (flood `:copy` requests to freeze all writes). If your storage lacks snapshots/transactions, seriously reconsider offering `:copy`/`:move` at all.

---

## 4. Trade-Offs & Anti-Use Cases

- **Copy != Move in Architectural Smell:** `:copy` is often genuinely useful even in clean APIs. Needing **`:move`**, however, is frequently a symptom of a **bad resource hierarchy** (Ch 4 & Ch 6) where a mutable association (`shelfId`) was mistakenly encoded as a parent-child path (`shelves/1/books/1`). Always audit your resource layout before shipping `:move`!

---

## 5. Cross-Chapter Contracts

- **Ch 17 -> Ch 4 & Ch 6 (Hierarchy & IDs):** Enforce identical user-ID rules; audit whether `:move` should be replaced by a mutable reference field.
- **Ch 17 -> Ch 10 (LROs):** Copying/moving large parent trees with thousands of children should return `Operation<Resource, Metadata>`.
- **Ch 17 -> Ch 26 (Dedup):** `:copy` is non-idempotent and should accept `requestId`.

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** `POST /{id}:copy` and `POST /{id}:move` returning the destination resource (or LRO), cascading children, CoW for blobs, rejecting inherited metadata conflicts, snapshot atomicity without global write-lock DoS.
- **2026 Bridge:** If source and destination live in different shards/regions, return an LRO with saga/outbox compensation rather than holding cross-shard locks, and require explicit IAM permission on both source and destination parents.
- **Audit Codes:** `API-150` (`:copy` allows `destinationId` even though `Create` bans user-chosen IDs), `API-151` (`:copy` silently generates fallback ID on `destinationId` collision instead of `409`), `API-152` (`:copy`/`:move` silently truncates or allows invalid resources violating destination inherited metadata), `API-153` (`:copy`/`:move` orphans child resources), `API-154` (`:copy` uses naive copy-by-reference allowing cross-mutation of external blobs), `API-155` (`:copy`/`:move` uses global write lock exposing DoS vector), `API-156` (`:move` exposed on top-level resource with server-only IDs).
