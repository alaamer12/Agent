# Reference 07: Messaging (EIP), Cloud, API & Resilience Patterns

Distributed systems suffer network partitions, packet duplication, clock skew, tail latency spikes, and partial failures. These patterns bound blast radius, guarantee reliable messaging without distributed locks, and enable safe zero-downtime evolution.

## Table of Contents
1. [Transient Fault Resilience: Timeout/Deadline, Retry Budget, Hedged Requests, Circuit Breaker & Bulkhead](#1-transient-fault-resilience)
2. [Traffic Control & Observability: Rate Limiter, Load Shedding & Health Probes](#2-traffic-control--observability)
3. [Distributed Caching (4 Strategies + Singleflight Stampede Defense)](#3-distributed-caching)
4. [Enterprise Integration Patterns (EIP — Hohpe & Woolf)](#4-enterprise-integration-patterns-eip)
5. [Reliable Distributed Workflows: Transactional Outbox, Inbox & Saga](#5-reliable-distributed-workflows)
6. [Legacy Migration & Progressive Delivery (Strangler Fig, Branch by Abstraction, Blue-Green, Canary, Feature Flags, Dark Launch)](#6-legacy-migration--progressive-delivery)
7. [API & Edge Topology Patterns (Cursor Pagination, Async 202 Request-Reply, Sidecar, Ambassador, Gateway, BFF)](#7-api--edge-topology-patterns)

---

## 1. Transient Fault Resilience

Compose resilience layers in strict **outer-to-inner order**:
`Overall Request Deadline -> Retry (w/ Retry Budget) -> Circuit Breaker -> Bulkhead -> Per-Attempt Timeout -> Remote Call`

* **Timeout & Deadline Propagation:** Never invoke a network call without connect + read timeouts. Propagate remaining request deadlines (e.g., gRPC `Deadline`) across hops so downstream services immediately abort work whose caller already timed out.
* **Retry with Exponential Backoff, Full Jitter & Retry Budgets:**
  * Retry **only transient** faults (timeouts, resets, HTTP `429`/`503`)—never permanent `4xx` errors (`400`/`401`/`403`/`404`/`422`).
  * Use **Full Jitter** (`sleep = rand(0, min(cap, base * 2^attempt))`) to prevent synchronized **Thundering Herd** retry storms.
  * **Idempotency Key Mandate:** Never retry non-idempotent writes (payments, orders) without a client-supplied `Idempotency-Key` deduplicated server-side.
  * **Retry Budget (Anti-Retry-Amplification):** Across a 3-hop chain (`A -> B -> C`), 3 retries per hop multiply load by $3^3 = 27\times$ during an outage! Cap retries globally (e.g., retries may not exceed 10% of normal request volume) and retry only at one designated layer.
* **Hedged / Backup Requests (Google "Tail at Scale"):** For idempotent read-heavy services with spiky P99 tail latency, if request #1 has not returned after the P95 latency threshold (e.g., 15 ms), fire a duplicate hedged request to another replica and cancel the slower one as soon as either responds—slashing P99 latency at ~5% extra load.
* **Circuit Breaker (3-State Monitor):** `CLOSED` -> (failure rate exceeds threshold) -> `OPEN` (fail fast immediately + serve fallback) -> (cooldown expires) -> `HALF-OPEN` (allow limited probes; succeed -> `CLOSED`, fail -> `OPEN`).
* **Bulkhead (Fault Isolation):** Isolate concurrency per downstream dependency or tenant using a **Semaphore Bulkhead** (lightweight max in-flight counter) or **Thread/Process Pool Bulkhead** so one slow dependency never starves critical paths.

---

## 2. Traffic Control & Observability

* **Rate Limiting Algorithms:**
  * *Token Bucket:* Refills at steady rate up to burst capacity—permits controlled short bursts.
  * *Leaky Bucket:* Fixed FIFO queue draining at constant smoothed rate—protects fragile downstream APIs.
  * *Sliding Window Counter / Log:* Eliminates fixed-window boundary burst spikes (2x limit across `:59` and `:00`).
* **Adaptive Load Shedding:** Under extreme overload, drop lowest-priority or oldest-in-queue requests proactively (LIFO / CoDel) before latency spirals and goodput collapses to zero.
* **Health Endpoint Monitoring (Kubernetes / Load Balancers):** Strictly separate **Liveness** (`/healthz` — is the process deadlocked? **Never** check downstream DBs here or a DB blip kills every pod!), **Readiness** (`/readyz` — can this pod accept traffic right now?), and **Startup** probes.

---

## 3. Distributed Caching

| Strategy | Read Path | Write Path | Trade-Off |
| :--- | :--- | :--- | :--- |
| **Cache-Aside (Lazy)** | Check cache -> miss -> read DB -> populate cache | Write DB -> invalidate/update cache | Most resilient to cache outage; cold misses + invalidation races |
| **Read-Through** | Cache provider loads from DB on miss | Write DB + invalidate | Cleaner app code; couples cache to DB loader |
| **Write-Through** | Reads hit warm cache | Write cache -> sync write DB | Strong consistency; higher write latency + caches cold data |
| **Write-Behind (Back)** | Reads hit warm cache | Write cache -> async batch flush to DB | Massive write throughput; **data-loss risk** if cache node crashes |

* **Cache Stampede ("Dogpile") Prevention:** Protect hot expiring keys with **Request Coalescing (`singleflight`)** (only 1 thread queries DB while 499 waiters share its result), **Stale-While-Revalidate**, or probabilistic early refresh.

---

## 4. Enterprise Integration Patterns (EIP — Hohpe & Woolf)

Canonical patterns for asynchronous messaging systems (Kafka, RabbitMQ, SQS, NATS):

| EIP Pattern | Problem Solved | Mechanics |
| :--- | :--- | :--- |
| **Content-Based Router** | Route messages dynamically without coupling producer to consumers | Inspects message header/body (`region == "EU"`) and forwards to matching channel |
| **Recipient List** | Broadcast one message to a dynamically computed subset of receivers | Evaluates routing rules to produce destination list at runtime |
| **Splitter & Aggregator** | Process compound batch messages (e.g., 500-item order) independently and reassemble results | Splitter breaks batch into single items with `correlation_id` + `sequence_size`; Aggregator buffers until complete/timeout |
| **Scatter–Gather** | Query $N$ vendors concurrently (e.g., airline/insurance quotes) and pick best result | Broadcasts request (Scatter) and aggregates replies within a deadline (Gather) |
| **Claim Check** | Brokers choke on large payloads (50 MB PDFs/videos) | Store heavy blob in S3/GCS, publish lightweight URI "claim check" token on the queue; consumer fetches blob directly |
| **Correlation Identifier** | Match async replies to original requests across decoupled queues | Attach unique `correlation_id` + `reply_to` address on request; echo on reply |
| **Content Enricher & Translator** | Downstream expects canonical schema missing from source event | Enricher fetches missing fields; Translator converts external format -> Canonical Data Model |
| **Wire Tap** | Inspect/audit live message streams without altering production flow | Passively tees a copy of every message to an audit/analytics channel |
| **Competing Consumers & DLQ** | Scale throughput horizontally while isolating poison pills | Stateless workers pull concurrently; messages failing $N$ times move to a **Dead Letter Queue (DLQ)** for inspection & replay |

---

## 5. Reliable Distributed Workflows: Transactional Outbox, Inbox & Saga

### 5.1 Transactional Outbox & CDC (Solving the Dual-Write Bug)
Writing to PostgreSQL and calling `kafka.publish()` in two steps is **not atomic**—a crash between them creates permanent drift.
* **Fix:** Insert the domain row **and** an `outbox_events` row inside the **exact same local ACID DB transaction**. A separate Relay (polling worker or **CDC / Change Data Capture** like Debezium tailing the DB WAL) publishes outbox rows with **at-least-once** delivery.

### 5.2 Inbox / Idempotent Consumer
Because reliable queues deliver **at-least-once**, duplicates are guaranteed to happen. Record each processed `message_id` inside an `inbox_processed` table in the **same local transaction** as the business mutation so duplicates become safe no-ops.

### 5.3 Saga Pattern (Distributed Compensating Transactions)
Replaces blocking distributed 2PC locks with sequential local transactions paired with explicit **Compensating Transactions** (business-level undos like `RefundPayment` / `ReleaseInventory`):
* **Choreography Saga:** Services react to events—clean for 2–3 steps, becomes unreadable "pinball spaghetti" beyond 4 steps.
* **Orchestration Saga:** Central durable workflow engine (Temporal, Step Functions) explicitly drives steps, retries, timeouts, and reverse compensations—mandatory for complex critical workflows.

---

## 6. Legacy Migration & Progressive Delivery

* **Strangler Fig (Fowler):** Put a routing facade in front of a legacy monolith, migrate one bounded capability at a time to new services, shift traffic gradually, and retire the monolith—avoiding catastrophic "big bang rewrites."
* **Branch by Abstraction:** For in-repo refactors of a core component (e.g., swapping ORM or payment engine) without long-lived Git merge hell: introduce an abstraction over the old impl -> build the new impl behind it -> switch callers via a toggle -> delete the old impl.
* **Progressive Delivery & Safe Rollouts:**
  * **Blue–Green Deployment:** Run two identical prod environments; flip router atomically from Blue to Green for instant rollback.
  * **Canary Release:** Shift 1% -> 5% -> 25% -> 100% of live traffic to the new build while monitoring error/latency SLOs.
  * **Dark Launch / Shadow Traffic:** Mirror live production traffic asynchronously to a new service, compare outputs silently, discard shadow responses.
  * **Feature Flags / Toggles (4 Types — Pete Hodgson):** *Release Toggles* (short-lived trunk-based dev), *Experiment Toggles* (A/B tests), *Ops Toggles* (kill switches for graceful degradation), *Permission Toggles* (entitlements/beta access). Delete short-lived Release Toggles aggressively to prevent dead-code rot!

---

## 7. API & Edge Topology Patterns

* **Cursor / Keyset Pagination Over `OFFSET/LIMIT`:** `OFFSET 100000` forces the DB to scan and discard 100k rows AND duplicates/skips items when rows are inserted mid-scroll. Always use **Keyset/Cursor Pagination** (`WHERE (created_at, id) < (:cursor_ts, :cursor_id) ORDER BY created_at DESC, id DESC LIMIT 50`) for stable $O(\log n)$ feeds.
* **Asynchronous Request–Reply (`202 Accepted`):** For long-running jobs (>2–5s), return `202 Accepted` + `Location: /jobs/{id}` status polling URL (or signed Webhook callback with HMAC signature + replay-prevention timestamp window) instead of holding HTTP connections open.
* **Sidecar & Ambassador:** Co-located container offloading mTLS/mesh/logging (**Sidecar**) or outbound retry/circuit-breaker networking (**Ambassador**) from legacy/polyglot apps.
* **API Gateway & BFF:** Single ingress for TLS, auth, rate limiting, and routing; split into client-tailored **BFFs** (Mobile vs. Web) before the gateway becomes a monolith.

---

## 8. Polyglot Implementation Blueprints & Distributed Failure-Modes Table

### Python — 3-State Circuit Breaker Skeleton
```python
from enum import StrEnum
import time

class CircuitState(StrEnum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

class CircuitOpenError(RuntimeError): pass

class CircuitBreaker:
    def __init__(self, *, threshold: int = 5, cooldown_s: float = 30.0) -> None:
        self._threshold, self._cooldown_s = threshold, cooldown_s
        self._state, self._failures, self._opened_at = CircuitState.CLOSED, 0, 0.0

    def call[T](self, fn) -> T:
        if self._state is CircuitState.OPEN:
            if (time.monotonic() - self._opened_at) < self._cooldown_s:
                raise CircuitOpenError("Fail-fast: downstream circuit is OPEN")
            self._state = CircuitState.HALF_OPEN
        try:
            res = fn()
        except Exception:
            self._failures += 1
            if self._failures >= self._threshold or self._state is CircuitState.HALF_OPEN:
                self._state, self._opened_at = CircuitState.OPEN, time.monotonic()
            raise
        else:
            self._failures, self._state = 0, CircuitState.CLOSED
            return res
```

### SQL — Transactional Outbox + Cursor Pagination
```sql
-- Atomic Domain Write + Outbox Event (zero dual-write race)
BEGIN;
  INSERT INTO orders (id, total_cents) VALUES ($1, $2);
  INSERT INTO outbox_events (id, event_type, payload, published_at)
  VALUES ($3, 'order.created.v1', $4, NULL);
COMMIT;

-- Keyset / Cursor Pagination (O(log n), zero OFFSET drift)
SELECT id, created_at, total_cents
  FROM orders
 WHERE (created_at, id) < ($1, $2)
 ORDER BY created_at DESC, id DESC
 LIMIT 50;
```

### Distributed Failure-Modes Table
| Failure Scenario | Detection | Cause | Recovery & Defense |
| :--- | :--- | :--- | :--- |
| **Dual-write drift** | Missing downstream event / orphan DB row | Crash between DB commit & broker publish | Transactional Outbox + CDC/Relay |
| **Duplicate message delivery** | Unique constraint hit on `inbox_processed` | At-least-once broker redelivery after consumer timeout | Idempotent Consumer (`inbox_processed` in same tx) |
| **Retry storm / cascade outage** | P99 latency spike + 503 surge across hops | Unjittered retries multiplying across 3+ hops | Full Jitter + Retry Budget + Circuit Breaker |
| **Cache stampede (dogpile)** | Sudden DB CPU 100% when hot TTL expires | 500 concurrent misses hit DB simultaneously | `singleflight` request coalescing + Stale-While-Revalidate |
| **Poison-pill queue stall** | Infinite redelivery loop on 1 malformed message | Unhandled deserialization/schema bug | Bounded retry count -> route to Dead Letter Queue (DLQ) |
