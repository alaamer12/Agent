# Reference 06: System & Application Architectures

Macro-level structural patterns defining dependency direction, bounded contexts, read/write separation, event semantics, and deployment isolation.

## Table of Contents
1. [Layered vs. Hexagonal vs. Onion vs. Clean Architecture](#1-layered-vs-hexagonal-vs-onion-vs-clean-architecture)
2. [Vertical Slice Architecture](#2-vertical-slice-architecture)
3. [Modular Monolith vs. Microservices vs. Cell-Based Architecture](#3-modular-monolith-vs-microservices-vs-cell-based-architecture)
4. [CQRS (Single-DB vs. Dual-Store + Read-Your-Own-Writes)](#4-cqrs-single-db-vs-dual-store--read-your-own-writes)
5. [Event Sourcing (Log, Projections, Snapshots, Upcasting & GDPR)](#5-event-sourcing)
6. [Microkernel (Plugin) & Pipes-and-Filters](#6-microkernel-plugin--pipes-and-filters)
7. [Event-Driven Architecture: Martin Fowler's 4 Distinctions & Choreography vs. Orchestration](#7-event-driven-architecture)
8. [DIP, Dependency Injection & Composition Root vs. Service Locator](#8-dip-dependency-injection--composition-root-vs-service-locator)

---

## 1. Layered vs. Hexagonal vs. Onion vs. Clean Architecture

* **Layered (N-Tier):** `UI -> Service -> Repository -> DB`. Dependencies point *downward* toward the database—simple for CRUD, prone to schema-driven domains and pass-through "sinkhole" layers.
* **The Dependency-Inverted Trio (All arrows point INWARD to Domain):**
  * **Hexagonal (Ports & Adapters — Cockburn):** Driving adapters (HTTP/CLI/gRPC) invoke **Input Ports**; **Output Ports** are implemented by Driven adapters (SQL/Stripe/SMTP).
  * **Onion (Palermo):** `Domain Model -> Domain Services -> Application Services -> Outer Adapters`.
  * **Clean Architecture (Martin):** `Entities -> Use Cases -> Interface Adapters -> Frameworks`. Strict **Dependency Rule**: inner rings never import outer rings.

---

## 2. Vertical Slice Architecture (Jimmy Bogard)

Organize by **feature/use-case** (`features/place_order/`, `features/search_products/`) instead of horizontal technical folders (`controllers/`, `services/`, `repositories/`).
* Each slice is self-contained and chooses the exact complexity it earns (raw SQL for a read slice; rich Aggregate + UoW for a critical write slice).
* Eliminates cross-feature coupling and giant 1,500-line `OrderService` classes; share only genuine domain invariants in a thin core.

---

## 3. Modular Monolith vs. Microservices vs. Cell-Based Architecture

* **Modular Monolith (Default Starting Point):** One deployable unit partitioned into strictly encapsulated bounded-context modules (`billing/`, `inventory/`). Modules interact *only* via public module interfaces or in-process events—never querying another module's private tables. Keeps ACID transactions, zero network latency, and easy refactoring.
* **Microservices:** Independently deployable services with private databases. Earn this only for independent org/team scaling, disparate runtime/SLA profiles, or regulatory isolation.
* **Cell-Based Architecture (AWS / Slack / Shopify Scale):** Partition the entire stack into multiple independent, self-contained **Cells** (e.g., 10% of tenants per cell, each with its own compute + DB + cache) behind a thin stateless Cell Router. A poison pill, bad deploy, or noisy neighbor inside Cell #3 has a **hard capped blast radius** of 10% instead of taking down 100% of customers!

---

## 4. CQRS (Command Query Responsibility Segregation)

* **Simple CQRS (Single DB — Default):** Commands mutate through rich domain entities; Queries bypass ORM graphs and return flat immutable DTOs directly from optimized SQL/views.
* **Full CQRS (Dual Store):** Write DB emits change events asynchronously to materialize specialized read stores (Elasticsearch, Redis, ClickHouse).
* **Handling Eventual Consistency (Read-Your-Own-Writes):** After a write returns `version=12`, pass that version/watermark token to immediate follow-up reads so the read API either waits briefly for projection catch-up or falls back to the write store—or update the client via Optimistic UI.

---

## 5. Event Sourcing

Store every state transition as an immutable, append-only **Event Log** (`AccountOpened`, `Deposited`, `Withdrawn`); derive current state by folding events (`replay`).
* **Mandatory Production Pillars:** (1) **Projections** (CQRS read models), (2) **Snapshots** (checkpoint state every $N$ events so long streams load in $O(1)$), (3) **Upcasters** (versioned schema evolution transforming old `V1` events to `V2` on read), (4) **Crypto-Shredding** (per-subject encryption key deleted on GDPR erasure requests).
* **When NOT to use:** Ordinary CRUD systems where a relational DB + append-only `audit_log` table suffices.

---

## 6. Microkernel (Plugin) & Pipes-and-Filters

* **Microkernel:** Stable minimal core (lifecycle, registry, event hooks) extended by decoupled plugins (VS Code, Vite, pytest, Kubernetes controllers).
* **Pipes and Filters:** Stateless streaming transforms (`Filter`) connected via buffered `Pipes` (UNIX shells, ETL, media encoding, compiler passes)—supports independent scaling and easy stage reordering.

---

## 7. Event-Driven Architecture (Fowler's 4 Crucial Distinctions)

"Event-Driven" dangerously conflates **four** completely different patterns—always name which one you mean:

| Pattern | Payload & Semantics | Trade-Off |
| :--- | :--- | :--- |
| **1. Event Notification** | Minimal signal (`{"orderId": 42}`) — consumer calls back if it wants details | Ultra-loose coupling; creates extra callback round-trips & runtime dependency on source API |
| **2. Event-Carried State Transfer (ECST)** | Full snapshot payload (`{"orderId": 42, "total": 99, "email": ...}`) — consumer caches a local copy | Zero runtime coupling / high availability; eventual consistency + duplicate storage |
| **3. Event Sourcing** | Event log *is* the primary system of record | Complete auditability & time-travel; high operational/schema complexity |
| **4. CQRS** | Separate write & read models (can work *with or without* events!) | Optimized read/write workloads; eventual consistency when dual-store |

* **Choreography vs. Orchestration:** Use **Choreography** (decentralized reaction to events) for passive fan-out across bounded contexts (`Analytics`, `Notifications`); use **Orchestration** (central explicit workflow) for critical multi-step business transactions needing clear state tracking and rollback compensation.

---

## 8. DIP, Dependency Injection & Composition Root vs. Service Locator

* **DIP** is the architectural principle; **DI** is the wiring mechanism (prefer **Constructor Injection** for required dependencies, **Method Injection** for per-call collaborators, **Property Injection** only for optional defaults).
* **Composition Root:** Assemble the entire concrete object graph in **one** startup module (`main` / `bootstrap`)—never call a global **Service Locator** (`Container.resolve<T>()`) inside business classes (hides dependencies and turns wiring bugs into runtime crashes).

---

## 9. Polyglot Implementation Blueprints (Hexagonal Port/Adapter & Event Sourcing Fold)

### Go — Hexagonal Driving/Driven Ports (Implicit Structural Satisfaction)
```go
// Domain Port (zero DB or HTTP imports)
type OrderStore interface {
    Save(ctx context.Context, o Order) error
}

type PlaceOrderUseCase struct { Store OrderStore }
func (uc PlaceOrderUseCase) Execute(ctx context.Context, o Order) error {
    if o.TotalCents <= 0 { return ErrInvalidAmount }
    return uc.Store.Save(ctx, o)
}
```

### Python — Event Sourcing State Fold (`from_events`)
```python
from collections.abc import Iterable
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Deposited: amount_cents: int
@dataclass(frozen=True, slots=True)
class Withdrawn: amount_cents: int

type AccountEvent = Deposited | Withdrawn

@dataclass
class BankAccount:
    balance_cents: int = 0
    def apply(self, event: AccountEvent) -> None:
        match event:
            case Deposited(amt): self.balance_cents += amt
            case Withdrawn(amt): self.balance_cents -= amt

    @classmethod
    def from_events(cls, events: Iterable[AccountEvent]) -> "BankAccount":
        acc = cls()
        for ev in events:
            acc.apply(ev)
        return acc
```
