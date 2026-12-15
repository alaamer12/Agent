# Reference 12: Master Disambiguation, Polyglot Dissolution & Anti-Patterns

Patterns that share identical UML shapes often have opposite intents—and classic OOP patterns look radically different across modern paradigms. Use this file as the final tie-breaker during architecture reviews.

## Table of Contents
1. [Wrapper Patterns Disambiguated (Adapter vs. Decorator vs. Proxy vs. Facade vs. Bridge)](#1-wrapper-patterns-disambiguated)
2. [Creational Patterns Disambiguated](#2-creational-patterns-disambiguated)
3. [Behavioral & Event Patterns Disambiguated](#3-behavioral--event-patterns-disambiguated)
4. [Cross-Language Pattern Dissolution Matrix (4 Paradigm Families)](#4-cross-language-pattern-dissolution-matrix)
5. [Master Pattern Anti-Patterns & Failure-Mode Audit Catalog](#5-master-pattern-anti-patterns--failure-mode-audit-catalog)

---

## 1. Wrapper Patterns Disambiguated

| Pattern | Exposed Interface vs. Wrapped | Core Intent | Applied When? |
| :--- | :--- | :--- | :--- |
| **Adapter** | **Different** (translates B -> A) | Make an incompatible existing class fit an expected interface | Retroactively (legacy / 3rd-party integration) |
| **Decorator** | **Identical** (transparent enclosure) | Dynamically stack responsibilities onto one instance | Runtime client composition (`Compress(Encrypt(s))`) |
| **Proxy** | **Identical** (surrogate) | Control access, lazy lifecycle, locality, caching, locking | Interposed transparently (often owns subject lifecycle) |
| **Facade** | **Simplified & Higher-Level** | Hide an entire complex subsystem behind a clean boundary | Architectural boundary / Anti-Corruption Layer |
| **Bridge** | **Independent Abstraction Hierarchy** | Decouple Abstraction from Implementation ($M + N$ vs $M \times N$) | Designed **upfront** for two orthogonal axes of change |

---

## 2. Creational Patterns Disambiguated

| Pattern | Produces | Mechanism | Key Trade-Off |
| :--- | :--- | :--- | :--- |
| **Simple Factory** | One product from token | Single function / `switch` | Simple; adding types edits the factory switch |
| **Static Factory Method** | Named / cached instance | Static / `@classmethod` | Expressive names; cannot be overridden via polymorphism cleanly |
| **Factory Method** | One product via subclass hook | Inheritance override (`createX()`) | Open/Closed for new products; requires subclassing Creator |
| **Abstract Factory** | **Matched family** of products | Composition (injected kit) | Easy to add new *family*; hard to add new *product kind* |
| **Builder / Functional Options** | Complex object step-by-step | Fluent / Step / Director / Options | Isolates multi-step assembly & cross-field validation |
| **Prototype** | Clone of configured template | `.clone()` / copy | Avoids expensive init & factory hierarchies; deep-copy risks |

---

## 3. Behavioral & Event Patterns Disambiguated

* **Strategy vs. State vs. Bridge:**
  * *Strategy:* Interchangeable algorithms **unaware of each other**; client injects the choice.
  * *State:* Lifecycle phases **aware of successor transitions**; behavior shifts automatically on events.
  * *Bridge:* Separates two orthogonal structural hierarchies upfront.
* **Command vs. Strategy vs. Chain of Responsibility:**
  * *Strategy:* "How do we compute this?" (swappable algorithm).
  * *Command:* "What action was requested, and how do we queue/log/undo it?" (reified operation).
  * *Chain of Responsibility:* "Which handler(s) in a pipeline process this request?"
* **Observer vs. Pub/Sub vs. Mediator vs. Event Queue:**
  * *Observer:* Direct `1-to-Many` synchronous subscription (`Subject -> Observer`).
  * *Pub/Sub:* Decoupled `Many-to-Many` through a topic/broker (zero mutual awareness).
  * *Mediator:* Centralizes bidirectional coordination rules among heterogeneous peers.
  * *Event Queue:* Decouples producer & consumer in **time and thread** (supports coalescing).
* **Template Method vs. Strategy:** Template Method uses **inheritance** to vary *steps* inside a fixed skeleton; Strategy uses **composition** to swap the *entire* algorithm at runtime.
* **ECS vs. Composite vs. Flyweight:** Composite models recursive part-whole trees; Flyweight shares immutable state across OOP instances; ECS packs homogeneous components into flat SoA arrays for CPU cache locality.
* **Event Notification vs. ECST vs. Event Sourcing:** Notification sends a tiny ID signal; ECST replicates full state snapshots; Event Sourcing uses the event log itself as the primary database.

---

## 4. Cross-Language Pattern Dissolution Matrix

Never mechanically translate 1994 C++/Java UML into languages whose native constructs already embody the pattern:

| Classic Pattern | Static OOP (Java / C# / C++) | Dynamic / Gradual (Python / TS) | Systems / Modern (Rust / Go / Swift / Kotlin) |
| :--- | :--- | :--- | :--- |
| **Strategy** | Interface + concrete classes | First-class function / closure / `Callable` | Rust `Fn` trait / Go func type / Swift closure |
| **Singleton** | `enum` / Holder / DI Singleton | Module scope / `@lru_cache(1)` / DI | Rust `OnceLock` / Go `sync.Once` / Swift `static let` / DI |
| **Iterator** | `Iterator<T>` / `IEnumerable<T>` | Generator (`yield` / `function*`) | Rust `Iterator` / Go 1.23 `iter.Seq` / Swift `Sequence` |
| **Visitor** | Double-dispatch (or Java 21 `sealed switch`) | `@singledispatch` / `match` | **Exhaustive `match` / `switch` on Sum Type (`enum`/`sealed`)** |
| **Builder** | Fluent / Step Builder class | `@dataclass(kw_only=True)` / options object | Rust Builder / **Go Functional Options** / Kotlin/Swift default named args |
| **Factory** | Factory Method / Abstract Factory | Classes are callables (`dict[str, cls]`) | Factory functions / trait objects (`Box<dyn T>`) |
| **Decorator** | Wrapper class hierarchy | `@decorator` / HOF middleware | Go `http.Handler` middleware / Tower layers (Rust) |
| **State** | State classes / Table FSM | Table FSM / `Protocol` / Union types | **Rust Compile-Time Typestate (`Order<Paid>`)** / `enum` FSM |
| **Command** | `Command` class hierarchy | Closure (class only for undo/queue) | Enum messages (Elm / Actor style) |
| **Null Object** | `NullLogger` class | `NullLogger` or `T \| None` | **`Option<T>`** (Rust / Swift) / nullable types (Kotlin) |
| **RAII / Cleanup** | `IDisposable`/`using` / `try-with-resources` | `with` / `contextlib.ExitStack` | **Rust `Drop` trait** / Go `defer` / Swift `defer` |

---

## 5. Master Pattern Anti-Patterns & Failure-Mode Audit Catalog

| Anti-Pattern | Concrete Failure Mode | Corrective Action |
| :--- | :--- | :--- |
| **Patternitis (Over-Engineering)** | 10 interfaces & 4 layers for 150 lines of CRUD; slow feature velocity | Delete abstractions with 1 implementation & no I/O boundary; refactor when real change hurts |
| **Global Singleton Abuse** | Hidden coupling; flaky order-dependent unit tests | Use Constructor DI from a single Composition Root |
| **Service Locator** | `Container.resolve<T>()` inside business classes hides deps & crashes at runtime | Inject explicit interfaces in constructors; restrict container to Composition Root |
| **Captive Dependency** | `Singleton` captures a `Scoped` DB session -> cross-request corruption & crashes | Inject a scoped factory or downgrade consumer to `Scoped` |
| **Lapsed Listener Leak** | Observers never unsubscribe -> dead UI screens pinned in RAM forever | Weak references, RAII `Disposable`/`AnyCancellable`, or `AbortSignal` |
| **Observer Diamond Glitch** | Diamond DAG (`A->B->C`, `A->C`) updates `C` twice with inconsistent intermediate state | Topological `ChangeManager` or glitch-free Reactive Signals |
| **God Facade / God Mediator** | One 2,000-line coordinator absorbs all business logic | Split by bounded context; push domain invariants back into entities |
| **Dual-Write Consistency Bug** | `db.save()` + `broker.publish()` fails halfway -> permanent silent drift | Use **Transactional Outbox** (single local ACID commit + CDC/relay) + **Inbox** |
| **Unfenced Distributed Lock** | GC pause outlasts lock TTL -> zombie client corrupts newer writes | Require monotonic **Fencing Tokens** validated atomically by storage |
| **Retry Amplification Storm** | 3 retries across 3 hops = $27\times$ load spike finishing off degraded service | Enforce **Retry Budgets**, Full Jitter, Circuit Breakers, and single-layer retries |
| **Stale Async Mutation** | Out-of-order async completion overwrites newer focused item/state | Single owner + monotonic **Generation/Epoch Token** + cooperative cancellation |
| **Premature Event Sourcing / Microservices** | Operational drag (upcasting, snapshots, Sagas, tracing) before product-market fit | Start with a **Modular Monolith** + ACID DB + simple `audit_log` table |
| **Mock-Heavy Brittle Tests** | Mocking internal private helpers breaks tests on every valid refactor | Use **Functional Core / Imperative Shell**, **Humble Object**, and in-memory **Fakes** |
