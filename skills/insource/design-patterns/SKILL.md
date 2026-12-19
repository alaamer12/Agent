---
name: design-patterns
last_updated_at: 2026/12/17
description: >-
  Select, disambiguate, architect, implement, and audit software design patterns
  across classical and modern engineering (140+ patterns & variants): all 23 Gang
  of Four (GoF) patterns and every variant; Enterprise, DDD & Database Scaling
  patterns (Repository, UoW, Outbox, Sharding, Multi-Tenancy, Expand-Contract);
  UI & Frontend architectures (MVC, MVP, MVVM, MVI/UDF, VIPER, RIBs, Islands,
  Optimistic UI); System Architectures (Hexagonal, Clean, Vertical Slice,
  Modular Monolith, Cell-Based, CQRS, Event Sourcing); Enterprise Integration
  (EIP), Cloud & Resilience patterns (Circuit Breaker, Bulkhead, Hedged Requests,
  Retry Budget, Claim Check, Saga, Strangler Fig, Canary/Feature Flags);
  Concurrency, Parallelism & Resource Lifecycle patterns (RAII, Intent vs Actual
  FSM, Generation/Epoch Tokens, Fencing Tokens, Actor, Reactor/Proactor,
  Structured Concurrency); Game & Data-Oriented patterns (ECS, SoA, Spatial
  Partition, Dirty Flag, Double Buffer, Bytecode VM); Functional & AI Agent
  patterns (ADTs, Railway Result, Functional Core, Lenses, ReAct, Plan-Execute,
  Orchestrator-Workers, Guardrails); Testing & Security patterns (Meszaros Test
  Doubles, Humble Object, Contract Testing, PDP/PEP, Zero Trust). Use when
  designing systems, choosing pattern variants, refactoring coupled code,
  preventing failure modes, or reviewing architectures in any language.
license: MIT
compatibility: Language- and framework-agnostic (polyglot guidance spanning Static OOP, Dynamic/FP, and Systems/Ownership paradigms).
metadata:
  author: Engineering Editorial
  version: "2.0.0"
  domain: software-architecture
  scope: universal-design-patterns
---

# Universal Software Design Patterns & Architectural Mastery

Select the **simplest** pattern and narrowest **variant** that isolates the real axis of change hurting your system—never pay indirection, latency, or cognitive costs you have not earned.

## Foundational Engineering Laws (Non-Negotiable Defaults)

1. **Encapsulate What Varies:** Every pattern isolates *one* specific axis of change (creation, algorithm, lifecycle state, interface shape, platform, traversal, communication topology, data consistency, failure mode, or memory layout). Name the exact axis before selecting a pattern.
2. **Program to an Interface, Not an Implementation:** Depend on narrow abstractions (`interface`, `Protocol`, `trait`, `Callable`) owned by the consumer, not concrete vendor/infrastructure classes.
3. **Favor Composition & Delegation Over Inheritance:** Class inheritance ("white-box reuse") freezes structure at compile time and breaks encapsulation; composition ("black-box reuse") stays swappable at runtime and prevents $M \times N$ subclass explosions.
4. **Match Pattern Weight to Language Paradigm:** GoF patterns targeted C++98 and Smalltalk. In languages with first-class functions, sum types + exhaustive `match`, structural protocols, modules, or native actors (Python, TypeScript, Rust, Swift, Go, Kotlin), classic UML hierarchies often dissolve into 5 lines of idiomatic code. Preserve the **intent**, drop the Java 1.4 ceremony.
5. **Separate Intent From Actual State & Own Lifecycles Explicitly:** For stateful, concurrent, or distributed resources, define a **single owner**, separate desired *intent* state from observed *actual* runtime state, and guard every asynchronous transition with a monotonic **Generation/Epoch token** or **Fencing token**.
6. **Know Every Variant & Failure Mode:** Patterns are families with sharp trade-offs (*Factory* has 5 variants; *Builder* has 5; *Adapter* has 6; *Proxy* has 9; *State* spans OOP classes to compile-time Typestate; *Event-Driven* has 4 distinct semantics). Always challenge the chosen pattern with its concrete failure modes and exit criteria.

---

## Workflow Routing

Select the workflow matching the user's task:

- **Choosing a pattern or architecture for a new system/feature** -> **Workflow A: Multi-Pass Pattern Selection**.
- **Refactoring tightly coupled, conditional-heavy, or legacy code** -> **Workflow B: Smell-to-Pattern Refactoring**.
- **Comparing patterns, auditing lifecycles, or reviewing an architecture** -> **Workflow C: Deep Design & Failure-Mode Critique**.

### Workflow A: Multi-Pass Pattern Selection
1. **Separate concerns & name what varies:** Distinguish data model, creation, control flow, resource lifecycle, I/O boundaries, concurrency, and failure domains.
2. **Check native language dissolution first:** Consult Ref 12 §4 to verify whether a native feature (closure, sum type, `with`/RAII, module, channel) already solves the problem with zero boilerplate.
3. **Load only the relevant reference file(s)** from the [Reference Routing Table](#reference-routing-table).
4. **Pick the lightest viable variant:** e.g., Simple Factory before Abstract Factory; Table FSM before OOP State classes; Single-DB CQRS before Event Sourcing; Modular Monolith before Microservices; Deterministic LLM Chaining before an autonomous ReAct loop.
5. **Challenge your choice (Adversarial Check):** Ask *"Where does this pattern fail under rapid concurrent change, partial network failure, scale growth, or 2 years of team churn?"* Document explicit trade-offs and when to evolve or remove it.

### Workflow B: Smell-to-Pattern Refactoring
1. **Map the concrete smell to the right family:**
   - Scattered `if/switch` instantiating concrete classes -> **Factory Family** (Ref 01)
   - Telescoping 7+ argument constructors -> **Parameter Object** / **Builder** / **Functional Options** (Ref 01, 03)
   - $M \times N$ subclass explosion across two axes -> **Bridge** (Ref 02)
   - Subclass explosion combining optional features -> **Decorator** (Ref 02)
   - Third-party SDK types & errors leaking everywhere -> **Facade / ACL** or **Object Adapter** (Ref 02, 04)
   - Repeated `if (x != null)` checks -> **Null Object / Special Case** or **Option/Result** (Ref 02, 10)
   - Every method switches on `this.status` -> **State / Table FSM / Typestate** (Ref 03)
   - $2^n$ boolean flags or growing `if/elif` algorithm branches -> **Strategy / Composable Policy Pipeline** (Ref 03)
   - Many-to-many object reference mesh -> **Mediator / Event Bus** (Ref 03)
   - Massive ViewController / impossible UI flag states -> **MVVM / MVI (UDF) / VIPER** (Ref 05)
   - Business rules tangled with SQL & HTTP -> **Repository + Hexagonal / Vertical Slice / Functional Core** (Ref 04, 06, 10)
   - Cascading timeouts, dual-write bugs, or duplicate charges -> **Timeout + Retry Budget + Circuit Breaker + Bulkhead + Outbox/Inbox + Saga** (Ref 07)
   - Stale async callbacks mutating active state / resource leaks -> **Single Owner + Generation Token + Bounded Pool + RAII** (Ref 08)
   - Cache misses, $O(n^2)$ proximity loops, or redundant tree recalcs -> **ECS / SoA / Spatial Partition / Dirty Flag / Double Buffer** (Ref 09)
   - Brittle test suites with over-mocked internals -> **Humble Object + Fakes + Test Data Builder + Contract Tests** (Ref 11)
2. **Load the targeted reference** and apply the refactor incrementally without breaking public contracts.
3. **Audit against [Pattern Anti-Patterns Guardrails](#pattern-anti-patterns-guardrails)** and [assets/pattern-failure-modes-checklist.md](assets/pattern-failure-modes-checklist.md).

### Workflow C: Deep Design & Failure-Mode Critique
1. **Audit five dimensions:** (a) Axis of Change & Coupling, (b) Variant Appropriateness, (c) Ownership & Race/Failure Modes, (d) Language Idiomaticity, (e) Complexity Budget (Over-Engineering Risk).
2. **Consult [references/12-disambiguation-dissolution-and-antipatterns.md](references/12-disambiguation-dissolution-and-antipatterns.md)** for exact comparisons and anti-pattern diagnoses.
3. **Deliver structured output** using [assets/architecture-pattern-review-template.md](assets/architecture-pattern-review-template.md) and [assets/pattern-failure-modes-checklist.md](assets/pattern-failure-modes-checklist.md).

---

## Reference Routing Table (Load On Demand)

Every pattern family has **one authoritative reference file** (zero duplication across files; all files live one level deep under `references/`):

| Domain / Pattern Family | Authoritative Reference File |
| :--- | :--- |
| **Creational Patterns & All Variants:** Factory Family (Simple, Static Factory, GoF Factory Method w/ 4 sub-variants, Abstract Factory w/ 3 sub-variants, Registry Factory), Builder (Director, Fluent, Step/Staged, Immutable, Go Functional Options), Prototype (Shallow/Deep, Registry, CoW), Singleton & Controlled Instances (Eager, DCL, Holder/Enum, Module, GoF Subclass Registry, Monostate/Borg, Multiton, DI Lifetimes & Captive Dependency bug), Object Pool | [references/01-creational-patterns-and-variants.md](references/01-creational-patterns-and-variants.md) |
| **Structural Patterns & All Variants:** Adapter (Object, Class, Two-Way, Pluggable, Default/Interface, Function), Bridge (Classic, Pimpl, Degenerate/Port, Functional), Composite (Transparent vs Type-Safe, Parent-Ref, Dirty-Cached), Decorator (OOP Wrapper, Functional `@decorator`, Middleware), Facade (Opaque vs Transparent, ACL, Service Layer, BFF), Flyweight (Intrinsic/Extrinsic, Interning, Unshared), Proxy (Virtual, Protection, Remote, Caching, Logging, Smart Ref, CoW, Firewall, Synchronization), Null Object / Special Case, Type Object, Twin, Private Class Data, Extension Object, Marker Interface | [references/02-structural-patterns-and-variants.md](references/02-structural-patterns-and-variants.md) |
| **Behavioral Patterns & All Variants:** Chain of Responsibility (Pure vs Middleware Pipeline), Command (Classic, Macro/Batch Rollback, Queued, Command+Memento, Closure), Interpreter (vs real parser & Bytecode), Iterator (External, Internal, Robust, Null, Cursor, Generator, Async), Mediator (Hub, Event Bus/MediatR, Coordinator), Memento (Opaque, Delta, Immutable Snapshot), Observer (Push/Pull, WeakRef/Lapsed Listener fix, GoF ChangeManager DAG Glitch fix, Pub/Sub, Reactive Signals), State (OOP, Flyweight, Entry/Exit, Table FSM, Compile-Time Typestate, HSM/History States), Strategy (OOP, Functional, Parameterized, Compile-Time Policy, Policy Pipeline, Null Strategy), Template Method (OOP Hook, C++ NVI, HOF), Visitor (Double-Dispatch, Hierarchical Enter/Leave, Acyclic, `@singledispatch`, Sum-Type Match), Specification, Parameter Object, Fluent Interface, Blackboard | [references/03-behavioral-patterns-and-variants.md](references/03-behavioral-patterns-and-variants.md) |
| **Enterprise, DDD, Persistence & Database Scaling:** Repository (Domain vs Generic), Unit of Work, Data Mapper vs Active Record, Table/Row Data Gateway, DTO, Identity Map, 4 Lazy Load variants + N+1 trap, Optimistic vs Pessimistic Offline Lock, DDD Tactical (Value Object, Entity, Aggregate, Domain Service, Domain Events, ACL), Database Scaling (Sharding/Consistent Hashing, Replication Quorums, Multi-Tenancy Silo/Bridge/Pool, WAL/LSM, Bloom Filter, Expand-and-Contract Zero-Downtime Migrations) | [references/04-domain-enterprise-and-persistence.md](references/04-domain-enterprise-and-persistence.md) |
| **UI, Mobile & Modern Frontend Architectures:** MVC (Smalltalk vs Web), MVP (Passive View vs Supervising Controller), MVVM, MVI / UDF (Elm, TCA, Compose), VIPER + MVVM-C Coordinator + RIBs, Flux/Redux + Server-State Separation (TanStack Query), Modern Frontend & Component Patterns (Islands, RSC/Streaming SSR, Optimistic UI w/ Rollback, Compound Components, Headless Primitives, Controlled vs Uncontrolled, UI Statecharts) | [references/05-ui-frontend-and-presentation-architectures.md](references/05-ui-frontend-and-presentation-architectures.md) |
| **System & Application Architectures:** Layered, Hexagonal (Ports & Adapters), Onion, Clean Architecture, Vertical Slice Architecture, Modular Monolith vs Microservices, Cell-Based Architecture, CQRS (Single-DB vs Dual-Store + Read-Your-Own-Writes), Event Sourcing (Projections, Snapshots, Upcasting, Crypto-Shredding), Microkernel (Plugin), Pipes & Filters, Event-Driven (Fowler's 4 Distinctions: Notification, ECST, Event Sourcing, CQRS; Choreography vs Orchestration), DIP / DI & Composition Root vs Service Locator | [references/06-system-and-application-architectures.md](references/06-system-and-application-architectures.md) |
| **Messaging (EIP), Cloud, API & Resilience Patterns:** Resilience (Timeout/Deadline, Retry w/ Full Jitter & Retry Budgets, Hedged Requests, Circuit Breaker, Bulkhead, Rate Limiter, Load Shedding, Health Probes), Distributed Caching (4 strategies + Singleflight stampede defense), EIP Messaging (Content-Based Router, Splitter/Aggregator, Scatter-Gather, Claim Check, Correlation ID, Wire Tap, Outbox/CDC, Inbox/Idempotent Consumer, Competing Consumers, DLQ), Saga, Strangler Fig & Branch by Abstraction, Progressive Delivery (Blue-Green, Canary, 4 Feature Flag types, Dark Launch), API Patterns (Cursor/Keyset Pagination, Async 202 Request-Reply, Sidecar, Ambassador, Gateway, BFF) | [references/07-messaging-eip-cloud-and-resilience.md](references/07-messaging-eip-cloud-and-resilience.md) |
| **Concurrency, Parallelism & Resource Lifecycle Patterns:** Golden Concurrency Hierarchy, Lifecycle & Ownership (RAII, Single Owner, Intent vs Actual Dual FSM, Generation/Epoch Race Guard, Cooperative Cancellation, Bounded Preparation/Recycling Window, Fencing Tokens & Distributed Leases, Two-Phase Termination), Classic Concurrency (Active Object, Monitor, Producer-Consumer w/ Backpressure, RWLock/RCU, Thread Pool, Fork-Join/Work-Stealing, Event Loop, Reactor vs Proactor, Half-Sync/Half-Async, Leader-Followers, Actor Model + Reentrancy, Structured Concurrency, DCL/Balking/Guarded Suspension/TLS) + Failure-Modes Table | [references/08-concurrency-parallelism-and-lifecycle.md](references/08-concurrency-parallelism-and-lifecycle.md) |
| **Game, Real-Time & Data-Oriented Patterns:** Entity–Component–System (ECS), Data Locality (SoA vs AoS), Game Loop (Fixed Timestep + Render Interpolation), Double Buffer, Dirty Flag, Event Queue (w/ Coalescing), Spatial Partition (Quadtree, Spatial Hash Grid, BVH), Bytecode VM (safe data-driven behavior), Subclass Sandbox, Memory Arenas / Bump & Slab Allocators | [references/09-game-performance-and-data-oriented-patterns.md](references/09-game-performance-and-data-oriented-patterns.md) |
| **Functional, Type-Driven & AI Agent Patterns:** ADTs (Sum/Product) & Exhaustive Match, Result/Either/Option (Railway-Oriented Programming), Parse Don't Validate, Functional Core / Imperative Shell (Dependency Rejection), Typeclasses/Traits/Protocols, Functor/Applicative/Monad demystified, Optics/Lenses, Persistent Immutable Structures, Transducers, Trampolining; **10 Production AI Agent Patterns:** Prompt Chaining, Routing, Parallelization, Evaluator-Optimizer, ReAct, Plan-and-Execute, Orchestrator-Workers, Guardrail Pipeline, HITL Interrupt Gate, Hierarchical Memory + Agent Failure Modes | [references/10-functional-type-driven-and-ai-agent-patterns.md](references/10-functional-type-driven-and-ai-agent-patterns.md) |
| **Testing & Security Design Patterns:** Testing (Meszaros Test Double Taxonomy: Dummy/Stub/Spy/Mock/Fake, Humble Object, Object Mother, Test Data Builder, Golden Master/Approval, Consumer-Driven Contract Testing, Page Object & Screenplay, Property-Based & Mutation Testing); Security (Zero Trust, Defense in Depth, Least Privilege/Capabilities, PDP/PEP ABAC/ReBAC, BFF OAuth Token Handler, Injection-Safe Parameterization/Templates, Secret Rotation & Tamper-Evident Audit) | [references/11-testing-and-security-design-patterns.md](references/11-testing-and-security-design-patterns.md) |
| **Disambiguation, Polyglot Dissolution & Anti-Patterns:** Master Comparison Matrices (Wrappers, Creational, Behavioral, Event-Driven, Concurrency, UI), Cross-Language Pattern Dissolution (Java/C# vs Python/TS vs Rust/Go vs Swift/Kotlin), Pattern Evolution Pathways, and Anti-Patterns Audit Catalog | [references/12-disambiguation-dissolution-and-antipatterns.md](references/12-disambiguation-dissolution-and-antipatterns.md) |

---

## Pattern Anti-Patterns Guardrails (Never Recommend Blindly)

* **Patternitis (Resume-Driven Indirection):** Never invent an interface + factory + 4-layer architecture for a single-implementation CRUD feature with no real axis of change.
* **Singleton & Service Locator Abuse:** Never hide dependencies behind `Service.getInstance()` or `Container.resolve<T>()` when Constructor Injection from a Composition Root keeps wiring explicit and testable.
* **Captive Dependency Bug:** Never inject a short-lived `Scoped` dependency (e.g., per-request DB session) into a `Singleton` service—it pins the session open across requests and corrupts state.
* **Lapsed Listener & Diamond Glitch Bugs:** In Observer graphs, always manage subscription lifetimes (weak refs / `Disposable`) and guard against inconsistent intermediate updates in diamond graphs (`A -> B -> C` and `A -> C`).
* **Dual-Write & Unfenced Lock Bugs:** Never write to a DB and publish to a broker in separate non-atomic calls (use **Transactional Outbox**), and never rely on a distributed lock without **Fencing Tokens** to reject zombie writers.
* **Stale Async Mutation:** Never let an out-of-order async completion overwrite newly focused/active state—always guard with a monotonic **Generation/Epoch token** + cooperative cancellation.
* **Premature Distributed Complexity:** Never adopt Event Sourcing, Dual-DB CQRS, or Microservices Sagas when a Modular Monolith + ACID database + audit log satisfies actual business scale.
