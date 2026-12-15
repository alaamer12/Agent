# 05 - Distributed Monoliths, Domain vs. Integration Events & Agent-Safe Services (2026)

## 1. Domain Events vs. Integration Events (Defeating Event Pinball)

AI coding agents routinely mix these two completely different mechanisms and create untraceable **Event Pinball Architecture**:

| Property | **Domain Event (In-Process)** | **Integration Event (Cross-Service)** |
| :--- | :--- | :--- |
| **Scope** | Strictly inside ONE component / ACID transaction. | Across distinct service/process boundaries. |
| **Delivery** | Synchronous, strongly typed, in-memory. | Asynchronous via **Transactional Outbox** + message broker. |
| **When to Use** | Expressing domain facts cleanly inside one bounded context. | Optional downstream reactions where eventual consistency is acceptable and teams/services are truly distant. |
| **When NOT to Use** | Do NOT replace a simple direct typed call (`orders.cancel()`) with an untyped `eventBus.emit("CANCEL")`! | Do NOT use when immediate ACID consistency or strict sequential ordering is required (use a monolith transaction or an explicit Orchestrator/Saga!). |

**Rule of Thumb (Bakhtiary 2025):** *"If you can't draw the control flow on a napkin, you didn't decouple - you just hid the coupling."*

## 2. Five Mandatory Standards When a Network Service IS Justified

1. **Monorepo + Generated Typed Clients:** OpenAPI / Protobuf / ConnectRPC / tRPC so AI agents get compile-time contract checks.
2. **One-Command Local Runtime:** Docker Compose / Encore / Aspire so agents test cross-service flows locally.
3. **Strict Database-per-Service + Transactional Outbox + Idempotency Keys (`event_id`):** Zero shared DB tables; zero dual-write corruption.
4. **Zero N+1 Loops + Explicit Timeouts:** Batch network lookups; pass an explicit deadline on every outbound call in the language's own idiom (`AbortSignal.timeout(...)` in TS/JS, `timeout=`/`requests` in Python, `context.WithTimeout` in Go, `withTimeout`/`HttpClient.Timeout` in Kotlin/Java, `CancellationTokenSource`/`HttpClient.Timeout` in C#, `tokio::time::timeout` in Rust).
5. **OpenTelemetry `traceparent` Propagation:** Trace every cross-service hop end-to-end.
