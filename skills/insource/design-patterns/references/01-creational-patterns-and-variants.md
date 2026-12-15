# Reference 01: Creational Patterns & Every Major Variant

Creational patterns decouple a system from *which* concrete classes get instantiated, *how* complex graphs are assembled, and *when* instances are allocated or reused.

## Table of Contents
1. [The Factory Family (5 Distinct Variants)](#1-the-factory-family-5-distinct-variants)
2. [Builder Pattern (5 Distinct Variants — Including Go Functional Options)](#2-builder-pattern-5-distinct-variants--including-go-functional-options)
3. [Prototype Pattern (3 Variants)](#3-prototype-pattern-3-variants)
4. [Singleton, Controlled Instances & DI Lifetimes (8 Variants + Captive Dependency Bug)](#4-singleton-controlled-instances--di-lifetimes-8-variants--captive-dependency-bug)
5. [Object Pool Pattern](#5-object-pool-pattern)
6. [Creational Pattern Selection & Evolution Matrix](#6-creational-pattern-selection--evolution-matrix)
7. [Polyglot Implementation Skeletons](#7-polyglot-implementation-skeletons)

---

## 1. The Factory Family (5 Distinct Variants)

Developers routinely collapse five distinct creation idioms under the vague word "Factory." Pick the narrowest variant matching your axis of change:

### Variant 1A: Simple Factory (Not Formal GoF, Universally Practical)
* **Problem:** Callers repeat `if type == "csv" { new CsvParser() } else if ...` everywhere.
* **Fix:** One dedicated function/method owns the creation switch and returns the interface.
* **Trade-off:** Centralizes `new`, but adding a product edits the factory switch (violates strict OCP unless paired with a registry).

### Variant 1B: Static Factory Method (Named Constructor — Joshua Bloch)
* **Problem:** Constructors share the class name (`Point(x, y)` vs `Point(r, theta)` collide), cannot return subtypes, and always allocate a fresh instance.
* **Fix:** Named static/`@classmethod` constructors (`Point.fromPolar(r, theta)`, `Color.fromHex("#0f766e")`, `Boolean.valueOf(b)`) clarify intent, enable caching/flyweight returns, and return polymorphic subtypes.

### Variant 1C: GoF Factory Method ("Virtual Constructor")
* **Problem:** A framework/base class defines a reusable workflow (`planDelivery()`, `newDocument()`) but cannot know which concrete product subclass (`Truck` vs `Ship`) an application subclass needs.
* **Fix:** Declare an overridable factory method (`createTransport()`) invoked by the base workflow; subclasses override it.
* **Four GoF Sub-Variants:**
  1. **Abstract Creator:** Base declares abstract `createProduct()` (no default; subclasses must implement).
  2. **Concrete Creator with Default:** Base returns a sensible default product; subclasses override selectively.
  3. **Parameterized Factory Method:** `create(productId)` selects among multiple products; subclasses override specific IDs and delegate the rest to `super.create(id)`.
  4. **Generic/Template Creator (C++/Java/C#):** `StandardCreator<TProduct>` eliminates creating one Creator subclass per product.
* **Critical Pitfall:** Never call an overridable factory method inside a base class constructor (subclass state is uninitialized in C++/Java/C#—use lazy initialization on first access instead).

### Variant 1D: GoF Abstract Factory ("Kit")
* **Problem:** Creating **matched families of cooperating products** (macOS `Button` + `Checkbox` + `Menu` vs Windows; 4K `VideoEncoder` + `WAVAudioEncoder` vs 720p + `AAC`) where mixing families is a bug.
* **Fix:** One factory interface declares creation operations for every product in the family; concrete factories produce one consistent family.
* **Three GoF Sub-Variants:**
  1. **Subclass-per-Family Factory:** `MacGuiFactory`, `WinGuiFactory`.
  2. **Prototype-Based Abstract Factory:** One concrete factory stores a catalog of prototype instances and clones them—eliminates one factory subclass per family.
  3. **First-Class Class Bundle (Dynamic/FP Languages):** Store a struct/dict of constructors (`ExporterBundle(FastVideo, AACAudio)`) instead of a factory class hierarchy.
* **Core Trade-Off:** Adding a **new family** (`LinuxGuiFactory`) = zero client changes. Adding a **new product kind** (`createTooltip()`) = breaks the `AbstractFactory` interface and forces editing *every* concrete factory!

### Variant 1E: Registry / Self-Registering Factory (Open/Closed Plugin Factory)
* **Problem:** Simple Factory switches grow forever and cause merge conflicts across teams.
* **Fix:** Maintain a map `dict[Key, Constructor]` where plugins self-register via decorators, `__init_subclass__`, or package entry points (`importlib.metadata.entry_points`, Rust `inventory`).
* **Watch-Out:** Registration via module import side-effects silently misses plugins whose modules were never imported—enforce explicit discovery at startup.

---

## 2. Builder Pattern (5 Distinct Variants)

**Problem:** Complex objects have many optional parameters (telescoping constructors), require ordered multi-step assembly with cross-field validation, or need one parsing/construction algorithm to yield completely different representations.

| Variant | Mechanism | Best For | Pitfall to Watch |
| :--- | :--- | :--- | :--- |
| **2A. Classic GoF Builder (+ Director)** | `Director` (e.g., `RtfParser`) drives abstract `Builder` (`AsciiBuilder`, `HtmlBuilder`, `CountingBuilder`) | Same construction algorithm producing unrelated output types (products need not share a base class!) | Overkill if there is only one representation |
| **2B. Fluent / Bloch Builder** | Chainable setters returning `this`/`Self`, validated in `.build()` | Java/C#/C++ classes with 5+ optional fields lacking named arguments | Missing required fields only caught at runtime |
| **2C. Step / Staged Builder** | Each method returns a narrow interface exposing *only* the next required step (`HostStep -> PortStep -> BuildStep`) | Mission-critical configs where incomplete construction must be a **compile-time error** | Extra interface definitions per required step |
| **2D. Immutable / Persistent Builder** | Every chainable step returns a **fresh copy** (`dataclasses.replace`, C# `with`, Rust struct update) | Reusable base templates (`baseQuery.where(...)`) & thread-safe chaining | Slight allocation cost per step (negligible outside hot loops) |
| **2E. Functional Options (Go — Rob Pike)** | Variadic option functions `NewServer(addr, WithPort(8080), WithTLS(cfg))` | Languages without optional/named parameters (Go, C) needing clean extensible APIs | Option ordering conflicts if two options touch the same field |

---

## 3. Prototype Pattern (3 Variants)

**Problem:** Creating instances from scratch is expensive (disk/network/DB load, heavy parsing) or you need to define new object configurations dynamically at runtime without subclassing.

1. **Direct Cloneable Prototype (Shallow vs. Deep Copy):** Implements `clone()`. Explicitly choose shallow copy (shares immutable refs) vs. deep copy (clones mutable nested graphs, handling circular references).
2. **Prototype Registry / Manager:** Keyed catalog (`registry.clone("orc_archer")`) lets clients add, replace, and clone templates dynamically at runtime.
3. **Copy-on-Write (CoW) Prototype:** Clones share immutable backing buffers until a mutation triggers a lazy copy—combines Prototype speed with Flyweight memory savings.

**When NOT to use:** Cheap value constructors, or objects owning uncopyable OS handles (open sockets, file descriptors, mutexes).

---

## 4. Singleton, Controlled Instances & DI Lifetimes (8 Variants)

**Warning:** Classic GoF Singleton is **disguised global mutable state**—it hides dependencies, causes order-dependent test leaks, and couples callers to `Class.getInstance()`. Prefer **DI-Scoped Singleton (4H)** for services.

| Variant | Mechanism | Key Pros / Cons |
| :--- | :--- | :--- |
| **4A. Eager Singleton** | Created at class/module load | Automatically thread-safe; pays startup cost even if unused |
| **4B. Lazy Double-Checked Locking** | Unlocked check -> lock -> re-check -> init with `volatile`/atomic acquire-release barrier | Fast lazy init; **broken in C++/Java without memory barriers!** |
| **4C. Holder / Enum / `static let` / `OnceLock`** | Runtime-guaranteed lazy thread-safe init (Java Enum/Bill Pugh Holder, Swift `static let`, Rust `OnceLock`, Go `sync.Once`) | Safest classic singleton; Java `enum` also resists reflection & serialization bypasses |
| **4D. Module Singleton (Python / JS / Go)** | Modules load once and cache in runtime module table | Zero boilerplate; never do heavy network/DB I/O at import time |
| **4E. Subclassable Singleton Registry (GoF p.148)** | Base `Singleton` looks up concrete subclass by env var in a registry | Allows swapping Singleton subclass at runtime without editing base code |
| **4F. Monostate (Borg Pattern)** | Multiple instances share one backing state structure | Preserves regular `new` syntax & polymorphism, but still shares global state |
| **4G. Multiton (Keyed Singleton)** | Bounded map of `key -> single instance` (e.g., 1 DB pool per tenant/region) | Controlled cardinality; guard against unbounded key memory leaks |
| **4H. DI-Scoped Singleton (Modern Best)** | Plain class instantiated **once** in Composition Root and injected | **Preferred:** explicit dependencies, zero global state, trivial fake injection |

### Critical DI Lifetime Trap: The Captive Dependency Bug
In DI containers (ASP.NET Core, Spring, FastAPI, NestJS), dependencies have three lifetimes:
* **Transient:** New instance every time requested.
* **Scoped:** One instance per HTTP request / unit of work.
* **Singleton:** One instance for the entire process lifetime.
* **Captive Dependency Bug:** Injecting a `Scoped` service (like a per-request DB transaction or `CurrentUser`) into a `Singleton` service permanently captures that first request's scoped object inside the singleton—causing cross-user data leaks and closed-connection crashes! Always inject a **Factory (`Func<IScoped>`)** or lower the consumer's lifetime to `Scoped`.

---

## 5. Object Pool Pattern

**Problem:** Allocating and tearing down stateful resources (DB connections, TCP sockets, GPU buffers, worker threads, heavy regex/XML parsers) causes unacceptable latency spikes or GC pauses.
**Fix:** Bounded pool with `acquire()` / `release()` wrapped in scoped RAII (`with` / `using` / `defer`), explicit **state scrubbing** before returning to pool, health checks on checkout (discard dead DB connections!), and **max-pool backpressure / acquire timeout** to prevent exhaustion deadlocks.
**When NOT to use:** Ordinary short-lived heap objects—modern generational GCs beat synchronized pools.

---

## 6. Creational Pattern Selection & Evolution Matrix

| Pattern | Axis That Varies | Complexity | Typical Evolution |
| :--- | :--- | :---: | :--- |
| **Simple / Static Factory** | Concrete class or construction semantics | Very Low | Starting point -> graduate to Registry or Factory Method |
| **Factory Method** | Subclass hook for one product | Low–Med | Often inside Template Method -> graduate to Abstract Factory / Prototype |
| **Abstract Factory** | Matched family of cooperating products | Medium | Pair with Prototype or class registry to avoid factory subclass bloat |
| **Builder / Functional Options** | Step-by-step assembly / representation | Medium | Start with named/keyword args -> graduate to Step/Immutable Builder |
| **Prototype** | Runtime-configured templates / expensive init | Low–Med | Alternative to parallel Factory Method hierarchies |
| **DI-Scoped Singleton** | Shared single lifecycle | Low | Always prefer over global `getInstance()` |
| **Object Pool** | Reuse of scarce expensive handles | Medium | Mandatory for DB/HTTP connections; avoid for cheap objects |

---

## 7. Polyglot Implementation Skeletons

### Go — Functional Options Pattern (Builder Variant 2E)
```go
type ServerConfig struct { Host string; Port int; TimeoutSec int }
type Option func(*ServerConfig)

func WithPort(p int) Option       { return func(c *ServerConfig) { c.Port = p } }
func WithTimeout(s int) Option    { return func(c *ServerConfig) { c.TimeoutSec = s } }

func NewServer(host string, opts ...Option) *ServerConfig {
    cfg := &ServerConfig{Host: host, Port: 8080, TimeoutSec: 30}
    for _, opt := range opts { opt(cfg) }
    return cfg
}
// srv := NewServer("0.0.0.0", WithPort(443), WithTimeout(10))
```

### TypeScript — Compile-Time Step Builder (Variant 2C)
```typescript
interface HostStep  { host(h: string): PortStep; }
interface PortStep  { port(p: number): FinalStep; }
interface FinalStep { tls(on: boolean): FinalStep; build(): { host: string; port: number; tls: boolean }; }

class ServerBuilder implements HostStep, PortStep, FinalStep {
  private _host = ""; private _port = 0; private _tls = true;
  private constructor() {}
  static create(): HostStep { return new ServerBuilder(); }
  host(h: string): PortStep  { this._host = h; return this; }
  port(p: number): FinalStep { this._port = p; return this; }
  tls(on: boolean): FinalStep { this._tls = on; return this; }
  build() { return { host: this._host, port: this._port, tls: this._tls }; }
}
// ServerBuilder.create().build() -> Compile Error! Must call .host().port() first.
```

### Python — Scoped Object Pool with Mandatory Scrubbing
```python
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager

class ObjectPool[T]:
    def __init__(self, factory: Callable[[], T], scrub: Callable[[T], None], *, max_idle: int = 16) -> None:
        self._factory, self._scrub, self._max_idle = factory, scrub, max_idle
        self._idle: deque[T] = deque()

    @contextmanager
    def checkout(self) -> Iterator[T]:
        item = self._idle.popleft() if self._idle else self._factory()
        try:
            yield item
        finally:
            self._scrub(item)  # Prevent stale state leaking to next borrower!
            if len(self._idle) < self._max_idle:
                self._idle.append(item)
```
