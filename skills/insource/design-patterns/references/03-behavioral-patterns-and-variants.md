# Reference 03: Behavioral Patterns & Every Major Variant

Behavioral patterns govern algorithms, state transitions, communication topologies, and responsibility delegation across cooperating objects.

## Table of Contents
1. [Chain of Responsibility (Pure CoR vs. Middleware Pipeline)](#1-chain-of-responsibility-pure-cor-vs-middleware-pipeline)
2. [Command Pattern (5 Variants — Distinct from CQRS)](#2-command-pattern-5-variants--distinct-from-cqrs)
3. [Interpreter Pattern (and When to Graduate to Bytecode or a Real Parser)](#3-interpreter-pattern)
4. [Iterator Pattern (7 Variants Including GoF Cursor & Async Streams)](#4-iterator-pattern-7-variants)
5. [Mediator Pattern (3 Variants)](#5-mediator-pattern-3-variants)
6. [Memento Pattern (3 Variants)](#6-memento-pattern-3-variants)
7. [Observer Pattern (5 Variants + Lapsed Listener & Diamond Glitch Fixes)](#7-observer-pattern-5-variants--lapsed-listener--diamond-glitch-fixes)
8. [State Pattern (6 Variants — OOP, Entry/Exit, Table FSM, Typestate, HSM, Dual Intent/Actual)](#8-state-pattern-6-variants)
9. [Strategy Pattern (6 Variants — OOP to Policy Pipelines & Null Strategy)](#9-strategy-pattern-6-variants)
10. [Template Method Pattern (3 Variants Including C++ NVI & HOF)](#10-template-method-pattern-3-variants)
11. [Visitor Pattern (5 Variants & The Expression Problem)](#11-visitor-pattern-5-variants--the-expression-problem)
12. [Modern Behavioral Patterns (Specification, Parameter Object, Fluent Interface, Blackboard)](#12-modern-behavioral-patterns)

---

## 1. Chain of Responsibility (2 Major Variants)

* **Variant 1A — Pure CoR (GoF — First-Match Wins):** Each handler either claims and processes the request (halting propagation) or forwards it to `next` (UI event bubbling, tiered expense approvals `Manager -> Director -> VP`). Always terminate with a fallback handler so unclaimed requests don't disappear silently.
* **Variant 1B — Middleware / Intercepting Filter Pipeline (Onion Model):** Every handler executes pre-processing before calling `next(req)` and post-processing after `next(req)` returns, with short-circuit ability (e.g., Auth returning `401`). Standard in Express, ASP.NET Core, Starlette/FastAPI, Tower (Rust), and Go `http.Handler`.

---

## 2. Command Pattern (5 Variants — Distinct from CQRS)

**Intent:** Reify an operation and its arguments as an object to support queuing, scheduling, logging, auditing, macros, and undo/redo. *(Distinct from architectural CQRS in Ref 06 §4.)*

1. **Classic Execute/Undo Command (GoF):** Implements `execute()`, `undo()`, and `isReversible()` (so no-op actions don't pollute the undo stack).
2. **Macro / Atomic Batch Command:** Composite implementing the exact same `Command` interface; executes sub-commands in order and automatically calls `undo()` in reverse order on all completed steps if any step throws.
3. **Queued / Serializable Command (Job Queue):** Pure serializable data payload (no live receiver references) pushed to Redis/RabbitMQ/Celery for out-of-process worker execution.
4. **Command + Memento Hybrid:** Captures an opaque Memento snapshot before executing and restores it on `undo()`, eliminating fragile inverse-math bugs in complex operations.
5. **Functional Closure Command:** Plain closure `() => doc.save()` when neither undo nor serialization is needed.

---

## 3. Interpreter Pattern

Represents a tiny domain grammar as a Composite AST where each node (`Terminal`, `And`, `Or`, `Not`) implements `interpret(ctx)`.
* **Use when:** Grammar has <10–15 rules and speed is secondary (simple filter queries, feature-flag rules).
* **Graduate immediately when:** Grammar grows complex -> use a real parser (Pratt / Recursive Descent / ANTLR / Tree-sitter) or compile rules into a fast sandboxed **Bytecode VM** (Ref 09 §7).

---

## 4. Iterator Pattern (7 Variants)

1. **External (Pull) Iterator:** Client drives pacing (`next()`), enabling parallel lockstep iteration (`zip`) across multiple collections.
2. **Internal (Push) Iterator:** Collection drives traversal and calls a callback (`forEach`). Simpler for trees, harder to compare two trees side-by-side.
3. **Robust Iterator:** Survives concurrent insert/delete during traversal via snapshot copying, version counters (fail-fast `ConcurrentModificationException`), or notifying registered iterators on mutation.
4. **Null Iterator:** Degenerate leaf iterator (`isDone() == true`) simplifying Composite tree traversals.
5. **Cursor (GoF p.295):** Lightweight stateless position token passed *back* to the aggregate (`list.next(cursor)`), avoiding holding iterator references inside the collection.
6. **Generator (`yield`):** Language suspends local stack frame automatically (Python, JS/TS, C# `yield return`).
7. **Async Iterator (`async for` / `AsyncIterable` / Rust `Stream`):** Pulls pages/chunks lazily over async I/O.

---

## 5. Mediator Pattern (3 Variants)

Replaces an $M \times N$ colleague reference mesh with $M + N$ links through one coordinator:
1. **Hub Mediator (GoF):** Dialog controller coordinating widgets (`ListBox`, `Input`, `Button`).
2. **In-Process Request/Event Bus (MediatR style):** Typed `send(Command)` / `publish(Event)` routing controllers to handlers.
3. **Navigation Coordinator:** Manages multi-screen UI flow independently of views (Ref 05 §5).
* **Risk:** Keep business logic out of the Mediator or it metastasizes into an untestable **God Object**.

---

## 6. Memento Pattern (3 Variants)

1. **Opaque Narrow/Wide Interface (GoF):** Caretaker holds an opaque token; only Originator reads/writes internal state (`fileprivate`/friend/closure).
2. **Incremental / Delta Memento:** Stores compact diffs/patches rather than full deep clones (essential for large canvases, text buffers, or spreadsheets).
3. **Immutable Value Snapshot:** Frozen value records (`@dataclass(frozen=True)`, Rust `Clone`, Swift `struct`) act as natural zero-ceremony mementos.

---

## 7. Observer Pattern (5 Variants + Production Failure Fixes)

1. **Push Model:** Subject pushes full delta payload (`onPrice(price, delta)`).
2. **Pull Model:** Subject signals `onChange(subject)` and observers query only what they need.
3. **Weak-Reference / Scoped-Token Observer (Lapsed Listener Fix):** Strong observer references prevent garbage collection of closed UI views! Always use weak references (`WeakSet`) or explicit RAII subscription tokens (`Disposable` / `AnyCancellable` / `AbortSignal`).
4. **GoF `ChangeManager` (DAG Diamond-Glitch Fix — GoF p.333):** When `A` updates both `B` and `C`, and `C` also depends on `B`, naive Observer updates `C` *twice* (once with stale `B`—a "glitch"!). A `DAGChangeManager` (or modern topological **Reactive Signals** like Preact/Solid/Angular) evaluates dependents in topological order so `C` updates exactly once with consistent state.
5. **Pub/Sub Broker:** Fully decoupled `Many-to-Many` topics (in-process bus -> Kafka/NATS/SNS).

---

## 8. State Pattern (6 Variants)

Eliminates duplicated `switch (this.status)` blocks across methods:
1. **Classic OOP State Classes (GoF):** Each state class handles operations and transitions (either decentralized in state classes or centralized in Context).
2. **Stateless Flyweight States:** Share one immutable singleton per stateless state object to eliminate GC churn on transitions.
3. **State Entry/Exit Actions (`onEnter` / `onExit`):** Centralize side effects (start timer on entering `RetryWait`, cancel timer on exiting `RetryWait`) inside transition hooks so no incoming/outgoing path forgets cleanup!
4. **Declarative Transition Table (FSM):** When states don't need distinct method implementations, a `dict[Status, set[Status]]` transition map beats 6 classes.
5. **Compile-Time Typestate Pattern (Rust / TS / Python / Swift):** Distinct immutable types per phase (`DraftOrder -> PaidOrder -> ShippedOrder`) make illegal transitions a **compile-time error**.
6. **Hierarchical State Machine (HSM / Statecharts — XState):** Superstates share common transitions (`Active -> Playing | Paused` both inherit `onStop -> Idle`) and support **History States** (shallow/deep resume of previous substate).
*(For concurrent async systems, always separate **Intent State** from **Actual Runtime State**—see Ref 08 §2.)*

---

## 9. Strategy Pattern (6 Variants)

1. **Classic OOP Strategy (GoF):** Interface + concrete algorithm classes injected into Context.
2. **Functional Strategy:** First-class `Callable` / closure for stateless algorithms.
3. **Parameterized Strategy:** Normalizes strategies with mismatched config params (`window_size` vs `min, max`) into one uniform signature via closures, `functools.partial`, or frozen callable objects (`__call__`).
4. **Compile-Time Policy-Based Design (C++ Templates / Rust Generics):** Zero-cost monomorphized static dispatch (`Cache<LruEviction, NoLock>`).
5. **Composable Policy Pipeline:** Replaces $2^n$ boolean flags (`applyVip, applyHoliday, freeShip`) with an ordered list of composable transform functions.
6. **Null Strategy:** Combines Strategy + Null Object (`NoOpDiscount`, `IdentityTransform`) to eliminate `if (strategy != null)` checks.

---

## 10. Template Method Pattern (3 Variants)

1. **Classic Inheritance Template Method (GoF):** Base fixes invariant algorithm skeleton (`final`) calling abstract required steps and optional default hook methods.
2. **NVI Idiom (Non-Virtual Interface — Herb Sutter, C++):** Public non-virtual method enforces pre-conditions, locking, and post-conditions while delegating customization to `private` virtual hooks—subclasses can customize behavior but can *never* bypass base-class invariants!
3. **Functional Template Method (Higher-Order Function):** Plain function executes the fixed skeleton using injected step callbacks (`runPipeline(load, transform, save)`), avoiding inheritance entirely.

---

## 11. Visitor Pattern (5 Variants & The Expression Problem)

**The Expression Problem:**
* Methods on element classes -> Easy to add **new element types**, hard to add **new operations**.
* Classic Visitor -> Easy to add **new operations**, hard to add **new element types**.

1. **Classic Double-Dispatch Visitor (GoF):** `element.accept(v) -> v.visitConcrete(this)`.
2. **Hierarchical Visitor:** Splits each node visit into `visitEnter(node)` (returns `bool` to prune subtrees!) and `visitLeave(node)`—essential for indented XML/HTML rendering, scope entry/exit in compilers, and tree pruning.
3. **Acyclic Visitor (Robert C. Martin):** Breaks cyclic dependency between base `Visitor` and all concrete nodes using an empty marker base + one mini-interface per element type + safe runtime cast in `accept()`.
4. **Single-Dispatch / Multimethods (`@functools.singledispatch`, Julia/CLOS):** Registers handlers per type externally without touching element classes.
5. **Algebraic Sum Types + Exhaustive `match`:** Modern compiler-checked replacement in Rust, Swift, Kotlin (`sealed`), TypeScript, Java 21+, and Python 3.10+.

---

## 12. Modern Behavioral Patterns

* **Specification Pattern (Evans & Fowler):** Composable domain predicates (`isActive & (isVip | highSpender) & ~isBanned`) that both evaluate objects in memory and (in ORM expression trees) compile to SQL `WHERE` clauses.
* **Parameter Object:** Replaces 5+ co-occurring "Data Clump" arguments with a self-validating immutable record. *(Avoid Stamp Coupling: never pass a giant `AppContext` into a helper needing one ID.)*
* **Fluent Interface:** Domain-readable method chaining—prefer immutable copies (`replace`/`with`) so base queries stay reusable.
* **Blackboard Pattern:** Independent specialist heuristics/agents read and post partial hypotheses onto a shared workspace under a controller until convergence (compilers, speech recognition, multi-agent reasoning).

---

## 13. Polyglot Implementation Blueprints (State Typestate, Hierarchical Visitor, Atomic Command Batch & NVI)

### Rust — Compile-Time Typestate Pattern (Making Illegal Transitions Uncompilable)
```rust
struct Draft;
struct Finalized { issued_at: String }

struct Invoice<S> { id: String, cents: u64, state: S }

impl Invoice<Draft> {
    fn finalize(self, issued_at: String) -> Invoice<Finalized> {
        Invoice { id: self.id, cents: self.cents, state: Finalized { issued_at } }
    }
}
impl Invoice<Finalized> {
    fn send_email(&self) { /* Only callable on Finalized invoices — Draft won't compile! */ }
}
```

### C++ — Non-Virtual Interface (NVI Template Method Variant)
```cpp
class Exporter {
public:
    void exportData(const Data& d) {          // Non-virtual: enforces invariants
        validate(d);
        doWrite(d);                           // Private virtual hook
        auditLog(d);
    }
    virtual ~Exporter() = default;
private:
    virtual void doWrite(const Data& d) = 0;  // Subclasses customize without bypassing validate/audit
};
```

### Python — Atomic Composite Command (`Batch`) & Composable Specification
```python
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

class Command(Protocol):
    def execute(self) -> None: ...
    def undo(self) -> None: ...

@dataclass
class AtomicBatch:
    steps: list[Command] = field(default_factory=list)
    def execute(self) -> None:
        done: list[Command] = []
        try:
            for step in self.steps:
                step.execute()
                done.append(step)
        except Exception:
            for step in reversed(done):
                step.undo()
            raise
    def undo(self) -> None:
        for step in reversed(self.steps):
            step.undo()

class Spec[T]:
    def __init__(self, pred: Callable[[T], bool]) -> None: self._pred = pred
    def __call__(self, x: T) -> bool: return self._pred(x)
    def __and__(self, o: "Spec[T]") -> "Spec[T]": return Spec(lambda x: self(x) and o(x))
    def __or__(self, o: "Spec[T]") -> "Spec[T]":  return Spec(lambda x: self(x) or o(x))
    def __invert__(self) -> "Spec[T]":            return Spec(lambda x: not self(x))
```

### TypeScript — Onion Middleware Pipeline (Chain of Responsibility Variant 1B)
```ts
type Handler = (req: Request) => Promise<Response>;
type Middleware = (next: Handler) => Handler;

const withAuth: Middleware = (next) => async (req) =>
  req.headers.get("authorization") ? next(req) : new Response("Unauthorized", { status: 401 });

const compose = (core: Handler, ...mws: Middleware[]): Handler =>
  mws.reduceRight((acc, mw) => mw(acc), core);
```
