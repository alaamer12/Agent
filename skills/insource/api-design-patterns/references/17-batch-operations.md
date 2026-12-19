# 17: Batch Operations (Chapter 18)

## 1. First-Principles Motivation (The "Why")

Standard methods operate atomically on **one** resource at a time. When a workflow needs to manipulate multiple resources together (e.g., enabling a logging configuration AND setting it as default, or fetching 50 IDs without 50 round-trips), issuing sequential individual HTTP calls creates network overhead AND **non-atomic partial failure states**. Rather than inventing a complex general-purpose distributed SQL transaction protocol over HTTP, **Batch Operations** deliver bounded, single-call, **100% atomic** bulk versions of `Get`, `Create`, `Update`, and `Delete`.

---

## 2. Formal Contract: All 4 Batch Methods (Note: NO `BatchList`!)

```typescript
abstract class ChatRoomApi {
  // BatchGet uses HTTP GET (idempotent; IDs passed via repeated query params)
  @get("/chatRooms:batchGet")
  BatchGetChatRooms(req: BatchGetChatRoomsRequest): BatchGetChatRoomsResponse;

  @get("/{parent=chatRooms/*}/messages:batchGet")
  BatchGetMessages(req: BatchGetMessagesRequest): BatchGetMessagesResponse;

  // Mutating batch methods ALL use HTTP POST (including BatchUpdate & BatchDelete!)
  @post("/chatRooms:batchCreate")
  BatchCreateChatRooms(req: BatchCreateChatRoomsRequest): BatchCreateChatRoomsResponse;

  @post("/{parent=chatRooms/*}/messages:batchCreate")
  BatchCreateMessages(req: BatchCreateMessagesRequest): BatchCreateMessagesResponse;

  @post("/chatRooms:batchUpdate")
  BatchUpdateChatRooms(req: BatchUpdateChatRoomsRequest): BatchUpdateChatRoomsResponse;

  @post("/{parent=chatRooms/*}/messages:batchUpdate")
  BatchUpdateMessages(req: BatchUpdateMessagesRequest): BatchUpdateMessagesResponse;

  @post("/chatRooms:batchDelete")
  BatchDeleteChatRooms(req: BatchDeleteChatRoomsRequest): void;

  @post("/{parent=chatRooms/*}/messages:batchDelete")
  BatchDeleteMessages(req: BatchDeleteMessagesRequest): void;
}
```

### Input Shapes: Deliberate Simplicity Over Rigid Uniformity
| Method | HTTP Verb | Input Structure | Hoisted Fields | Response |
|---|---|---|---|---|
| **BatchGet** | **`GET`** | `ids: string[]` (hoisted IDs in query string) | `parent?`, `fieldMask?` (1 mask for all!) | `{ resources: T[] }` (same order!) |
| **BatchDelete** | **`POST`** (not `DELETE`!) | `ids: string[]` | `parent?` | `void` |
| **BatchCreate** | **`POST`** | `requests: Create<T>Request[]` | `parent?` | `{ resources: T[] }` (same order!) |
| **BatchUpdate** | **`POST`** (not `PATCH`!) | `requests: Update<T>Request[]` | `parent?`, `fieldMask?` | `{ resources: T[] }` (same order!) |

*Why `POST` for `BatchDelete` and `BatchUpdate`?* Custom methods default to `POST` (Ch 9); `HTTP DELETE` does not reliably carry JSON request bodies across proxies/servers, and `HTTP PATCH` applies to a single resource representation.

---

## 3. Five Non-Negotiable Invariants (`T1`)

### 3.1 100% Atomicity (All Succeed or All Fail -- ZERO Partial Success!)
- If **even 1 out of 10,000** items fails (not found, unauthorized, validation failure, already deleted in `BatchDelete`), the **entire batch MUST fail atomically** and roll back all changes.
- **Even for `BatchGet`:** If 1 of 100 IDs is missing or forbidden, fail the whole call! If callers want best-effort retrieval of whichever IDs exist, direct them to standard `List` with a `filter` (`id IN (...)`).
- **Even for `BatchDelete`:** Because standard `Delete` is imperative (Ch 7), if 1 of 100 IDs was already deleted, fail the entire `BatchDelete`.
- **Why:** Eliminates complex partial-success response envelopes (`succeeded[]`, `failed[]`, `partialErrors[]`) and preserves true transactional semantics.

### 3.2 Target the Collection, NEVER the Parent Resource
- `POST /chatRooms/*/messages:batchUpdate` (GOOD)
- `POST /chatRooms/*:batchUpdateMessages` (BAD)

### 3.3 Exact Result Order Preservation
- `response.resources[i]` MUST correspond 1-to-1 with `request.requests[i]` (or `request.ids[i]`).
- **Why Critical on `BatchCreate`:** When server-generated IDs are used, callers have **no IDs beforehand**. If results return out of order, callers are forced into brittle deep-object equality comparisons to discover which created resource received which server ID!

### 3.4 Hoisted Field Conflict Rejection (Zero Silent Overrides!)
- `BatchUpdate` allows hoisting a shared `fieldMask` (and/or `parent`) onto the batch envelope alongside per-item `requests[]`.
- **Strict Rule:** If a hoisted field is set (e.g., `parent: "chatRooms/1"` or `fieldMask: ["title"]`) and ANY child request specifies a **different** value (`parent: "chatRooms/2"` or `fieldMask: ["description"]`), **reject the entire batch immediately with `400 Bad Request`**. Never guess whether the child was meant to override the parent! Child fields must either match the hoisted value or be omitted.
- **Anti-Pattern to Avoid:** Never use parallel arrays (`parents: string[], resources: Message[]`) -- fragile index-alignment hazard. Wrap per-item metadata inside `requests: CreateMessageRequest[]`.

### 3.5 Cross-Parent Wildcard (`-`) & The Future Sharding Trap
- To operate atomically across multiple parents, pass `-` in the URL parent segment (`POST /chatRooms/-/messages:batchCreate`) and specify each item's exact `parent` inside `requests[]`.
- **CRITICAL ARCHITECTURAL WARNING:** Think twice before enabling `-`! Today your data may live in one SQL database. Tomorrow you may shard horizontally by `parent` (`chatRoomId`). Supporting atomic cross-parent batches across shards becomes prohibitively expensive or impossible -- and removing `-` support later is a **breaking change (Ch 24)**!

### 3.6 Bounded Upper Limit -- NEVER Paginate Batches
- Do NOT add `pageToken`/`nextPageToken` to `BatchGet` (or any batch method). Define and enforce a documented **hard upper bound** on batch size (e.g., max 100 or 1,000 items) and return `400 Bad Request` if exceeded.

---

## 4. Trade-Offs & Anti-Use Cases

- **Strict Atomicity vs. Convenience:** Failing an entire 100-item `BatchDelete` because 1 item was already deleted can annoy scripts. That friction is the deliberate price of clean transactional guarantees and simple response shapes.
- **Why No `BatchList`?** Listing already operates on a collection and supports filtering + pagination; batching multiple paginated streams explodes complexity.
- **Input Asymmetry:** `BatchGet`/`BatchDelete` accept flat `ids[]` while `BatchCreate`/`BatchUpdate` accept `requests[]` -- an intentional trade-off favoring simplicity over needless wrapper indirection on ID-only calls.

---

## 5. Cross-Chapter Contracts

- **Ch 18 -> Ch 8 (`FieldMask`):** `BatchGet` supports one hoisted `fieldMask` applied uniformly; `BatchUpdate` supports per-item or hoisted `fieldMask` with strict conflict rejection.
- **Ch 18 -> Ch 19 (`Purge`):** When you do NOT know the IDs in advance, `List` + `BatchDelete` suffers TOCTOU race conditions; Ch 19 (`Purge`) solves criteria-based deletion.
- **Ch 18 -> Ch 25 (`Soft Delete`):** `BatchDelete` inherits soft-delete semantics automatically; permanent bulk removal uses `BatchExpunge`.
- **Ch 18 -> Ch 26 (`Dedup`):** Large `BatchCreate` responses cached by `requestId` increase cache memory footprint -- size cache accordingly rather than abandoning response caching.

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** `BatchGet` (`GET`), `BatchCreate`/`BatchUpdate`/`BatchDelete` (`POST`), collection-targeted `:batch<Method>`, 100% atomic, exact order preserved, hoisted conflict rejection, `-` cross-parent wildcard only if sharding permits, hard size cap (no pagination).
- **2026 Bridge:** Aligns directly with **Google AIP-231 / 233 / 234 / 235**. Note on `BatchGet` URL length: if large batches of long IDs exceed proxy URL limits (~2-8 KB), either keep the `BatchGet` item limit conservative (e.g., <= 50-100 IDs) or document `POST :batchGet` only as an explicit `T3` waiver when URL limits cannot fit required batch sizes.
- **Audit Codes:** `API-160` (Batch method returns partial success instead of atomic all-or-nothing), `API-161` (Batch response does not guarantee input ordering), `API-162` (Batch silently overrides conflicting hoisted `parent` or `fieldMask` instead of `400`), `API-163` (Batch method targets parent resource instead of collection), `API-164` (`BatchDelete` or `BatchUpdate` uses `HTTP DELETE`/`PATCH` instead of `POST`), `API-165` (Batch method has no hard upper limit or erroneously adds pagination), `API-166` (Cross-parent `-` enabled carelessly on a parent-sharded architecture).
