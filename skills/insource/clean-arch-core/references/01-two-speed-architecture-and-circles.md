# 01 - Two-Speed Clean Architecture: Policy, Level, and Coupling Balance

## 1. Why Classic 2017 Clean Architecture Needs Calibration for AI Agents

Robert C. Martin's foundational premise remains completely true in the agentic era:

> **The goal of software architecture is to minimize the effort required to build and maintain a system over its lifetime.**

Software provides two values: **behavior** (urgent) and **structure** (important). In AI-assisted engineering, poor structure compounds faster than in human-only teams for three documented reasons:

1. **Zero Cross-Session Memory:** Every new agent session wakes up without institutional memory of your architectural intent. If boundaries are not explicit in code layout and mechanically verified, agents follow local shortcuts.
2. **Architectural Contagion (Slop Amplification):** Agents treat existing repository files as canonical examples. One fat controller querying Prisma directly or one 12-file cargo-cult CRUD slice becomes the template replicated across the entire codebase.
3. **Context-Window Economics:** Mixing business policy with ORM queries, HTTP headers, and UI hooks forces every agent session to load huge slices of infrastructure just to reason about one business rule, raising token costs and error rates.

However, applying 2017 enterprise Java templates blindly causes the opposite failure (**Pole B: Cargo-Cult Slop**): excessive files, anemic entities, and pointless pass-through interfaces that inflate agent context and amplify code volume (empirical studies show naive multi-layer agent patterns can multiply code size dramatically without improving defect rates).

---

## 2. Policy and Level (Uncle Bob's Mathematical Backbone)

Every software system is a collection of policies transforming inputs into outputs. Architecture separates those policies by **why, how, and when they change**, and organizes them into a **Directed Acyclic Graph (DAG)** ordered by **Level**.

**Strict Definition of Level (Ch. 19):**

> **Level = distance from inputs and outputs.**

- **Higher-Level Policies:** Farthest from I/O (HTTP, UI, CLI, disks, queues, third-party APIs). Change rarely, for fundamental business reasons, and carry the highest economic value.
- **Lower-Level Policies (Details):** Closest to I/O. Change frequently and urgently for operational, visual, or vendor reasons.

**Data Flow != Dependency Direction:** In Uncle Bob's `Encrypt` example (`ReadChar -> Translate -> WriteChar`), data flows from input to output, yet **source-code dependencies must point strictly inward/upward toward `Translate`**. Never confuse runtime execution order with `import` direction.

---

## 3. Resolving the Core Industry Tension (Uncle Bob 2017 vs. OpenAI Harness 2026)

A serious architect must face a real disagreement in modern engineering literature:

- **Position A - Classic Clean Architecture (Uncle Bob, 2017):** `UseCases` NEVER import `Repositories` directly. Every persistence or external call crosses an inverted polymorphic `Port` interface defined in Circle 2.
- **Position B - Harness Engineering Forward-Only Layers (OpenAI, Feb 2026):** In a 1M+ LoC codebase written 100% by coding agents, OpenAI enforced strict linear forward-only layers per domain (`Types -> Config -> Repo -> Service -> Runtime -> UI`) with a single `Providers` entry for cross-cutting concerns. `Service` calls `Repo` directly because linear layering is simpler for agents to navigate and mechanically lint without interface indirection overhead.

### Resolution: Vlad Khononov's Coupling Balance + Functional Core / Imperative Shell

Vlad Khononov (*Balancing Coupling in Software Design*, 2024-2025) provides the exact mathematical tie-breaker. Decoupling is NOT an absolute virtue; unnecessary decoupling adds accidental complexity. Real coupling cost is the interaction of three dimensions:

```text
Coupling Pain = Integration Strength  x  Distance  x  Volatility
```

- **Integration Strength:** How much internal knowledge leaks across the boundary (Intrusive > Functional > Model > Contract).
- **Distance:** Organizational, module, or deployment separation between the two sides.
- **Volatility:** How frequently the depended-on component changes (or needs alternate implementations such as tests/vendors).

Combine Khononov's equation with Gary Bernhardt & Mark Seemann's **Functional Core, Imperative Shell** (which Seemann proved is structurally equivalent to Ports & Adapters when side effects are pushed to the boundary), and the disagreement resolves cleanly into **One Architecture with Two Speeds**:

| Boundary Type | Volatility & Swap Likelihood | Required Pattern | Why It Wins for AI Agents |
| :--- | :--- | :--- | :--- |
| **Circle 1: Functional Core (Domain)** | Core business invariants; must be 100% deterministic and testable at microsecond speed. | **Zero external dependencies.** Pure `decide()` transitions, immutable Entities/Value Objects, Domain Errors/Events. | Agents can edit and test complex business logic with zero DB, zero mocks, and tiny context windows. |
| **Circle 2 -> External Agency / Volatile I/O** *(Payments, Email, LLMs, Object Storage, Queues, Third-Party APIs, Clock, IDs, Multi-Backend Storage)* | **High Volatility** (vendors change APIs, rate-limit, fail in tests, or get swapped). | **Speed 1: Full Inverted Port (Uncle Bob DIP).** Narrow domain-named interface owned by Circle 2; outer Adapter implements it. | Isolates vendor churn to 1 adapter file; tests inject crisp in-memory fakes with zero network calls. |
| **Circle 2 -> Stable Internal Storage / Pure Read Queries** *(Single internal Postgres/SQLite schema, CQRS-Lite listings, reports)* | **Low Volatility** (the app's own primary database rarely swaps engines mid-life, though SQL details must stay out of Domain). | **Speed 2: Narrow Repo / Read Query Contract.** Thin boundary without ceremonial `IFoo` wrappers if only 1 DB engine exists - **strictly forbidding ORM types in Circle 1 and forbidding Driving->DB bypass on writes**. | Cuts Pole B boilerplate in half while preserving clean testing (via thin repo boundary or Testcontainers) and clean Domain isolation. |

**Note on Contract Modes:** `arch-contract.json` supports BOTH `"mode": "classic-clean"` (strict inward 4-circle DAG) and `"mode": "forward-layers"` (OpenAI's `types -> config -> repo -> service -> runtime -> ui` forward DAG + `providers` boundary). Pick one per repository and enforce it mechanically; never mix both styles inconsistently in the same repo.

---

## 4. Deep Anatomy of the Four Concentric Circles (Modern Polyglot View)

The four circles represent **policy levels**, not a mandate to write 2008 Java OOP classes or create exactly four top-level folders.

### Circle 1: Entities / Functional Core (Highest Level)

Encapsulates **Critical Business Rules** (rules that make or save money even if performed manually on paper) and **Critical Business Data**.

**Belongs here:**

- **Entities & Aggregates:** Identity + lifecycle state machines enforcing invariants (e.g., an `Order` cannot transition from `CANCELLED` to `SHIPPED`; a `Ledger` transfer must sum to zero).
- **Value Objects / Branded Types:** Immutable, self-validating primitives (`Money` in integer minor units, `EmailAddress`, `DateRange`, `SeatQuota`, `WorkspaceId`) making illegal states unrepresentable.
- **Pure Decision Policies (`decide`):** Pricing, discounts, eligibility, scheduling, conflict resolution, domain authorization predicates.
- **Domain Errors & Domain Events:** Plain semantic values (`InsufficientBalance`, `OrderAlreadyShipped`, `InvoiceSettled`) with zero HTTP status codes or framework imports.

**Polyglot Idiomatic Representations:**

| Language | Clean Idiomatic Core (Circle 1) | Anti-Pattern to Reject |
| :--- | :--- | :--- |
| **TypeScript** | Readonly structs + discriminated union states + pure transition functions (`cancelOrder(order, actor): Result<Order, OrderError>`), or compact class with private fields & factory constructors. | Mutable classes with 20 getters/setters; `@Entity()` TypeORM decorators; `import type` from `@prisma/client`. |
| **Python** | `@dataclass(frozen=True)` with `__post_init__` invariants + pure transition methods returning new instances or `Result`. | Inheriting from SQLAlchemy `DeclarativeBase`, Django `models.Model`, or FastAPI/Pydantic HTTP request models. |
| **Go** | Unexported struct fields + `NewOrder(...) (Order, error)` constructor + pure methods enforcing state transitions. | Public structs carrying `gorm:"..."` and `json:"..."` tags reused across domain, DB, and HTTP. |
| **Rust** | Newtypes (`struct MinorUnits(i64)`), typestate enums for valid transitions, zero `sqlx`/`axum`/`serde` coupling in the `domain` crate. | Putting `#[derive(sqlx::FromRow)]` on domain structs. |
| **C# / Java / Kotlin** | `record` / `sealed` hierarchies / private-setter Entities with static factory methods and typed `Result`. | Anemic EF Core / JPA entities passed straight to controllers. |

**The Anemic Entity Litmus Test:** If a file in `domain/` only declares raw data fields with zero invariant checks, zero validation, and zero behavior while all `if` branches live in Use Cases or Controllers, it is an **Anemic Domain Model**. Either pull the invariants into Circle 1 or downgrade the slice using the Decision Tree.

### Circle 2: Use Cases / Application Shell

Encapsulates **application-specific business rules** that exist because the system is automated ("orchestrating the dance of the Entities").

**Belongs here:**

- **One cohesive Use Case per actor intent:** `PlaceOrder`, `ApproveRefund`, `InviteMember`, `ExportStatement`. Never create a 1,500-line `OrderService` God Class mixing 20 actors.
- **Imperative Shell Sequence (Read -> Decide -> Act):**
  1. Receive plain Input Command + plain `Actor`.
  2. Fetch required state through Outbound Ports / Narrow Repo.
  3. Delegate pure business decisions and domain authorization to Circle 1 (`decide()`).
  4. Persist state changes (via `UnitOfWork` port when multi-aggregate atomicity is needed) and trigger side-effect Ports.
  5. Return a plain typed `Result<OutputDto, ApplicationError>`.
- **Outbound Port Interfaces:** Owned by Circle 2, written strictly in domain vocabulary.

### Circle 3: Interface Adapters & Providers Membrane

- **Driving (Inbound) Adapters:** HTTP routes, Next.js Server Actions, GraphQL/tRPC resolvers, CLI commands, webhook handlers, queue consumers. They **parse untrusted input at the boundary**, build Input Command + `Actor`, call Circle 2, and translate Results/Domain Errors to transport output. **Zero business logic.**
- **Driven (Outbound) Adapters:** SQL/Prisma/Drizzle/SQLAlchemy repositories, Stripe/LemonSqueezy billing, email/SMS, S3/R2 storage, LLM provider wrappers. They keep ORM schemas and SDK types strictly private and translate vendor exceptions into Domain/Port Errors.
- **Providers Boundary:** Cross-cutting capabilities (`AuthResolver`, `UnitOfWork`, `StructuredLogger`, `Metrics`, `FeatureFlags`) injected cleanly through Circle 2/3 contracts rather than read from globals.

**Modern Rule on Presenters / Output Ports:** Classic 2017 diagrams push every result through `OutputPort -> Presenter -> ViewModel`. For stateless JSON APIs, Server Actions, RPCs, and CLIs, **return a typed `Result` value directly** from the Use Case; the Driving Adapter maps it to HTTP/CLI output. Reserve explicit `OutputPort` / `Presenter` interfaces for **streaming/progressive output** (SSE, WebSockets, LLM token streams), **reactive desktop/mobile UI ViewModels**, or **multi-channel broadcasts**.

### Circle 4: Frameworks, Drivers & Composition Root (`Main`)

Circle 4 holds volatile frameworks/SDKs and **`Main`** - the single dirtiest, outermost plugin that reads environment config, instantiates concrete drivers/adapters, injects them into Circle 2, and starts the app. Because `Main` is a plugin, you can swap `MainProd`, `MainTest` (in-memory fakes), and `MainCli` without editing Circles 1-3.

---

## 5. Horizontal Policy Circles + Vertical Capability Slices

Avoid global horizontal dumping grounds (`src/entities/`, `src/usecases/`, `src/controllers/`, `src/repositories/` containing 60 unrelated domains). Instead, combine **vertical capability slices** at the top level with **horizontal policy circles** inside each slice:

```text
src/
  orders/
    domain/         # Circle 1: Order, Money, cancelOrder(), OrderError
    application/    # Circle 2: CancelOrder use case, OrderRepository port, PaymentGateway port
    adapters/
      http/         # Circle 3 Driving: route handler / Server Action + Zod/Pydantic parser
      db/           # Circle 3 Driven: private ORM schema + PostgresOrderRepository
      stripe/       # Circle 3 Driven: StripePaymentGateway
  billing/
    domain/
    application/
    adapters/
  shared/
    domain/         # Shared leaf Value Objects (Actor, Money, Result) - zero outgoing deps
    providers/      # Cross-cutting contracts (Clock, IdGenerator, UnitOfWork)
  main/             # Circle 4: Composition Root wiring everything together
```

**Why this dominates for AI Agents:** Editing the `orders` capability requires loading only `src/orders/*` plus `src/shared/domain/*` - preserving context locality while keeping strict inward-only dependencies verifiable per slice.
