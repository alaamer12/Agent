# 20: Pagination (Chapter 21)

## 1. First-Principles Motivation (The "Why")

Returning an entire collection in one HTTP response breaks catastrophically as data grows (1B rows / 100 GB cannot fit in one HTTP response), and retrofitting pagination onto an unpaginated `List` endpoint later silently corrupts every existing client (proven in Ch 2 `Twapi`). Even a **single resource** can grow so large (e.g., 100 MB attachment) that it requires chunked reading. Pagination solves both via **opaque cursor tokens** (`pageToken` / `nextPageToken`) and bounded chunks (`maxPageSize` / `maxBytes`).

---

## 2. Formal Contract: Collection & Intra-Resource Pagination

```typescript
abstract class ChatRoomApi {
  // Collection pagination (on standard List)
  @get("/chatRooms")
  ListChatRooms(req: ListChatRoomsRequest): ListChatRoomsResponse;

  // Intra-resource pagination (for huge single resources)
  @get("/{id=chatRooms/*/messages/*/attachments/*}:read")
  ReadAttachment(req: ReadAttachmentRequest): ReadAttachmentResponse;
}

interface ListChatRoomsRequest {
  pageToken?: string;
  maxPageSize?: number;
}

interface ListChatRoomsResponse {
  results: ChatRoom[];
  nextPageToken: string | null; // Empty / null ONLY when pagination is truly complete!
  // totalResults?: number;     // OMIT unless strictly necessary and bounded!
}

interface ReadAttachmentRequest {
  id: string;
  pageToken?: string;
  maxBytes?: number;            // Default e.g. 1024 bytes (or domain-appropriate chunk size)
}

interface ReadAttachmentResponse {
  chunk: Attachment;            // Partial data to append to previously fetched chunks
  fieldMask: FieldMask;         // Exact fields populated in THIS chunk
  nextPageToken: string | null; // Empty/null on final chunk
}
```

---

## 3. Deep Edge-Case Dissection & Exercise Traps (Ch 21.6)

### 3.1 `maxPageSize`: Maximum vs. Exact (Latency SLO Physics)
- **Why Maximum, NEVER Exact:** Imagine scanning 10B unindexed rows with a 200ms p99 latency SLO, where 5 matching rows sit at the beginning, 5B non-matching rows sit in the middle, and 6 matching rows sit at the end.
  - Returning *exact* 10 items forces scanning 5B rows, blowing the 200ms SLO and making it impossible to separate query sparsity from a broken server.
  - Returning *up to* `maxPageSize` items lets the server stop at its 180ms time budget, return the 5 matches found so far + `nextPageToken`, and resume seamlessly!
- **Default Value:** Recommended general default is **10** (or 25-100 for tiny byte-sized records). Document it and keep it **consistent across all `List` endpoints** in the API.
- **Boundary Handling (Exercise 2):**
  - **Blank / omitted:** Apply the documented API-wide default (e.g., 10 or 25).
  - **Negative (`< 0`):** Reject with **`400 Bad Request`**.
  - **Zero (`0`):** Either treat identically to omitted (apply default) or reject (`400`) -- document explicitly and apply uniformly.
  - **Gigantic number (`3,000,000,000`):** Perfectly valid to accept and **cap/return fewer items** (e.g., 100 or what fits within the time budget) without erroring, because the contract only promises *at most* `maxPageSize`! (Rejecting above a documented ceiling like 1,000 is also acceptable if documented clearly.)

### 3.2 Termination Criteria (`T1` Invariant!)
- **NEVER stop paging when `results.length < maxPageSize` or even when `results.length === 0`!**
- **Valid Intermediate Response:** `{ "results": [], "nextPageToken": "cGFnZTE=" }` is **100% LEGAL** -- it means *"I searched for 200ms, found 0 matches in this slice, and there is more data left to scan; pass this token to continue."*
- **Sole Termination Condition:** Pagination is complete **if and only if** `nextPageToken` is empty (`""`) or `null`.

### 3.3 Token Opacity & Encryption (`T1`)
- **Base64 Alone Is NOT Opaque!** Encoding `{"offset": 10}` as `eyJvZmZzZXQiOiAxMH0=` lets clients decode, tamper with, and depend on the JSON structure -- turning your internal storage cursor into an unchangeable public API surface!
- **Mandatory Rule:** **Encrypt** the serialized cursor payload (e.g., AES-GCM with server key) and then Base64URL-encode it into a UTF-8 string so clients cannot inspect or forge it, leaving you free to swap storage backends from SQL offset to keyset cursor or Spanner snapshots with zero breaking changes.

### 3.4 Consistency (Data Smear vs. Point-in-Time Snapshots)
- On volatile collections, concurrent inserts/deletes while paging cause duplicates or skips if backed by offsets.
- **Best:** Encode a database **point-in-time snapshot timestamp** (Spanner/CockroachDB/MVCC) inside the encrypted token for strongly consistent paging.
- **Practical Default:** Encode a **cursor based on the last-seen item's sort key/ID** (keyset pagination) rather than a numeric offset, AND honestly document that concurrent writes may produce a "smear" across pages.
- **Intra-Resource Strong Consistency:** For `ReadAttachment`, single-resource reads SHOULD be strongly consistent -- if the resource is modified mid-read, abort with `409 Conflict` / `412 Precondition Failed` rather than returning a Frankenstein half-v1 / half-v2 file!

### 3.5 Token Lifetime (Expiration)
- Paging is idempotent, so an expired token is merely a retryable inconvenience (`400`/`410`).
- Set a short, documented, **uniform** expiration across all resource types (e.g., **60 minutes** is generous for most APIs; varying expiration by resource type creates surprise).

### 3.6 `totalResults` (Discouraged)
- Counting 4.9B matching rows is prohibitively slow or inaccurate on distributed databases. Omit unless strictly essential (or guaranteed small). If included, name it `totalResults` (or `resultCountEstimate` per Ch 7 if estimated).

---

## 4. ANTI-PATTERN: Offsets and Limits (`OFFSET 30 LIMIT 10`) (`T1` Ban!)

Never expose `offset` and `limit` parameters on a public Web API:
1. **Leaks Storage Internals Permanently:** Ties your public API forever to SQL-style `OFFSET`/`LIMIT`. Moving to distributed/NoSQL/eventual storage makes large offsets (`OFFSET 10000000`) `O(N)` catastrophically slow or impossible.
2. **Duplicate/Skipped Rows Under Writes:** Inserting 10 rows at the head of a list shifts page 1 items into page 2, causing clients to see the exact same items twice.
3. **Breaks Partial-Page Time Budgets:** Forces naive `results.length < limit` termination assumptions.

---

## 5. Trade-Offs & Anti-Use Cases

- **No Backward Paging (Forward-Only):** Cursor tokens do not support "previous page." If a human UI needs back/forward browsing, cache fetched pages on the client/BFF (which also gives consistent browsing).
- **No Arbitrary Page Jumps ("Jump to Page 5"):** Page numbers are meaningless on live data. Guide users to narrow results via **Filtering** (Ch 22) instead of clicking page 47.

---

## 6. Cross-Chapter Contracts

- **Ch 21 -> Ch 2 (`Twapi`) & Ch 3 (`Naming`):** Directly motivates Day-1 pagination and `maxPageSize` over `pageSize`.
- **Ch 21 -> Ch 8 (`FieldMask`):** `ReadAttachment` uses `fieldMask` to report which fields populate each byte chunk.
- **Ch 21 -> Ch 18 (`Batch`):** Never add pagination to `BatchGet` (use hard batch size caps instead).

---

## 7. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** `maxPageSize`, encrypted Base64-encoded opaque `pageToken` and `nextPageToken`, empty `nextPageToken` as sole termination signal, keyset/snapshot cursor internally, ban `offset`/`limit`, optional `GET :read` + `maxBytes` for huge single resources.
- **2026 Bridge:** Matches **Google AIP-158** (`page_token`, `next_page_token`, `page_size` -- prefer the book's clearer `maxPageSize`). Bind the encrypted cursor token to the request's `filter` hash (returning `400` if a caller mutates `filter` mid-pagination with an old `pageToken`!).
- **Audit Codes:** `API-190` (`List` endpoint returns unbounded array with no pagination), `API-191` (API exposes `offset`/`limit` or numeric `page=1,2,3` pagination), `API-192` (`pageToken` is plaintext or unencrypted Base64 exposing DB internals), `API-193` (Client/docs treat `results.length < maxPageSize` or empty `results: []` as end-of-list instead of checking empty `nextPageToken`), `API-194` (Negative `maxPageSize` accepted instead of `400`), `API-195` (`pageToken` expiration undocumented or varies inconsistently across resources), `API-196` (Intra-resource `:read` returns corrupted stitched data when resource changes mid-stream).
