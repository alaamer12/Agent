# 25: Request Deduplication (Chapter 26)

## 1. First-Principles Motivation (The "Why")

Networks are fundamentally unreliable (especially mobile/wireless). When a client sends a **non-idempotent** request (e.g., `CreateChatRoom`, `ChargeCard`, `LaunchMissile`) and receives **no response**, there are two indistinguishable possibilities:
1. **Request Lost:** Never reached the server -> safe to retry.
2. **Response Lost:** Server received, executed, and committed the mutation, but the response dropped in transit -> blind retry **executes the work twice** (double-charges, duplicate resources)!

Because the client can NEVER tell Case 1 from Case 2, the server MUST provide an explicit **once-and-only-once deduplication mechanism** that also returns the original response (e.g., the newly minted resource `id`), not just a useless "already processed" error.

---

## 2. Formal Contract & Processing State Machine

```typescript
abstract class ChatRoomApi {
  @post("/chatRooms")
  CreateChatRoom(req: CreateChatRoomRequest): ChatRoom;
}

interface CreateChatRoomRequest {
  resource: ChatRoom;
  requestId?: string; // Client-generated CSPRNG ID obeying Ch 6 format rules!
}
```

### Server Deduplication State Machine & Algorithm

```text
Incoming Request (req)
   |
   +--> [requestId omitted/empty] ---> Execute normally (NO caching, NO dedup!)
   |
   +--> [requestId invalid format] --> Reject 400 Bad Request (e.g., "1", "abcd")
   |
   +--> [requestId valid format]
           |
           v
     Compute hash = SHA-256(canonical_request)
     Lookup cache.get(requestId)
           |
           +--> [CACHE MISS]
           |       Execute operation -> response
           |       cache.set(requestId, { response, hash }, ttl = 5m)
           |       Return response
           |
           +--> [CACHE HIT: IN_PROGRESS (2026 concurrency guard)]
           |       Return 409 Conflict (concurrent in-flight duplicate!)
           |
           +--> [CACHE HIT: COMPLETED]
                   |
                   +--> [hash === cached.hash]
                   |       Refresh sliding TTL (5m)
                   |       Return cached.response (DELIBERATELY STALE!)
                   |
                   +--> [hash !== cached.hash]  (ID collision or client bug!)
                           Return 409 Conflict
```

```typescript
function UpdateChatRoom(req: UpdateChatRoomRequest): ChatRoom {
  if (req.requestId === undefined) {
    return ChatRoom.update(req);
  }
  if (!isValidRequestIdFormat(req.requestId)) {
    throw new HttpError(400, "INVALID_REQUEST_ID");
  }
  const hash = crypto.createHash("sha256")
    .update(canonicalSerialize(req))
    .digest("hex");

  const cached = cache.get(req.requestId);
  if (!cached) {
    const response = ChatRoom.update(req);
    cache.set(req.requestId, { response, hash }, { ttlSeconds: 300 });
    return response;
  }
  if (cached.hash === hash) {
    cache.touch(req.requestId, 300); // Sliding expiration on retry hit!
    return cached.response;
  }
  throw new HttpError(409, "REQUEST_ID_COLLISION");
}
```

---

## 3. Deep Edge-Case Dissection & Exercise Traps (Ch 26.5)

### 3.1 Request Identifier Format & Opt-In Semantics
- Because the **client** must generate `requestId` before sending, enforce strict format/entropy validation (Ch 6 rules, e.g., UUIDv4 or Crockford Base32) and reject weak IDs (`"1"`, `"abcd"`) with **`400 Bad Request`**.
- **Blank/Omitted `requestId`:** Proceed normally with zero deduplication/caching (opt-in by default, though financial/high-risk APIs may make `requestId` **required**).

### 3.2 BAN on Derived Request-Body Hashes (Exercise 1)
Why NOT skip `requestId` and just hash the request body automatically to detect duplicates?
1. **Legitimate Identical Requests Exist:** A user may intentionally send two identical `$10` transfers or create two identical widgets back-to-back. Implicit hashing has the defaults backward and forces ugly dummy-header workarounds to opt out!
2. **Degrades Into a Confusing Rate Limiter:** Since cache entries eventually expire, implicit body hashing only blocks identical calls within a sliding window rather than expressing true retry intent.
- Deduplication MUST be an **explicit client declaration** via `requestId`.

### 3.3 Cache the Full Response -- Do NOT Try to Be Clever!
Even for huge `BatchCreate` responses, **cache the complete serialized response** in memory/Redis/DB. Trying to save RAM by reconstructing responses later adds huge engineering complexity and bugs; cloud RAM is far cheaper than senior engineer debugging hours.

### 3.4 Deliberate Staleness (`T1` Consistency Insight - Exercise 2)
Suppose Client A sends `UpdateChatRoom({ requestId: "1111", title: "A" })`, the response drops, Client B updates `title` to `"B"`, and Client A retries with `requestId: "1111"`.
- **The server MUST return the cached response showing `title: "A"`, NOT the current live state `title: "B"`!**
- **Why:** The contract of deduplication is to hand Client A the *exact response they would have received if the network hadn't dropped*. Updating or invalidating the dedup cache whenever underlying data mutates breaks predictability and confuses callers.

### 3.5 Request ID Collisions (`SHA-256` Fingerprint Check - Exercise 4)
Because clients generate `requestId`s poorly, User A and User B (or two buggy calls from User A) can reuse `"1111"` across `UpdateChatRoom` and `CreateUser`! Without payload verification, `CreateUser` would return a cached `ChatRoom` object!
- **Mandatory Defense (`T1`):** Always scope the cache key by `(authenticated_caller / tenant, endpoint, requestId)` AND store a **SHA-256 fingerprint of the request payload**; if `hash !== cached.hash`, reject immediately with **`409 Conflict`**.

### 3.6 Cache Expiration (Sliding 5-Minute TTL) & Cache Outage (Exercise 3)
- **Sliding TTL:** Start with **5 minutes** (retries typically happen within seconds), and **reset the TTL timer on every cache hit** so multi-attempt retry loops stay protected. Tune up (e.g., 24h for payments) based on traffic and memory.
- **If the Dedup Cache Goes Down (Exercise 3):** For critical mutations (payments, orders), **fail closed (`503 Service Unavailable`)** rather than silently executing unprotected duplicate writes! Store dedup records in the **same ACID database transaction** as the resource mutation (transactional outbox / idempotency table) whenever zero-duplicate guarantees are non-negotiable.

---

## 4. Trade-Offs & Anti-Use Cases

- **Not Needed on Naturally Idempotent Methods:** Skip `requestId` on `Get` and `List` (already safe to retry). Apply selectively to `Create`, `Delete` (imperative!), `BatchCreate`, `BatchDelete`, `:copy`, `:write`, `:run`, and money/action custom methods.

---

## 5. Cross-Chapter Contracts

- **Ch 26 -> Ch 7 (`Delete`):** Solves lost-response retries on imperative non-idempotent `Delete` without lying with `200 OK`.
- **Ch 26 -> Ch 20 (`Anonymous Writes`) & Ch 23 (`Import`):** Powers exactly-once `:write` ingestion and `importRequestId` retry-safe imports.
- **Ch 26 -> Ch 29 (`Request Retrial`):** Unlocks safe client retries on `"Maybe Retriable"` `500`/`502`/`504` responses!

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** Optional (or required for critical ops) client-generated `requestId` validated to Ch 6 standards, full response caching (deliberately stale on retry), SHA-256 request fingerprint check (`409` on collision), sliding 5m TTL, never derive ID from body hash.
- **2026 Bridge:** Aligns with **Google AIP-155** (`request_id`) and the **IETF `Idempotency-Key` HTTP Header (`draft-ietf-httpapi-idempotency-key-header-09`)**. Whether you transport the key in body (`requestId`) or header (`Idempotency-Key`) is a **`T3`** contract choice; in 2026 REST/HTTP APIs, **`Idempotency-Key` header** (with `422`/`409` on payload fingerprint mismatch and `409 Conflict` while the first identical request is still in-flight!) is the industry gold standard (Stripe, Adyen, PayPal).
- **Audit Codes:** `API-240` (Non-idempotent mutating endpoint lacks `requestId` / `Idempotency-Key` support), `API-241` (Server derives dedup key by hashing request body instead of explicit client ID), `API-242` (Dedup cache returns cached response without verifying request payload fingerprint + caller scope), `API-243` (Dedup cache rejects weak/malformed `requestId`s silently or skips format validation), `API-244` (Dedup cache invalidates/refreshes cached response from live DB instead of returning original response), `API-245` (Concurrent in-flight duplicate requests race and execute twice instead of locking/`409`), `API-246` (Critical payment/order dedup fails open silently if Redis cache disconnects).
