# Pre-Flight Service Extraction Checklist (Ch. 16, 18, 27 + 2026 Standard)

Do NOT extract a Modular Monolith component into a Network Service until EVERY box below is checked:

1. [ ] **Coupling Trade-Off Matrix Completed:** Disintegrators clearly outweigh Integrators (ACID transactions, tight data joins, and tight workflows will NOT break).
2. [ ] **Inflection Point ADR Approved:** Concrete measured scaling hotspot (>3x waste), deploy contention (>25-40 devs), or hard fault/security isolation documented.
3. [ ] **Clean Source-Level Boundary Proven:** 0 deep imports, 0 cycles, and 0 shared DB writes inside the Modular Monolith.
4. [ ] **Strict Data Ownership:** Target service owns its private DB/schema; zero sibling services read/write its tables.
5. [ ] **Typed Monorepo Contract:** OpenAPI / Protobuf / tRPC generates compile-time checked clients so AI agents cannot silently break contracts.
6. [ ] **Zero Chattiness & Explicit Timeouts:** Zero N+1 network calls in loops; explicit `timeout` + bounded retries + typed fallback errors.
7. [ ] **Transactional Outbox + Idempotency (No Event Pinball):** DB-transaction Outbox + idempotent consumers (`event_id`); explicit Orchestrator when ordering matters.
8. [ ] **Internal Clean Architecture (Anti-Kitty Problem) + OTel:** Internal `domain/` + `application/` + `adapters/` OCP layers AND W3C `traceparent` + single-command local Compose.
