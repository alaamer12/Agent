# 01 - The Database Is a Detail (Ch. 30): Data Model, Polyglot DB Freedom & Performance Isolation

## 1. Core Distinction: Data Model != Database

> **The organizational structure of data - the data model - is architecturally significant. The technologies and systems that move data on and off disk are not. The data is significant. The database is a detail.**

- **Data Model (Architecture - Circle 1):** Domain Entities, Aggregates, Value Objects, invariants, and state transitions.
- **Database Engine & ORM (Detail - Circle 3/4):** PostgreSQL, SQLite, PocketBase, Cassandra, DynamoDB, tables, rows, SQL, CQL, Prisma, Drizzle, SQLAlchemy, connection pools, and indexes.

## 2. The 2026 Polyglot Database Shift (Why Isolating DBs Pays Off More Than Ever)

Historically, teams picked PostgreSQL for everything because that was the one database the developers already knew by heart. With AI coding agents, the syntax barrier vanished: an agent can generate PocketBase collections for a lightweight embedded SaaS, Cassandra partition schemas for high-write time-series, or SQLite/Turso edge replicas on demand.

**Yet this freedom carries a hidden trap:** AI agents have far less training data (and higher API hallucination rates) on niche or specialized engines (PocketBase, Cassandra, ClickHouse) than on vanilla PostgreSQL - and easily get partition keys, consistency levels, or SDK methods subtly wrong.

**The Clean Architecture + Spike Solution:**
1. **Run a time-boxed Spike first** when adopting an unfamiliar storage engine (e.g. PocketBase or Cassandra) to test real query patterns, pagination, consistency guarantees, and exact SDK methods against a live container/binary.
2. **Quarantine the storage engine behind ONE Circle 2 Port + Circle 3 Adapter:** Now you can freely choose PocketBase today, swap to PostgreSQL or Cassandra tomorrow, or migrate Prisma -> Drizzle without touching a single line of Circle 1/2 business policy.
3. **Eliminate the Target-DB Bottleneck in Testing:** Ring 1/2 business rules test in milliseconds via Contract-Verified In-Memory Fakes; Ring 3 runs the shared Contract Suite against the real DB engine.

## 3. Encapsulating Storage Performance (Ch. 30)

Storage performance IS important - and belongs strictly inside Circle 3 adapters:
- **N+1 Elimination & Joins:** Keep `JOIN`/`include` hydration private inside `adapters/db/*Repository`; never return lazy-loading ORM proxies to Circle 2.
- **CQRS-Lite Read Projections:** Project paginated tables and analytics directly into flat `ReadDto` structs inside a Circle 3 Read Adapter (skipping Circle 1 Entity hydration).
- **Caching & Transactions:** Wrap repositories with a Circle 3 caching decorator (`CachedCatalogRepo`); expose atomic writes via a Circle 2-owned `UnitOfWork` / `TransactionRunner` port (never pass `Prisma.TransactionClient` or `AsyncSession` into Circle 2).

## 4. Uncle Bob's Pragmatic Startup Anecdote (Ch. 30 p. 284-286)

When customers demand an RDBMS or enterprise data warehouse (Snowflake, Supabase, BigQuery) as a business/compliance checkbox even if your core doesn't need it, **do not put it in the architectural core** - bolt it cleanly onto the side behind a narrow adapter or event-driven projection.
