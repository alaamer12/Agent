# 36: Database, Persistence Integrity, Environments & Seeding

## 1. First-Principles Motivation (The "Why")

An API contract is a lie if the persistence layer underneath it stores uploads in `/tmp`, returns raw ORM tables directly to the internet, enforces different string lengths or defaults than the HTTP validator, tests PostgreSQL logic against an in-memory SQLite fake, or runs integration tests against the live production database. Persistence bugs are almost always **Tier 1 (`T1`)** because they corrupt or destroy real customer data.

---

## 2. Zero Fake Persistence (`T1` Blocker)

- **Anti-Pattern:** An endpoint returns `201 Created` or `200 OK` while actually writing uploaded files to local `/tmp`, storing records in a process-local `Map`/session/array, or returning a hardcoded stub object — silently losing all data on restart or horizontal scale-out!
- **Rule:** Never ship or mark a feature "done" with in-memory or ephemeral-disk persistence unless the requirement explicitly specifies an ephemeral cache. Every mutating endpoint MUST write to the real configured database / durable object store (S3/GCS/R2/persistent volume) and **prove durability end-to-end inside the real storage engine** in integration tests (not merely asserting the function returned `200 OK`).

---

## 3. Strict ORM / Database Entity Isolation (Zero DB Leakage)

- **Anti-Pattern:** `return await prisma.user.findUnique(...)` or `return db.query(User).get(id)` serialized directly as the HTTP response (Google AIP-121 explicitly warns against mirroring DB schemas 1:1 onto public APIs).
- **Four Failure Modes:**
  1. **Secret & Internal Leakage:** Automatically exposes `passwordHash`, `mfaSecret`, `internalNotes`, `stripeCustomerId`, or internal join keys whenever a column is added in a migration!
  2. **Accidental Breaking Changes (Ch 24):** Renaming or normalizing a DB column immediately breaks public API clients.
  3. **N+1 / Lazy-Loading Surprises:** ORM serializers accidentally trigger dozens of hidden lazy SQL queries or circular-reference JSON crashes.
  4. **Type Corruption:** Leaks raw SQL `BIGINT` / `DECIMAL` / naive `DATETIME` directly into JSON without Ch 5 wire formatting.
- **Rule:** Maintain strict 4-layer separation (`API Contract -> Domain -> Persistence Models -> Database`) and always map DB records through an explicit, allowlisted **Response DTO / Serializer** (`toUserResponseDto(row)`).

---

## 4. Aligning API Validation, DB Constraints & Defaults (Single Source of Truth)

### 4.1 API-to-DB Constraint Parity (`T1`)
- **Anti-Pattern:** API schema permits `username` up to 120 chars and omits uniqueness checks, while PostgreSQL has `VARCHAR(50) UNIQUE` — causing valid-looking API calls to explode with raw `500 Internal Server Error` (`DataError` / `IntegrityError`) instead of clean `400 Bad Request` or `409 Conflict`!
- **Rule:**
  1. Every DB constraint (`NOT NULL`, `VARCHAR(N)`, `CHECK`, `UNIQUE`, `FOREIGN KEY`) MUST have a matching API validation rule OR an explicit DB-error-to-API-error translator mapping SQLSTATE `23505` (unique violation) -> `409 Conflict`, `23503` (FK violation) -> `400`/`404`, `22001` (value too long) -> `400`.
  2. Never rely solely on app-level pre-checks for uniqueness (race condition under concurrency!): enforce **BOTH** API validation AND the database `UNIQUE` constraint, translating race-condition constraint violations into `409 Conflict` cleanly.

### 4.2 Single Ownership of Default Values
- **Anti-Pattern:** SQL migration sets `status DEFAULT 'active'`, while the API handler sets `status = req.status ?? 'pending'` — direct scripts, background jobs, and API calls create contradictory records!
- **Rule:** Declare explicitly where each default lives (prefer the domain/application constructor for business defaults and DB defaults only for infrastructure columns like `created_at = now()`, OR align them from one shared constant) and verify zero mismatch in migration tests.

---

## 5. Environment Separation, Real-Engine Test DBs & Seeding Discipline

### 5.1 Strict Environment Isolation & Real-Engine Parity (`T1` Blocker)
- **Hard Ban on Production DB in Dev/Test:** Integration tests and local dev MUST NEVER point at production (or shared staging) databases.
- **Ban Fake In-Memory Engine Substitution for DB Tests:** Testing a PostgreSQL/MySQL production API against an in-memory SQLite or JS mock DB hides real dialect bugs (`TIMESTAMPTZ`, partial unique indexes, `JSONB`, `FOR UPDATE` row locks, SQLSTATE codes, migrations). Run integration/contract tests against an **isolated instance of the same database engine used in production** (e.g., Testcontainers / ephemeral Docker Postgres).
- **Structural Safeguards:**
  1. Separate credentials, schemas/instances, and `.env.test` per environment.
  2. Startup guard in test runner: **abort immediately** if `DATABASE_URL` does not match an explicit local/test allowlist or if `NODE_ENV === "production"` / `APP_ENV === "production"`.
  3. Never share a single DB instance between dev and prod.

### 5.2 Complete Deterministic Scenario Seeding & Dedicated Reset Scripts
- **Incomplete Seeding Trap:** E2E tests seed 3 users and 1 order, missing real-world states and failing silently on empty lists or missing relations.
- **Mandatory Realistic Seed Coverage:** Deterministic, reproducible scenario factories covering:
  - Users across **distinct roles & tenants** (admin, member, restricted, disabled/suspended accounts).
  - Resources across **all lifecycle states** (draft, active, archived, soft-deleted, expired).
  - **Relational edge cases:** missing optional relations, dangling references, empty collections (`0` items), and **large collections** (triggering multi-page pagination!).
  - **Boundary / invalid-edge fixtures** for negative tests.
- **Dedicated Idempotent Reset Script (`db:reset`):** Every project with a `db:seed` script MUST also ship a non-production-guarded **`db:reset`** script (drop/truncate -> run migrations -> run seed) plus post-test cleanup.

### 5.3 Zero Test Fixtures / Mocks Inside Production Code (`T1`)
- **Anti-Pattern:** `if (process.env.NODE_ENV === "test") return mockUser;` or `const FAKE_COURSES = [...]` sitting inside real API route handlers or services.
- **Rule:** Isolate all fixtures, factories, and mocks strictly under `tests/` and inject test doubles via clean interfaces/DI (never `if (isTest)` branches inside production code!). Verify production bundles never import from `tests/`.

---

## 6. Audit Codes Covered by This Module

- `API-320` (Fake persistence: endpoint returns success while saving only in memory, session, `/tmp`, or stubs without real-storage verification)
- `API-321` (Database/ORM entity returned directly from API handler without explicit DTO mapping)
- `API-322` (API validation rules out of sync with DB constraints, or raw DB `IntegrityError`/`DataError` leaking as HTTP `500`)
- `API-323` (Conflicting default values defined independently in API code and DB schema)
- `API-324` (Tests or dev scripts can connect to production database, dev/prod share one DB, or integration tests substitute an incompatible in-memory DB engine for production SQL)
- `API-325` (Incomplete E2E seed data missing roles/states/empty/large/disabled scenarios, or missing idempotent DB reset script)
- `API-326` (Test fixtures, `if (isTest)` mock branches, or fake arrays embedded inside production API handlers)
