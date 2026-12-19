# 10: Rerunnable Jobs (Chapter 11)

## 1. First-Principles Motivation (The "Why")

Custom methods returning LROs (Ch 10) solve one-off asynchronous execution, but break down in three production scenarios when work must run **repeatedly**:

1. **Configuration Sprawl:** Passing 15 complex backup/export/analysis parameters on every invocation forces teams to track configs on laptops/scripts instead of managing them in the API.
2. **Conflated Permissions (Dev vs. Ops Separation):** With `POST /chatRooms/1:backup { destination, compression, encryptionKey }`, anyone granted permission to *trigger* a backup can also *alter* the encryption key or redirect data to an unauthorized bucket! Checking parameter-level ACLs inside a single method is brittle and complex.
3. **Server-Side Scheduling:** Running `crontab` on a client box introduces an external single point of failure. Scheduling inside the API is dramatically simpler when the scheduler merely invokes a **zero-parameter** `:run` method on a preconfigured resource.

---

## 2. Formal Contract: Job Resource + Parameterless `:run` + Execution Resource

Split the on-demand custom method cleanly into **three artifacts**:

```typescript
// 1. Persisted configuration resource (standard CRUD - instantaneous & synchronous!)
interface AnalyzeChatRoomJob {
  id: string;
  chatRoom: string;          // Renamed from on-demand request's `id`!
  destination: string;
  compressionFormat: string;
}

// 2. Immutable read-only result resource (when output is ephemeral / needs independent retention)
interface AnalyzeChatRoomJobExecution {
  id: string;                // Child of Job: "analyzeChatRoomJobs/*/executions/*"
  job: AnalyzeChatRoomJob;   // Embedded point-in-time SNAPSHOT of Job config used for this run!
  sentenceComplexity: number;
  sentiment: number;
  abuseScore: number;
}

abstract class ChatRoomApi {
  // Job CRUD (synchronous; Update may be omitted if Jobs are immutable)
  @post("/analyzeChatRoomJobs")
  CreateAnalyzeChatRoomJob(req: CreateAnalyzeChatRoomJobRequest): AnalyzeChatRoomJob;

  @get("/analyzeChatRoomJobs")
  ListAnalyzeChatRoomJobs(req: ListAnalyzeChatRoomJobsRequest): ListAnalyzeChatRoomJobsResponse;

  @get("/{id=analyzeChatRoomJobs/*}")
  GetAnalyzeChatRoomJob(req: GetAnalyzeChatRoomJobRequest): AnalyzeChatRoomJob;

  @patch("/{resource.id=analyzeChatRoomJobs/*}")
  UpdateAnalyzeChatRoomJob(req: UpdateAnalyzeChatRoomJobRequest): AnalyzeChatRoomJob;

  @delete("/{id=analyzeChatRoomJobs/*}")
  DeleteAnalyzeChatRoomJob(req: DeleteAnalyzeChatRoomJobRequest): void;

  // 3. Parameterless custom :run method -> returns LRO resolving to Execution (or response)
  @post("/{id=analyzeChatRoomJobs/*}:run")
  RunAnalyzeChatRoomJob(req: RunAnalyzeChatRoomJobRequest):
    Operation<AnalyzeChatRoomJobExecution, RunAnalyzeChatRoomJobMetadata>;

  // Execution standard methods: Get, List, optional Delete ONLY (NEVER Create or Update!)
  @get("/{parent=analyzeChatRoomJobs/*}/executions")
  ListAnalyzeChatRoomJobExecutions(req: ListAnalyzeChatRoomJobExecutionsRequest):
    ListAnalyzeChatRoomJobExecutionsResponse;

  @get("/{id=analyzeChatRoomJobs/*/executions/*}")
  GetAnalyzeChatRoomJobExecution(req: GetAnalyzeChatRoomJobExecutionRequest):
    AnalyzeChatRoomJobExecution;
}

interface RunAnalyzeChatRoomJobRequest {
  id: string; // STRICTLY ONLY the Job ID -- ZERO runtime config overrides!
}
```

---

## 3. Execution Lifecycle & Sequence Flow

```text
Admin (Config Role)     Ops / Scheduler (Run Role)     API Server              LRO / Execution Store
       |                            |                       |                            |
       |-- POST /analyzeJobs ------>|                       |                            |
       |<-- 200 Job { id: "j1" } ---|                       |                            |
       |                            |                       |                            |
       |                            |-- POST /analyzeJobs/j1:run -->|                    |
       |                            |                       |-- CreateOperation() ------>|
       |                            |<-- 202 Operation { done: false } ------------------|
       |                            |                       |  (background work runs)    |
       |                            |                       |-- CreateExecution(snap) -->|
       |                            |                       |-- UpdateOp(done=true,      |
       |                            |                       |      result=Execution) --->|
       |                            |-- GET /operations/op1 ------->|                    |
       |                            |<-- 200 Op { done: true, result: Execution } -------|
       |                            |                       |                            |
       |                            | (35 days later: op1 expired, Execution still lives!)
       |                            |-- GET /analyzeJobs/j1/executions ----------------->|
       |                            |<-- 200 { results: [Execution] } -------------------|
```

---

## 4. Deep Edge-Case Dissection & Exercise Traps (Ch 11.5)

1. **Zero Runtime Overrides on `:run` (`T1`):** `Run<Job>Request` MUST accept ONLY `id: string`. Allowing runtime overrides re-merges configuration and execution permissions, defeating the entire security boundary!
2. **Synchronous Job CRUD vs. Asynchronous `:run`:** Creating/updating a `Job` only persists configuration, so its standard CRUD methods MUST be fast and synchronous (never returning LROs). Only `:run` returns an LRO.
3. **Immutable Jobs:** If updating a `Job` while it is running creates concurrency confusion, omit `Update<Job>` (return `405`) so users delete and recreate jobs instead.
4. **Why `Execution` Resources Exist (The LRO Persistence Gap):**
   - LROs (Ch 10) follow a uniform API-wide expiration policy (e.g., 30 days).
   - If a job mutates existing resources, exports to S3, or **creates a real domain resource** (Ch 11 Exercise 2), the output already persists independently -- return that created resource or output location as `ResultT` directly (no `Execution` wrapper needed!).
   - If a job produces **ephemeral computed output** (e.g., sentiment scores) that needs permanent retention beyond 30 days, DO NOT create special-case non-expiring LROs (violates Ch 10's uniform TTL rule). Instead, materialize a child **`Execution` sub-resource** under the `Job`!
5. **Embedded `Job` Snapshot Inside `Execution`:** Because the parent `Job` can be updated *after* an execution ran, each `Execution` MUST inline a point-in-time snapshot (`job: AnalyzeChatRoomJob`) so auditors know the exact configuration that produced that result. (This is one of the rare valid cases for inlining data -- an immutable historical snapshot!)
6. **Why `Execution` Bans `Create` and `Update` (Exercise 3):** Executions are historical audit records generated solely by the system upon `:run`; letting clients manually call `CreateExecution` or `UpdateExecution` would fabricate fake run history. Support `Get`, `List`, and optionally `Delete`.
7. **Hierarchy Placement:** Unlike top-level `/operations/*`, `Execution` resources belong **under their parent Job** (`/analyzeChatRoomJobs/*/executions/*`) because every execution is strictly scoped to one job type and the primary query is "list executions for Job X."

---

## 5. Trade-Offs & Anti-Use Cases

- **Increased Ceremony for One-Off Actions:** If an action is rarely repeated and needs no split permissions or scheduling, stick to a single on-demand custom method returning an LRO (Ch 10).
- **Alternative:** Parameter-aware ABAC/IAM policies on a single custom method offer finer control without adding a Job resource, at the cost of much higher IAM complexity.

---

## 6. Cross-Chapter Contracts

- **Ch 11 -> Ch 4 (Inlining Exception):** `Execution.job` is a legitimate immutable snapshot inline, unlike mutable shared entities.
- **Ch 11 -> Ch 7 (Standard Methods):** Omitting `Create`/`Update` on `Execution` must return `405 Method Not Allowed`.
- **Ch 11 -> Ch 10 (LROs):** Preserves uniform LRO expiration by offloading durable outputs to `Execution`.

---

## 7. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** `Job` resource with sync CRUD, zero-parameter `POST :run` returning `Operation<Execution, Metadata>`, child read-only `Execution` sub-resources storing a snapshot of `Job` config.
- **2026 Bridge:** Directly mirrors Cloud Run Jobs / Kubernetes `CronJob` -> `Job` patterns. Attach optional `schedule` (cron + IANA timezone) as a field on the `Job` resource when server-managed scheduling is needed, and protect `:run` with `requestId` deduplication (Ch 26).
- **Audit Codes:** `API-090` (Job `:run` accepts config override parameters breaking Dev/Ops IAM separation), `API-091` (`Execution` exposes `Create` or `Update` allowing forged history), `API-092` (`Execution` references mutable `jobId` without snapshotting config used), `API-093` (LRO retention selectively stretched for one job type instead of using `Execution` resources), `API-094` (Job CRUD methods unnecessarily return LROs).
