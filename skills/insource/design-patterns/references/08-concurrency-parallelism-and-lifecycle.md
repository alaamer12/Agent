# Reference 08: Concurrency, Parallelism & Resource Lifecycle Patterns

Master-level concurrency is less about memorizing mutex APIs and more about **strict ownership hierarchies, separating intent from actual runtime state, cooperative cancellation, and defending against stale asynchronous completions**.

**Golden Concurrency Hierarchy (Prefer Top Over Bottom):**
1. **Immutable Data** (zero synchronization needed)
2. **Thread Confinement / Share-Nothing Message Passing** (Actors, Channels, Serial Event Loops)
3. **Structured Concurrency & Bounded Pools** (`TaskGroup`, Executors, Bounded Queues)
4. **Explicit Locking** (Mutex, RWLock, Condition Variables — last resort; **never perform I/O while holding a lock**).

## Table of Contents
1. [Resource Ownership & RAII / Scoped Lifecycles](#1-resource-ownership--raii--scoped-lifecycles)
2. [Dual State Machines: Intent State vs. Actual Runtime State](#2-dual-state-machines-intent-state-vs-actual-runtime-state)
3. [Race-Condition Defense: Generation / Epoch Tokens & Cooperative Cancellation](#3-race-condition-defense-generation--epoch-tokens--cooperative-cancellation)
4. [Bounded Preparation Window, Virtualization & Recycling Pool Pattern](#4-bounded-preparation-window-virtualization--recycling-pool-pattern)
5. [Distributed Locking & Split-Brain Defense: Leases & Fencing Tokens](#5-distributed-locking--split-brain-defense-leases--fencing-tokens)
6. [Classic Concurrency & I/O Architecture Patterns (Active Object, Monitor, Producer-Consumer, RWLock/RCU, Pools, Fork-Join, Reactor/Proactor, Half-Sync/Half-Async, Leader-Followers, Actor, Structured Concurrency)](#6-classic-concurrency--io-architecture-patterns)
7. [Synchronization Idioms & Graceful Two-Phase Termination](#7-synchronization-idioms--graceful-two-phase-termination)
8. [Universal Concurrency & Lifecycle Failure-Modes Table](#8-universal-concurrency--lifecycle-failure-modes-table)

---

## 1. Resource Ownership & RAII / Scoped Lifecycles

* **RAII (Resource Acquisition Is Initialization):** Tie every scarce resource lifetime (file descriptor, DB transaction, lock, GPU buffer, socket) to a lexical scope (`with` in Python, `using` in C#, `defer` in Go/Swift, `Drop` trait in Rust) so exceptions or early returns can never leak handles.
* **Single-Owner Control Hierarchy:** Never allow UI widgets, visibility observers, and background callbacks to independently mutate an expensive stateful resource (media player, WebSocket, DB pool). Enforce one strict downward chain:
  ```text
  Container / Focus Controller   (decides WHICH item is active — single source of truth)
              │
              ▼
      Resource Manager           (owns pool, Intent state, Generation tokens, cancellation)
              │
              ▼
   Bounded Resource Pool [2..4]  (reusable underlying handles — never decide intent)
  ```

---

## 2. Dual State Machines: Intent State vs. Actual Runtime State

A classic source of production bugs in async/hardware/network systems is conflating *"what the manager asked for"* with *"what the runtime is actually doing."* Model them as **two coupled but separate state machines**:

* **Intent State (owned strictly by Manager):** `IDLE` | `PREPARE` | `ACTIVATE` | `PAUSE` | `RELEASE` | `DISPOSE`
* **Actual Runtime State (observed from resource/OS):** `EMPTY` | `ACQUIRING` | `READY` | `ACTIVE` | `PAUSED` | `WAITING_BACKPRESSURE` | `ERROR` | `DISPOSED`

**Rule:** Issuing `activate()` transitions **Intent** to `ACTIVATE`; the manager never assumes the resource is active until the runtime reports `ACTIVE` (or times out / fails)—and if a newer Intent (`PAUSE`/`DISPOSE`) arrives mid-acquisition, the in-flight transition cancels cleanly!

---

## 3. Race-Condition Defense: Generation / Epoch Tokens & Cooperative Cancellation

**The Classic Stale-Async Race:** User rapidly scrolls/switches from Item A -> Item B -> Item C. Async acquisition for Item A finishes *after* Item C became active and hijacks the active slot!

**The Universal Solution (Monotonic Generation Token + Cooperative Cancellation):**

### TypeScript
```ts
let generation = 0;
let activeController: AbortController | null = null;

async function activate(itemId: string): Promise<void> {
  const myGen = ++generation;
  activeController?.abort();
  activeController = new AbortController();
  const handle = await acquire(itemId, activeController.signal);
  if (myGen !== generation || activeController.signal.aborted) {
    release(handle); // Discard stale completion cleanly!
    return;
  }
  start(handle);
}
```

### Go
```go
var generation atomic.Uint64

func activate(ctx context.Context, itemID string) error {
    myGen := generation.Add(1)
    res, err := acquire(ctx, itemID)
    if err != nil { return err }
    if myGen != generation.Load() || ctx.Err() != nil {
        res.Release()
        return context.Canceled
    }
    return res.Start()
}
```

### Rust (Atomic Epoch Guard)
```rust
use std::sync::atomic::{AtomicU64, Ordering};

async fn activate(gen: &AtomicU64, item_id: &str) -> Option<()> {
    let my_gen = gen.fetch_add(1, Ordering::SeqCst) + 1;
    let handle = acquire(item_id).await.ok()?;
    if gen.load(Ordering::SeqCst) != my_gen {
        drop(handle); // RAII cleanup of stale resource!
        return None;
    }
    handle.start();
    Some(())
}
```

---

## 4. Bounded Preparation Window, Virtualization & Recycling Pool Pattern

For large feeds, infinite scroll lists, video/audio reels, or tile maps:
* **Never give every item a permanent expensive resource** (causes OOM / hardware decoder exhaustion / thermal throttling after $N$ items).
* Maintain a **small bounded pool** (starting point: `1 active + 1..2 adjacent prepared = 2..4 total live instances`, tuned via profiling on the target device).
* Distinguish **light metadata** (kept for hundreds of items) from **partial prefetch** (network range / first segment) from **full materialization** (allocated handle / decoded surface).
* Map **framework + OS lifecycle events** explicitly onto the Manager:
  * *Item leaves preparation window:* pause -> cancel in-flight -> detach listeners -> scrub & return to pool.
  * *App backgrounds / page hides:* pause active, keep light metadata, optionally release non-active pool slots.
  * *Memory pressure / terminate:* aggressively dispose all non-active instances -> full dispose on shutdown.

---

## 5. Distributed Locking & Split-Brain Defense: Leases & Fencing Tokens

**The Zombie Writer Trap (Martin Kleppmann — DDIA):** Client A acquires a distributed lock (Redis/ZooKeeper) with a 30s TTL -> Client A hits a 35s stop-the-world GC pause -> Lock expires -> Client B acquires the lock and writes to storage -> Client A wakes up still believing it holds the lock and **overwrites Client B's data**!

**Fix (Monotonic Fencing Tokens):**
1. Lock service issues a strictly increasing **Fencing Token** (`token = 33` to Client A, then `token = 34` to Client B) alongside a timed **Lease** (renewed via heartbeats).
2. Every write to the storage layer includes the client's fencing token (`WHERE fencing_token < :my_token`).
3. Storage has already seen `34`, so when zombie Client A arrives with `33`, storage **rejects the stale write atomically**!

---

## 6. Classic Concurrency & I/O Architecture Patterns

| Pattern | Core Mechanics | Best Fit / Caveat |
| :--- | :--- | :--- |
| **Active Object** | Decouples invocation (caller thread) from execution (private serial worker + queue + Future) | Non-blocking heavy services; zero internal locks |
| **Monitor Object** | Synchronizes passive object with internal mutex + condition variables | Classic shared-memory coordination |
| **Producer–Consumer** | Thread-safe **bounded** queue between producers & consumers | Enforces backpressure; shut down via sentinel/channel close |
| **Read–Write Lock / RCU** | Shared concurrent reads, exclusive write (or lock-free Copy-on-Write pointer swap) | Only when >90% reads; beware writer starvation in unfair RWLocks |
| **Thread Pool & Fork–Join** | Bounded reusable workers; Fork–Join adds **Work Stealing** deques for divide-and-conquer CPU tasks | Eliminates per-task thread creation overhead |
| **Event Loop** | Single thread dispatches async callbacks/coroutines serially (zero locks) | High-fanout I/O; **never** run blocking I/O or heavy CPU directly on the loop |
| **Reactor vs. Proactor (POSA2)** | **Reactor** (`epoll`/`kqueue`) notifies *readiness* -> app reads; **Proactor** (`IOCP`/`io_uring`) OS finishes I/O -> notifies *completion* | High-throughput network servers |
| **Half-Sync / Half-Async (POSA2)** | Async I/O ingress layer hands parsed work via bounded queue to synchronous worker pool | Simplifies business logic while keeping network ingress scalable |
| **Leader–Followers (POSA2)** | One thread listens on event source; when event arrives, promotes a follower to leader and processes event itself | Zero inter-thread queue handoff / high cache affinity in C++ servers |
| **Actor Model** | Isolated state + FIFO mailbox + immutable messages + Supervision Trees ("Let It Crash") | Distributed/fault-tolerant state (Erlang/Elixir, Akka, Swift `actor`); **watch actor reentrancy across `await`!** |
| **Structured Concurrency** | Lexical task scopes (`TaskGroup` / `coroutineScope` / Nursery) own child lifetimes & auto-cancel siblings on error | **Default for modern async code**—eliminates orphan task leaks |

---

## 7. Synchronization Idioms & Graceful Two-Phase Termination

* **Double-Checked Locking (DCL):** Requires `volatile` / acquire-release atomic memory ordering to prevent CPU reordering exposing partially constructed objects. Prefer native `sync.Once` / `OnceLock` / `static let`.
* **Balking:** Immediately return/no-op if object is already in target state (e.g., `save()` when `!isDirty`).
* **Guarded Suspension:** Always wait inside **`while (!condition) cond.wait()`** (never `if`, because OS condition variables suffer **spurious wakeups**!).
* **Thread-Local / ContextVars:** Propagate per-request trace IDs/sessions cleanly; always clear in `finally` to prevent leaks across pooled threads.
* **Two-Phase Termination (Graceful Shutdown):** On `SIGTERM`: (1) stop accepting new work (`/readyz` -> 503) and signal cancellation token; (2) wait up to a bounded grace deadline for in-flight requests to drain & flush buffers before force-exiting.

---

## 8. Universal Concurrency & Lifecycle Failure-Modes Table

| Failure Scenario | Detection | Root Cause | Recovery & Cleanup |
| :--- | :--- | :--- | :--- |
| **Stale async completion** | `myGen != currentGen` or `signal.aborted` | Rapid focus/intent change during async load | Discard result immediately; release/return acquired handle |
| **Multiple simultaneous activations** | Single-owner manager guard | Decentralized callers triggering activate concurrently | Route all triggers through 1 owner; latest generation wins |
| **Pool / hardware limit reached** | Acquire timeout or platform error | Too many live instances or leaked handles | Aggressively release non-active window slots; enforce RAII checkout |
| **Unbounded queue OOM** | Memory growth / high latency | Fast producer, slow consumer, unbounded queue | Switch to bounded queue + backpressure or adaptive load shedding |
| **Zombie lock holder overwrites data** | Storage rejects stale fencing token | GC pause / network partition outlasted lock TTL | Reject write with fencing check; abort zombie work cleanly |
| **Deadlock** | Watchdog timeout / stalled threads | Inconsistent lock acquisition order (`A->B` vs `B->A`) or I/O inside lock | Enforce global lock ordering, never do I/O under locks, prefer message passing |
