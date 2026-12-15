# Pattern Production Failure-Modes & Ownership Audit Checklist

Run this checklist before finalizing any non-trivial pattern or architectural design:

## 1. Ownership & Lifecycle Safety
- [ ] **Single Source of Truth:** Exactly one component owns intent/active state and mutates stateful resources.
- [ ] **Intent vs. Actual State:** Asynchronous transitions never assume "issued activate" equals "is active."
- [ ] **Stale Async Defense:** Monotonic Generation/Epoch token + cooperative cancellation discards out-of-order completions.
- [ ] **RAII / Cleanup & Pool Scrubbing:** Every scarce resource (`file`, `lock`, `pool`, `subscription`) releases on exception paths and scrubs dirty state before reuse.
- [ ] **Observer Lifetime:** Subscribers use weak references or scoped `Disposable`/`AbortSignal` tokens (zero Lapsed Listener leaks).

## 2. Distributed & Persistence Safety
- [ ] **No Dual Writes:** DB state changes and outbound domain events commit atomically via **Transactional Outbox** + **Inbox/Idempotent Consumer**.
- [ ] **Idempotency & Fencing:** Non-idempotent retries carry `Idempotency-Key`s; distributed locks validate monotonic **Fencing Tokens** at storage.
- [ ] **Bounded Blast Radius:** Outbound calls enforce `Overall Deadline -> Retry (with Full Jitter & Retry Budget) -> Circuit Breaker -> Bulkhead -> Per-Attempt Timeout`.
- [ ] **Zero-Downtime Migrations:** Breaking DB/API changes follow **Expand-and-Contract** (never destructive single-step column renames).

## 3. Complexity & Anti-Pattern Hygiene
- [ ] **Earned Abstraction:** Every interface/pattern isolates a real axis of change or I/O boundary (zero Patternitis).
- [ ] **No Global State / Captive Dependencies:** No global `Singleton.getInstance()`, no `ServiceLocator.resolve()`, and no `Scoped` dependency captured inside a `Singleton`.
- [ ] **Language Idiomaticity:** Verified against Ref 12 §4 that native language constructs (closures, sum types, modules, RAII) aren't needlessly wrapped in Java 1.4 boilerplate.
