# Reference 04: Enterprise, DDD, Persistence & Database Scaling Patterns

Bridges clean domain models with relational/NoSQL persistence, concurrency control, multi-tenancy, and zero-downtime schema evolution.

## Table of Contents
1. [Data Access Patterns: Repository, Unit of Work, Data Mapper vs. Active Record](#1-data-access-patterns-repository-unit-of-work-data-mapper-vs-active-record)
2. [Gateways, DTOs & Identity Map](#2-gateways-dtos--identity-map)
3. [Lazy Load (4 Variants) & The `N+1` Trap](#3-lazy-load-4-variants--the-n1-trap)
4. [Offline Concurrency Control: Optimistic vs. Pessimistic Locking](#4-offline-concurrency-control-optimistic-vs-pessimistic-locking)
5. [DDD Tactical Building Blocks](#5-ddd-tactical-building-blocks)
6. [Database Scaling, Multi-Tenancy & Zero-Downtime Migration Patterns](#6-database-scaling-multi-tenancy--zero-downtime-migration-patterns)

---

## 1. Data Access Patterns: Repository, Unit of Work, Data Mapper vs. Active Record

* **Domain-Specific Repository (Preferred) vs. Generic `IRepository<T>`:**
  * One repository per **Aggregate Root** exposing domain queries (`findOverdueInvoices()`), keeping business logic SQL-free and unit-testable with in-memory fakes.
  * Avoid leaky generic `IRepository<T>` returning ORM `IQueryable`—it couples callers to ORM query semantics while adding useless indirection.
* **Unit of Work (UoW):** Tracks all dirty/new/deleted entities across repositories during one business transaction and flushes them in **one atomic DB commit**, rolling back completely on error.
* **Active Record vs. Data Mapper:**
  * **Active Record** (Rails, Django ORM, Eloquent): Object *is* the DB row (`user.save()`). Fast for CRUD where 1 class ≈ 1 table; tightly couples domain to schema.
  * **Data Mapper** (SQLAlchemy, Hibernate, EF Core): Separate pure domain objects + mapper layer. Essential when domain invariants diverge from relational tables.

---

## 2. Gateways, DTOs & Identity Map

* **Table Data Gateway:** Stateless object per table returning flat DTOs (ideal for CQRS read queries).
* **Row Data Gateway:** One instance per row with persistence methods only (no business logic).
* **DTO (Data Transfer Object):** Flat, serializable boundary carrier. **Security rule:** Never bind raw HTTP JSON directly onto ORM entities (prevents mass-assignment vulnerabilities like a user injecting `"is_admin": true`).
* **Identity Map:** Per-session map `entity_id -> instance` guaranteeing that loading `Order(42)` twice in one transaction returns the exact same in-memory reference (prevents split-brain overwrites).

---

## 3. Lazy Load (4 Variants) & The `N+1` Trap

| Variant | Mechanism | Trade-Off |
| :--- | :--- | :--- |
| **3A. Lazy Initialization** | Field is `null`; getter loads on first read | Simple; couples entity getter to loader |
| **3B. Virtual Proxy** | Proxy wrapper loads underlying collection on first access | Transparent; causes silent `N+1` storms in loops |
| **3C. Value Holder** | Explicit `Lazy<T>` wrapper; caller invokes `.value` | Zero hidden I/O; explicit at call site |
| **3D. Ghost** | Entity starts hollow (only `id`); first attribute read hydrates all columns | Preserves object identity without separate proxy classes |

> **Rule:** Never rely on lazy loading across collection loops (`for o in orders: o.customer.name`). Use explicit eager loading (`JOIN` / `selectinload`) or flat CQRS SQL DTOs.

---

## 4. Offline Concurrency Control: Optimistic vs. Pessimistic Locking

* **Optimistic Offline Lock (Default for Web APIs):** `UPDATE orders SET ..., version = version + 1 WHERE id = ? AND version = ?`. If `rows_affected == 0`, return HTTP `409 Conflict` (or ETag `412 Precondition Failed`). Zero held DB locks; scales cleanly under low-to-medium contention.
* **Pessimistic Offline Lock:** Explicit row lock (`SELECT ... FOR UPDATE`) or timed lease table (`locked_until`). Use when conflicts are frequent and rework is expensive (flash-sale inventory, seat booking)—**always enforce a TTL** so crashed clients cannot lock rows forever.

---

## 5. DDD Tactical Building Blocks

* **Value Object:** Immutable, self-validating, ID-less, compared by value (`Money`, `EmailAddress`, `DateRange`).
* **Entity:** Defined by persistent identity (`OrderId`) that survives attribute mutations.
* **Aggregate & Aggregate Root:** Consistency boundary encapsulating entities/value objects (`Order` owns `OrderLine`s). External callers reference **only** the Root; cross-aggregate links store IDs only; **one transaction modifies one Aggregate**.
* **Domain Service:** Stateless domain logic naturally spanning multiple Aggregates (`FundsTransferService`).
* **Domain Event:** Immutable past-tense fact (`OrderPaid`) decoupling side effects across bounded contexts.
* **Anti-Corruption Layer (ACL):** Facade + Adapter isolating your clean domain from legacy/external schemas and terminology.

---

## 6. Database Scaling, Multi-Tenancy & Zero-Downtime Migration Patterns

### 6.1 Sharding / Partitioning & Consistent Hashing
* **Range Partitioning** (`created_at` by month): Fast range scans, easy archival—risks **hotspots** (all new writes hit today's partition).
* **Hash Partitioning / Consistent Hashing (w/ Virtual Nodes):** Distributes writes evenly across nodes; adding/removing a shard moves only $1/N$ of keys instead of rehashing everything.

### 6.2 Replication Topologies & Quorums
* **Single-Leader:** Simple strong consistency on leader; scale reads via async followers (watch **replication lag** -> use Read-Your-Own-Writes routing for the writer's own session).
* **Multi-Leader:** Low multi-region write latency, but requires conflict resolution (CRDTs, LWW, domain merge).
* **Leaderless Quorum (Dynamo / Cassandra):** Configurable $W + R > N$ guarantees read/write overlap; paired with **Read Repair** and **Anti-Entropy (Merkle Trees)**.

### 6.3 Storage Engine Primitives Worth Knowing
* **WAL (Write-Ahead Log):** Append-only durability log enabling crash recovery and CDC streaming.
* **LSM-Tree + Bloom Filters:** Sequential append writes + background compaction (huge write throughput); **Bloom Filters** provide $O(1)$ probabilistic "definitely not present" checks before touching disk SSTables.

### 6.4 Multi-Tenancy Isolation Spectrum

| Pattern | Architecture | Isolation vs. Cost |
| :--- | :--- | :--- |
| **Silo** | Separate database per tenant | Maximum isolation & easy per-tenant backup; highest ops/cost overhead |
| **Bridge** | Shared database, separate schema per tenant | Moderate isolation; schema migrations multiply by $N$ tenants |
| **Pool** | Shared tables with `tenant_id` + **PostgreSQL Row-Level Security (RLS)** | Lowest cost & easiest scale; **mandatory RLS** to prevent cross-tenant query leaks! |

### 6.5 Expand-and-Contract (Parallel Change) Zero-Downtime Schema Migrations
Never rename or drop a DB column in one deployment while old app instances are still running!
1. **Expand:** Add new column/table (`full_name`) alongside old (`name`), nullable.
2. **Dual-Write & Backfill:** App writes to *both* old and new; background job backfills historical rows.
3. **Switch Reads:** App reads from new column (fallback to old if null).
4. **Contract:** Once 100% of running code stops reading/writing the old column, drop the old column in a later migration.

---

## 7. Polyglot Implementation Blueprints (Repository + Unit of Work + Optimistic Lock + RLS)

### C# — Domain-Specific Repository + Unit of Work + Optimistic Concurrency
```csharp
public interface IOrderRepository {
    Task<Order?> GetByIdAsync(OrderId id, CancellationToken ct);
    void Add(Order order);
}
public interface IUnitOfWork {
    IOrderRepository Orders { get; }
    Task<int> CommitAsync(CancellationToken ct); // Single atomic transaction
}
```

### SQL (PostgreSQL) — Optimistic Offline Lock & Multi-Tenant Pool RLS
```sql
-- 1. Optimistic Offline Lock (returns 0 rows -> HTTP 409 Conflict if stale)
UPDATE orders
   SET status = 'approved', version = version + 1
 WHERE id = $1 AND version = $2;

-- 2. Multi-Tenant Pool Isolation via Row-Level Security (RLS)
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON invoices
  USING (tenant_id = current_setting('app.current_tenant_id')::uuid);
```
