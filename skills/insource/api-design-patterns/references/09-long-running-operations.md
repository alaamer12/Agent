# 09: Long-Running Operations (Chapter 10)

## 1. First-Principles Motivation (The "Why")

Synchronous HTTP calls work well when responses arrive in a few hundred milliseconds. When an operation takes seconds, minutes, or hours (provisioning infrastructure, exporting gigabytes, running ML analysis), simply "making the client wait" fails catastrophically:
- Developers think their client code hung, kill the process, add `console.log` statements, and retry blindly -- creating duplicate background work on the server because killing a local process never tells the remote server to cancel.
- Proxies, load balancers, and mobile connections drop idle sockets, making progress monitoring impossible and recovery non-resumable.
- **Solution:** Translate programming-language **Promises / Futures** into persisted, addressable API resources called **Long-Running Operations (`Operation<ResultT, MetadataT>`)**.

---

## 2. Formal Contract & Type System

```typescript
interface Operation<ResultT, MetadataT> {
  id: string;                        // Always top-level: "operations/<id>"
  done: boolean;                     // Completion flag (true on success, error, OR cancel!)
  expireTime?: Date;                 // Uniform TTL computed from completion time
  result?: ResultT | OperationError; // Present only when done === true
  metadata?: MetadataT;              // Progress, timestamps, paused flag, cleanup handles
}

interface OperationError {
  code: string;     // Machine-readable stable code (NEVER force clients to parse `message`!)
  message: string;  // Human-readable explanation
  details?: any;    // Structured machine-readable context
}

abstract class ChatRoomApi {
  @post("/{parent=chatRooms/*}/messages:analyze")
  AnalyzeMessages(req: AnalyzeMessagesRequest):
    Operation<MessageAnalysis, AnalyzeMessagesMetadata>;

  @get("/{id=operations/*}")
  GetOperation<ResultT, MetadataT>(req: GetOperationRequest):
    Operation<ResultT, MetadataT>;

  @get("/operations")
  ListOperations<ResultT, MetadataT>(req: ListOperationsRequest):
    ListOperationsResponse<ResultT, MetadataT>;

  @get("/{id=operations/*}:wait")
  WaitOperation<ResultT, MetadataT>(req: WaitOperationRequest):
    Operation<ResultT, MetadataT>;

  @post("/{id=operations/*}:cancel")
  CancelOperation<ResultT, MetadataT>(req: CancelOperationRequest):
    Operation<ResultT, MetadataT>;

  @post("/{id=operations/*}:pause")
  PauseOperation<ResultT, MetadataT>(req: PauseOperationRequest):
    Operation<ResultT, MetadataT>;

  @post("/{id=operations/*}:resume")
  ResumeOperation<ResultT, MetadataT>(req: ResumeOperationRequest):
    Operation<ResultT, MetadataT>;
}
```

### Critical Structural Decisions
1. **Why `done: boolean` (Not `complete` or Inferred from `result`)?**
   - An operation whose `ResultT` is `void`/empty has no `result` even after finishing, so checking `result !== undefined` is ambiguous.
   - Calling it `done` instead of `complete`/`succeeded` makes clear that `done: true` covers **success, failure, AND cancellation**.
2. **Centralized Top-Level Collection (`/operations/*`):**
   - NEVER scatter operations under sub-resources (`chatRooms/1/operations/2`, `users/3/operations/4`).
   - Why: **(a)** some LROs are not tied to a single resource (e.g., audio transcription), and **(b)** callers need a single `GET /operations` endpoint with filtering (including filtering on `metadata.*` such as `done = false` or `metadata.paused = true`) to recover lost handles after client crashes!
3. **No Explicit `CreateOperation`:** Operations come into existence *implicitly* as the return value of another API method (usually HTTP `202 Accepted` or `200 OK` returning the `Operation` body).

---

## 3. LRO Lifecycle State Machine

```text
                       [ Initiating Method Called ]
                                    |
                                    v
                     +-----------------------------+
                     |  RUNNING (done = false,     |
            +------->|  metadata.paused = false)   |<-------+
            |        +-----------------------------+        |
            |          |             |            |         |
       :resume         | :pause      | :cancel    | finish  |
   (blocks until       | (blocks)    | (blocks +  |         |
    resumed)           v             |  cleanup)  |         |
            |   +-------------+      |            |         |
            +---|   PAUSED    |------+            |         |
                | done=false  |   :cancel         |         |
                | paused=true |                   |         |
                +-------------+                   |         |
                                     v            v         |
                          +-------------------------------+ |
                          | TERMINAL (done = true)        | |
                          | - Succeeded: result = ResultT | |
                          | - Failed: result = OpError    | |
                          | - Canceled: result = OpError  | |
                          |   (code = "CANCELED")         | |
                          | Sets uniform expireTime       | |
                          +-------------------------------+
                                          |
                                 now >= expireTime
                                          v
                                     [ PURGED ]
```

---

## 4. Deep Edge-Case Dissection

### 4.1 Resolution: Polling vs. `GET :wait` (The SLO Isolation Rule!)
- **Polling (`GetOperation`):** Client controls cadence (fixed or exponential backoff) and can stop anytime. Trade-off: latency delay vs. wasted polling requests.
- **Waiting (`WaitOperation` via `GET /operations/*:wait`):** Server holds the connection open until `done === true` (or server deadline) and returns the resolved `Operation`.
- **CRITICAL RULE (Why `:wait` MUST NOT Be `?wait=true` on `GetOperation`):**
  1. A boolean query flag must never radically change an endpoint's execution model (instant lookup vs. long-lived blocking call).
  2. **Observability / SLO Destruction:** Mixing instant `GetOperation` (p99 SLO = 50ms) and blocking `WaitOperation` (p99 = 30s+) on the same route makes it impossible to distinguish normal waiting from an infrastructure outage!
- **Wait + Cancel Interaction (Exercise 3):** If Client A is blocked on `WaitOperation` and Client B calls `CancelOperation`, `WaitOperation` MUST unblock immediately and return the canceled `Operation` (`done: true`, `result: OperationError { code: "CANCELED", ... }`).

### 4.2 Error Handling Isolation (`T1`)
- **HTTP Error vs. Operation Error:** `GetOperation` MUST return HTTP `500`/`404`/`403` ONLY when *fetching the `Operation` record itself* failed.
- If the background work failed, `GetOperation` returns **HTTP `200 OK`** with `done: true` and `result: OperationError`. Otherwise callers could never distinguish "the background export failed with 500" from "the `GetOperation` endpoint itself crashed with 500"!
- **Machine-Readable `code` + `details`:** If `message` were omitted entirely, clients should lose zero programmatic information. Never force clients to regex-parse `message`, or fixing a typo becomes a breaking change (Ch 24).

### 4.3 Progress Monitoring (`MetadataT`)
- Do NOT blindly force a single `progressPercent` (0-100) field onto every LRO! When total work is unknown dynamically (e.g., discovering messages while scanning), percentages stall or **move backward**, infuriating users.
- Prefer domain-truthful metrics in `MetadataT` (`messagesProcessed`, `messagesCounted`, `bytesWritten`, `estimatedCompletionTime`).

### 4.4 Cancellation, Pause & Resume
- **Optional Per Operation Type:** Only implement `:cancel`, `:pause`, or `:resume` where physically meaningful (you cannot pause a rocket mid-flight!).
- **Blocking Semantics:** `:cancel`, `:pause`, and `:resume` MUST block until the state change has actually taken effect before returning the updated `Operation`.
- **Cancel Cleanup Guarantee:** `:cancel` must clean up intermediate artifacts so the system looks untouched. If cleanup is impossible (e.g., partial external files), `metadata` MUST list references to those artifacts so the user can clean them up manually.
- **Pause Schema Rule:** Never add `paused: boolean` to the base `Operation` interface (not all LROs are pausable). Instead, **any pausable LRO MUST include `paused: boolean` in its `MetadataT`**.

### 4.5 Persistence & Uniform Expiration
- Keep LROs forever if volume is low. At high scale (millions/day), expire them on a **rolling window computed from completion time (NOT creation time)** exposed in `expireTime` (e.g., 30 days post-completion).
- **Uniform Policy Rule:** Every operation type in the API MUST share the **same** expiration window. Varying TTLs by operation type makes operations vanish unpredictably. (If a job's output needs longer retention than LROs, use `Execution` resources in Ch 11!)

---

## 5. Cross-Chapter Contracts

- **Ch 10 -> Ch 11 (Rerunnable Jobs):** `RunJob` returns an LRO whose `ResultT` is often a persistent `Execution` resource (solving LRO expiration).
- **Ch 10 -> Ch 20 (Anonymous Writes):** `:write` NEVER returns an LRO.
- **Ch 10 -> Ch 22 (Filtering):** `ListOperations` MUST support filtering on `metadata.*` fields (`done = false`, `metadata.paused = true`).
- **Ch 10 -> Ch 23 (Import/Export):** `:import` and `:export` return LROs reporting progress in `MetadataT` and validation failures in `result`.

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** Generic `Operation<ResultT, MetadataT>` at top-level `/operations/*`, `done` boolean, separate `GET :wait`, errors embedded in `200 OK` `OperationError`, optional `:cancel`/`:pause`/`:resume`, uniform completion-based `expireTime`.
- **2026 Bridge:** Aligns with **Google AIP-151** (`google.longrunning.Operation` + `WaitOperation` timeout parameter). For HTTP REST, always return **`202 Accepted`** with `Location: /operations/{id}` on the initiating call, and consider adding a bounded server-side timeout on `:wait` (returning the in-progress `Operation` with `done: false` before gateway timeouts trigger `504`).
- **Audit Codes:** `API-080` (Slow >2s API call blocks synchronously instead of returning LRO), `API-081` (LROs scattered under nested resource paths instead of top-level `/operations`), `API-082` (`GetOperation` accepts `?wait=true` flag instead of dedicated `:wait` method), `API-083` (`GetOperation` returns HTTP 5xx for background job failure instead of `200 OK` + `OperationError`), `API-084` (`OperationError` lacks machine-readable `code`/`details`), `API-085` (LRO expiration varies by operation type or starts at creation instead of completion), `API-086` (`paused` field forced onto base `Operation` instead of `MetadataT`).
