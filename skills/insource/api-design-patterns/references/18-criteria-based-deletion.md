# 18: Criteria-Based Deletion / Purge (Chapter 19)

## 1. First-Principles Motivation (The "Why")

`BatchDelete` (Ch 18) requires knowing every target `id` upfront. Attempting to delete "all archived chat rooms" by chaining `ListChatRooms(filter: "archived = true")` -> `BatchDeleteChatRooms(ids)` fails in two ways:
1. **Multi-Request Overhead:** Listing requires paginating through potentially hundreds of pages before collecting all IDs.
2. **Non-Atomic TOCTOU Race Condition:** Between listing page 1 and executing `BatchDelete`, a room may have been **unarchived** -- causing `BatchDelete` to destroy live, active data!

Yet exposing a single criteria-based `:purge` endpoint is like **"handing a bazooka to API users"**: a single misplaced variable or typo can wipe an entire collection instantly. Therefore, this pattern wraps `:purge` in **mandatory inverted safety guardrails**.

---

## 2. Formal Contract

```typescript
abstract class ChatRoomApi {
  @post("/{parent=chatRooms/*}/messages:purge")
  PurgeMessages(req: PurgeMessagesRequest): PurgeMessagesResponse;
  // Note: May return Operation<PurgeMessagesResponse, PurgeMessagesMetadata> if large!
}

interface PurgeMessagesRequest {
  parent: string;
  filter: string;   // Identical syntax & semantics to standard List filter (Ch 22)
  force?: boolean;  // DEFAULT = false (PREVIEW / VALIDATION ONLY!)
}

interface PurgeMessagesResponse {
  purgeCount: number;     // Exact count when force=true; realistic estimate (NEVER underestimate!) when force=false
  purgeSample?: string[]; // Sample of matching resource IDs (populated when force=false; omitted when force=true)
}
```

---

## 3. Two-Step Safe Execution Sequence

```text
Client                                                    API Server
  |                                                           |
  |-- POST /chatRooms/1/messages:purge                        |
  |   { filter: "archived = true" }  (force omitted -> false) |
  |                                                           |
  |<-- 200 PurgeMessagesResponse                              |
  |    { purgeCount: 100,                                     |
  |      purgeSample: ["chatRooms/1/messages/2", ...] }       |
  |                                                           |
  |  (Client / human spot-checks count + sample IDs via BatchGet)
  |                                                           |
  |-- POST /chatRooms/1/messages:purge                        |
  |   { filter: "archived = true", force: true }              |
  |                                                           |
  |<-- 200 PurgeMessagesResponse                              |
  |    { purgeCount: 100 }                                    |
```

---

## 4. Deep Edge-Case Dissection & Exercise Traps (Ch 19.5)

### 4.1 The Empty-Filter Typo Hazard (Why `force` MUST Default to `false`!)
Because `:purge`'s `filter` MUST stay 100% consistent with standard `List`'s `filter` (Ch 22), **an empty or `undefined` filter matches ALL resources**! Consider a one-letter JS/TS typo:

```typescript
PurgeMessages({ parent: "chatRooms/1", filter: fliter, force: true }); // `fliter` is undefined -> WIPES EVERYTHING!
```

- **Why We Invert Ch 27 (`validateOnly`) Here (`T1`):** For normal methods, `validateOnly` defaults to `false` (execute by default). For `:purge`, forgetting a flag MUST be safe, NOT catastrophic! Naming the boolean **`force`** ensures the zero-value default (`false`) is **preview-only**, deleting zero records until the caller explicitly passes `force: true`.

### 4.2 `purgeCount` Rules (NEVER Underestimate!)
- When `force: true`: `purgeCount` MUST be the **exact count** of deleted resources.
- When `force: false` (preview): Computing an exact count over millions of rows may be expensive, so a reasonable estimate is allowed -- **HOWEVER, underestimates are strictly dangerous and must be avoided!** Reporting an estimate of `100` when `1,000` resources actually match lulls the user into setting `force: true` and destroying 10x more data than expected. Err on accurate or slight-overestimate bounds.

### 4.3 `purgeSample` Rules (~100 Sample IDs)
- Even an exact count (`50` of `100` items) cannot detect an inverted boolean filter (`archived = false` instead of `archived = true` when 50 are archived and 50 are active!).
- `purgeSample` returns a subset of matching **resource IDs** so clients/UIs can spot-check items (e.g., via `BatchGet`) before committing.
- **Recommended Size:** Exact full match list for small datasets; **at least ~100 IDs** for large datasets so anomalies stand out. Empty/omitted when `force: true`.

### 4.4 Consistency Reality Between Preview and Execution
- There is **NO guarantee** that the exact set of resources previewed during `force: false` equals the set deleted seconds later during `force: true` on a live concurrent dataset.
- Attempting to fail `:purge` whenever underlying rows change makes `:purge` unusable under concurrency; attempting to delete a historical snapshot is already served by `List` + `BatchDelete`. Accept and document eventual/live-state evaluation.

### 4.5 Soft Deletion Interaction (Exercise 4)
Just like `BatchDelete` (Ch 25.3.7), if a resource supports **Soft Deletion**, should `Purge` soft-delete or permanently expunge?
- **Recommended Default:** `Purge` should **soft-delete** (inheriting `Delete` semantics and preserving the safety net against accidental mass wipe!), or explicitly document and separate `Expunge` behavior if permanent regulatory erasure is required.

---

## 5. Trade-Offs & Anti-Use Cases

- **Default Stance: DO NOT IMPLEMENT `:purge` UNLESS STRICTLY REQUIRED!** Even with `force: false`, `purgeCount`, and `purgeSample`, criteria-based mass deletion remains the highest blast-radius method in an API. Prefer standard `Delete`, `BatchDelete`, or retention TTL policies (`expireTime`) whenever possible.

---

## 6. Cross-Chapter Contracts

- **Ch 19 -> Ch 22 (Filtering):** Shares exact filter syntax AND is the strongest reason Ch 22 enforces **strict error surfacing** on typos/type mismatches (never silently turning an invalid filter into match-all or match-none!).
- **Ch 19 -> Ch 27 (Request Validation):** Deliberate default inversion (`force: false` vs. `validateOnly: false`).

---

## 7. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** `POST /{parent}/collection:purge`, `force?: boolean` defaulting to `false` (preview-only), returning `purgeCount` (never underestimated) + `purgeSample` (~100 IDs) in preview, exact `purgeCount` when `force: true`.
- **2026 Bridge:** Mirrors **Google AIP-165** (`Purge`). For production defense-in-depth, **require a non-empty `filter` string** (AIP-165 mandates rejecting blank `filter` with `400` and requiring an explicit `"*"` or `"true"` sentinel to delete everything -- an excellent `T2` hardening upgrade on top of the book!). Also return an LRO when `force: true` can affect thousands of rows.
- **Audit Codes:** `API-170` (Criteria-based delete executes immediately by default without `force: true` safety gate), `API-171` (`Purge` preview omits `purgeSample` IDs or systematically underestimates `purgeCount`), `API-172` (`Purge` accepts loose/lenient filter parsing that silently swallows typos), `API-173` (`Purge` exposed unnecessarily where retention TTL or `BatchDelete` suffices).
