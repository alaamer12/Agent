# 26: Request Validation (Chapter 27)

## 1. First-Principles Motivation (The "Why")

Even well-documented APIs are tricky to call right on the first try: IAM permissions, cross-field constraints, referential checks, quota limits, and query syntax all chain together. With read-only methods, developers just send a request and see what happens. With **destructive, irreversible, or financially expensive** methods (`DeleteAllDataAndExplode()`, launching a paid compute cluster, running a $500 BigQuery SQL scan), experimenting against production is unacceptable. **Request Validation (`validateOnly: boolean`)** gives consumers a safe, side-effect-free "dry-run" preview using the exact same endpoint and request payload.

---

## 2. Formal Contract

```typescript
abstract class ChatRoomApi {
  @post("/chatRooms")
  CreateChatRoom(req: CreateChatRoomRequest): ChatRoom;
}

interface CreateChatRoomRequest {
  resource: ChatRoom;
  validateOnly?: boolean; // DEFAULT = false (execute normally unless explicitly set true!)
}
```

### Core Behavioral Invariants (`T1` / `T2`)
1. **Zero Side Effects & 100% Safe/Idempotent (`T1`):** When `validateOnly: true`, the request MUST behave like executing inside a database transaction that is **automatically rolled back and never committed** -- zero DB writes, zero billing charges, zero external side effects, freely repeatable.
2. **Maximum Fidelity Validation:** Run **every possible check** that a live call runs -- authentication, IAM/ACL authorization (`403`), schema/parameter bounds (`400`), SQL/filter syntax parsing (`400`), uniqueness conflicts (`409`), referential existence (`404`), and quota checks. If the live request would throw an error, the validation request MUST return that **exact same error**.
3. **Plausible Preview Response on Success:** Populate every response field that can be computed cleanly. Fields that cannot exist without committing (e.g., server-generated `id`) may be left blank or filled with a clearly non-persisted plausible placeholder.
4. **Why a Flag Instead of a Separate `:validate` Method (Exercise 1):** Keeping `validateOnly` on the real request guarantees **100% schema parity** (zero risk of `ValidateCreateChatRoomRequest` drifting out of sync with `CreateChatRoomRequest`) and tests the exact same route, middleware, and IAM endpoint binding!
5. **Default MUST Be `false` (Exercise 4):** Defaulting `validateOnly` to `true` cripples every normal API call into a no-op unless callers remember to pass a flag. *(The sole deliberate inversion is Ch 19 `Purge`, which uses `force: false` because mass criteria deletion is catastrophically destructive.)*

---

## 3. Deep Edge-Case Dissection & Exercise Traps (Ch 27.5)

### 3.1 Read-Only Methods That Cost Money (Exercise 3)
`validateOnly: true` is NOT limited to mutating writes! Consider a **read-only analytics/data-warehouse query API** where executing a SQL scan costs real money based on terabytes scanned. Supporting `validateOnly: true` lets users verify SQL syntax, column permissions, and estimated bytes billed for **$0** before paying to execute!

### 3.2 External Dependencies (Exercise 2 - Strict Safety Over Completeness!)
What if a live call sends an email via an external SMTP provider or calls a third-party service that does **NOT** support `validateOnly`?
- **If the downstream service supports `validateOnly`:** Forward `validateOnly: true` to get full end-to-end validation!
- **If the downstream service does NOT support `validateOnly`:** **SKIP the external call completely!** Never send a "test email" or trigger a real external mutation just to validate. Instead, perform best-effort local validation (e.g., verify valid email syntax with `@`, check credential presence) and stick rigidly to the zero-side-effect guarantee. *(For read-only safe external lookups that have zero side effects/cost, calling them to verify existence is acceptable.)*

### 3.3 Nondeterministic / Random / Stateful Side Effects (The Lottery Problem)
What if an endpoint has random or stateful outcomes (e.g., a chat-room lottery or "every 100th caller wins a prize")?
- **Goal of `validateOnly`:** **(1)** Catch every possible error, and **(2)** return a **plausible, representative** response (not necessarily the exact future live outcome). Returning either a plausible winning or losing result (without advancing the live 100th-caller counter!) satisfies the contract.

---

## 4. Trade-Offs & Anti-Use Cases

- **Selective Adoption Allowed:** Unlike partial retrieval (`FieldMask`, Ch 8), `validateOnly` does **NOT** need to exist on every method. Apply it wherever calls are destructive, irreversible, complex, or monetarily/computationally expensive (e.g., `Create`, `Delete`, `Batch*`, paid queries, `:import`).
- **Maintenance Caution:** Keep validation code paths **shared** with the live execution path (not copy-pasted into a separate `if (validateOnly)` branch!), otherwise validation and live execution will silently diverge!

---

## 5. Cross-Chapter Contracts

- **Ch 27 -> Ch 19 (`Purge`):** `Purge` is the single intentional inversion (`force: false` instead of `validateOnly: false`).
- **Ch 27 -> Ch 26 (`Request Dedup`):** A `validateOnly: true` request MUST NEVER consume or poison a `requestId` in the deduplication cache (otherwise running a dry-run with `requestId: "abc"` followed by the live call would return a fake dry-run response!).

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** Optional `validateOnly?: boolean` (default `false`) on mutating or costly methods; zero side effects; identical error codes to live execution; skip non-validatable external side effects; return plausible preview response.
- **2026 Bridge:** Matches **Google AIP-163** (`validate_only`). In HTTP `GET` or `DELETE` methods (which have no JSON body), pass `?validateOnly=true` as a query parameter. Always ensure dry-run requests bypass billing meters, audit-mutation triggers, webhooks, and `Idempotency-Key` write caches.
- **Audit Codes:** `API-250` (`validateOnly: true` request mutates DB state, sends emails/webhooks, or bills caller), `API-251` (`validateOnly` implemented via duplicated validation branch that diverges from live checks), `API-252` (`validateOnly: true` poisons `requestId` deduplication cache), `API-253` (Standard method sets `validateOnly` default to `true` crippling normal usage), `API-254` (Destructive or costly query API offers no dry-run validation capability).
