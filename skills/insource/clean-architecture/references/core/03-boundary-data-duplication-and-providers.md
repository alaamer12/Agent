# 03 - Boundary Data Contracts, Duplication, and the Providers Membrane

## 1. Parse, Don't Validate - At Every Boundary

A core insight uniting Uncle Bob (Ch. 18, 22) and OpenAI's 2026 *Harness Engineering* practice:

> **Do not probe untrusted external blobs deep inside business logic. Parse external data shapes at the boundary into clean, typed, immutable structures before they ever enter Circle 2.**

- **Allowed across boundaries:** Immutable structs, frozen dataclasses, plain readonly objects, primitives, and self-validating Domain Value Objects.
- **The Convenience Rule (Ch. 22):** Boundary data MUST be shaped for the **convenience of the inner circle**, never in the shape returned by SQL drivers, ORMs, HTTP frameworks, or vendor SDKs.

### The Data-Definition Side Rule (Ch. 18 - Boundary Anatomy)

Where does the boundary Data Structure (`<DS>`) live so dependencies always point inward?

- **Outer Calling Inner (Driving Adapter -> Use Case):** Define `InputCommand` and `OutputResult` on the **called (inner, Circle 2) side**. The outer Driving Adapter imports them.
- **Inner Calling Outer via Port (Use Case -> Outbound Port -> Driven Adapter):** Define `PortRequest` and `PortResponse` on the **calling (inner, Circle 2) side** alongside the Port interface. The outer Driven Adapter imports them.

**Universal Invariant:** In both directions, the boundary data definition lives on the **higher-level (inner)** side of the boundary line.

---

## 2. Five Objects Forbidden From Crossing Boundaries

| Forbidden Object | Typical Agent Shortcut | Real Architectural Damage |
| :--- | :--- | :--- |
| **ORM / ActiveRecord Models** *(Prisma, SQLAlchemy, EF, Mongoose)* | "Saves writing a 15-line mapper." | Couples domain policy to DB columns, nullability quirks, and lazy-loading SQL triggers; every migration breaks domain tests. |
| **Transport Objects** *(`NextRequest`, `FastAPI Request`, `FormData`, `Headers`, GraphQL `Context`)* | "Just forward `req` into the service." | Ties Use Cases to HTTP; prevents CLI/queue/webhook reuse; forces tests to mock fake HTTP servers. |
| **Raw Domain Entities Serialized to Public APIs** | `return Response.json(userEntity)` | Leaks internal fields (`passwordHash`, audit flags) and couples public API contracts to internal domain refactors. |
| **Raw Vendor SDK Objects** *(Stripe `Event`, AWS S3 response, OpenAI/Anthropic SDK objects)* | "Return the SDK result straight up." | Spreads vendor types across the repo; every major SDK upgrade causes multi-file breakage. |
| **Entity References Inside Request/Response DTOs** | "Request and Entity share fields." | Violates SRP/CCP (Ch. 20): API/UI shapes change for UI actors while Entities change for enterprise rules, producing tramp data and conditional hacks. |

---

## 3. True Duplication vs. Accidental Duplication (The Anti-DRY Trap)

Uncle Bob's distinction in Chapter 16 is critical because AI coding agents systematically commit **both** opposite duplication mistakes:

1. **Allowing True Duplication ("Bugs Deja-Vu"):** An agent adding a new endpoint copies an existing business rule (e.g., seat-quota math or refund eligibility) instead of reusing the Circle 1 policy because it did not check the architecture map. Later, one copy changes and the other silently rots. **Eliminate True Duplication ruthlessly.**
2. **Eliminating Accidental (False) Duplication:** An agent notices that `OrderDbRow`, `Order` (Domain Entity), and `OrderApiResponse` all have `{ id, totalCents, status, createdAt }` on Day 1, and merges them into one shared type to look "DRY". Six months later, DB adds soft-delete columns, API v1 must preserve a legacy string format, and Domain splits `status` into a strict state machine - now all three layers are welded together.

### The Evolution Litmus Test

Ask: **"If Actor A changes their requirement, MUST Actor B's structure change in exact lockstep every single time?"**

- **YES -> True Duplication.** Unify in Circle 1 (or a shared leaf domain policy).
- **NO -> Accidental Duplication.** Keep them separate; the apparent repetition is your architectural firewall.

---

## 4. The 3-Membrane Mapping Standard (Avoiding 4x Clone Bloat)

Separating accidental duplication across real boundaries does NOT justify Pole B clone bloat inside the same trust zone (`CreateOrderBody -> CreateOrderHttpDto -> CreateOrderInput -> CreateOrderCommand -> OrderProps`).

Enforce **only 3 real translation membranes**:

1. **Membrane 1 (Driving Edge): Untrusted Transport -> Circle 2 Input Command.** Parse/validate JSON, headers, and query params with Zod/Pydantic/Go validators in Circle 3; hand a clean plain Command + `Actor` to Circle 2.
2. **Membrane 2 (Driven Edge): Storage / Vendor Schema <-> Circle 1 Domain Entity.** Map DB rows and vendor SDK payloads privately inside the Driven Adapter file itself (co-locate the mapper with the adapter; never create a global `src/mappers/` dumping ground).
3. **Membrane 3 (Driving Edge): Circle 2 Output -> Public Transport Response.** Project Use Case output into an explicit serialized response shape in Circle 3.

**Zero-Mapper Zones (Eliminating Pole B):**

- **Between Circle 2 and Circle 1:** Do NOT invent an intermediate mapper layer. Use Cases construct and pass immutable Domain Value Objects (`Money`, `OrderId`, `EmailAddress`) directly.
- **On CQRS-Lite Read Paths:** Map DB rows directly to a flat `ReadDto` inside the Circle 3 Read Adapter in a single hop (skipping Circle 1 Entity hydration completely).

---

## 5. Cross-Cutting Concerns via the `Providers` Boundary

OpenAI's 2026 *Harness Engineering* study highlights a crucial lesson: cross-cutting concerns (auth, logging, telemetry, transactions, feature flags) are the #1 place where agents punch holes through layer boundaries via globals or middleware hacks. Route all cross-cutting concerns through an explicit **`Providers` boundary** (injected contracts owned by Circle 2 or `shared/providers/`):

### A. Atomic Transactions (`UnitOfWork` / `TransactionRunner`)

- **Violation:** Passing `tx: Prisma.TransactionClient` or `session: AsyncSession` into Circle 2 Use Cases.
- **Clean Provider Contract (Circle 2):**
  ```ts
  export interface TransactionRunner {
    run<T>(work: (ports: { orders: OrderRepo; ledger: LedgerRepo }) => Promise<T>): Promise<T>;
  }
  ```
  ```python
  # Same contract in Python - a Protocol the DB adapter satisfies
  class TransactionRunner(Protocol):
      async def run(self, work: Callable[[OrderRepo, LedgerRepo], Awaitable[T]]) -> T: ...
  ```
  ```go
  // Same contract in Go - the use case receives the tx-scoped ports
  type TransactionRunner interface {
      Run(ctx context.Context, work func(ports TxPorts) error) error
  }
  ```
  Circle 2 declares **what must be atomic** (application policy); Circle 3 implements **how the DB commits or rolls back** (detail).

### B. Authentication vs. Authorization

- **Authentication ("Who is calling?") -> Circle 3/4 Provider:** Middleware / session verifier resolves credentials into a plain, framework-free `Actor` value object (`{ kind: 'user', userId, workspaceId, roles } | { kind: 'service', serviceId }`) and passes `actor` into Circle 2.
- **Authorization ("Is this actor permitted to execute this action on this entity state?"):**
  - Coarse guards ("must be signed in") may live in Circle 3.
  - **Domain-state authorization** (e.g., "only an active workspace admin may revoke a member, and never the last owner") is **business policy** and MUST live in Circle 1/2 using `Actor` and Domain Entities.

### C. Validation Split (Syntactic vs. Invariant)

| Layer | Validation Responsibility | Example |
| :--- | :--- | :--- |
| **Circle 3 (Driving Adapter)** | Syntactic / structural parsing of untrusted transport input. | Body is valid JSON; `quantity` is integer `>= 1`; `email` is non-empty string. |
| **Circle 1 (Value Objects)** | Self-enforcing construction invariants (independent of transport). | Valid ISO-4217 currency; non-negative `Money`; `startDate <= endDate`. |
| **Circle 1 & 2 (Entities / Use Cases)** | Semantic / state-dependent business invariants. | Sufficient inventory; coupon valid for customer's tier; cannot cancel shipped order. |

*Note:* Circle 1 Value Objects still enforce their invariants even if Circle 3 already parsed the HTTP body, because Circle 2 can also be invoked from CLIs, background workers, webhooks, and unit tests.

### D. Observability (Logging, Metrics, Tracing)

- **Circle 1 (Entities):** Pure. Zero loggers injected. Express outcomes through return values, Domain Errors, and Domain Events.
- **Circle 2 (Use Cases):** Prefer an **outer Decorator / Execution Pipeline** in Circle 3/4 that logs use-case name, actor ID, duration, correlation ID, and success/error code uniformly. If mid-workflow business telemetry is genuinely needed, inject a minimal structured `Telemetry` / `Logger` Port - never import `pino`, `winston`, `structlog`, or OpenTelemetry SDKs into Circle 2.
