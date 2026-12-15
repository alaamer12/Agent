# Reference 02: Structural Patterns & Every Major Variant

Structural patterns govern how classes and objects compose into resilient boundaries, trees, wrappers, and memory-efficient structures.

## Table of Contents
1. [Adapter Pattern (6 Distinct Variants)](#1-adapter-pattern-6-distinct-variants)
2. [Bridge Pattern (4 Variants)](#2-bridge-pattern-4-variants)
3. [Composite Pattern (4 Variants & GoF Safety vs. Transparency Trade-Off)](#3-composite-pattern-4-variants--gof-safety-vs-transparency-trade-off)
4. [Decorator Pattern (3 Variants)](#4-decorator-pattern-3-variants)
5. [Facade Pattern (4 Variants)](#5-facade-pattern-4-variants)
6. [Flyweight Pattern (3 Variants)](#6-flyweight-pattern-3-variants)
7. [Proxy Pattern (9 Distinct Variants)](#7-proxy-pattern-9-distinct-variants)
8. [Extended Structural Patterns (Null Object/Special Case, Type Object, Twin, Private Class Data, Extension Object, Marker Interface)](#8-extended-structural-patterns)
9. [Polyglot Implementation Skeletons](#9-polyglot-implementation-skeletons)

---

## 1. Adapter Pattern (6 Distinct Variants)

**Intent:** Translate an incompatible existing interface (`Adaptee`) into the `Target` interface clients expect—applied **retroactively** to integrate third-party or legacy code you cannot edit.

1. **Object Adapter (Composition — Default Best):** Holds an `Adaptee` instance and translates calls. Adapts `Adaptee` and all its subclasses cleanly without leaking `Adaptee`'s internal API.
2. **Class Adapter (Multiple Inheritance):** Subclasses both `Target` and `Adaptee` (C++/Python). Allows overriding `Adaptee` virtual methods without extra wrapper allocation, **but** cannot adapt subclasses of `Adaptee` and tightly couples hierarchies.
3. **Two-Way Adapter:** Implements both `TargetA` and `TargetB` simultaneously so two legacy subsystems can interact through their own native interfaces during gradual migrations.
4. **Pluggable Adapter (GoF p.161):** Builds adaptation into a reusable widget/component (e.g., `TreeDisplay`) by accepting **delegate callbacks** (`getChildrenFn`, `getLabelFn`) or parameterized abstract hooks so any domain model plugs in without writing one adapter class per type.
5. **Default / Interface Adapter:** An abstract base class providing empty no-op defaults for a fat listener interface (e.g., Java `WindowAdapter` over 7-method `WindowListener`) so subclasses override only the 1 event they care about. *(Modern alternative: interface default methods or ISP-segregated narrow interfaces.)*
6. **Function Adapter (`partial` / Closure):** When `Target` is a single callable signature, a 1-line closure or `functools.partial` adapts an incompatible function with zero wrapper classes.

---

## 2. Bridge Pattern (4 Variants)

**Intent:** Decouple an abstraction hierarchy from an implementation hierarchy **upfront** so both evolve independently—reducing $M \times N$ subclasses to $M + N$ composed units.

1. **Classic Two-Hierarchy Bridge (GoF):** `Window` (`AppWindow`, `DialogWindow`) -> `WindowImp` (`MacImp`, `Win32Imp`, `WaylandImp`). Implementations can even swap at runtime.
2. **Pimpl Idiom (Pointer to Implementation — C++):** Degenerate `1:1` Bridge hiding private fields behind `std::unique_ptr<Impl>` for binary ABI stability and dramatically faster incremental compilation.
3. **Degenerate Bridge (Clean Architecture Port):** One domain abstraction delegating to one swappable `StorageDriver`/`NotificationChannel` port to insulate platform churn.
4. **Functional Bridge:** Abstraction takes a `Protocol` + first-class `Callable` strategy (`runBot(exchange, strategy)`).

---

## 3. Composite Pattern (4 Variants & GoF Trade-Offs)

**Intent:** Represent recursive part-whole hierarchies (`Glyph` & `Row/Column`, `File` & `Folder`, `Product` & `Box`, `Expression` AST) so clients treat leaves and composites uniformly.

### The Core GoF Design Trade-Off: Transparency vs. Type Safety
* **Variant 3A — Transparent Composite (GoF Default):** Child-management methods (`add`, `remove`, `children`) live on the base `Component` interface (leaves no-op or throw). Clients never distinguish leaves from composites, **at the cost of weaker compile-time safety** (`leaf.add(x)` compiles!).
* **Variant 3B — Type-Safe Composite (Modern Typed Default):** Base `Component` declares *only* uniform operations (`getPrice()`, `render()`, `sizeBytes()`). `add`/`remove` live *exclusively* on `Composite`. Calling `leaf.add(x)` is a **compile-time error**.
* **Variant 3C — Parent-Referenced Composite:** Children hold weak `parent` references to support bottom-up event bubbling (UI clicks) and upward cache invalidation.
* **Variant 3D — Cached / Dirty-Flag Composite:** Composites cache expensive recursive calculations (total bounding box, subtree cost) and mark ancestors dirty on mutation (pairs Composite with **Dirty Flag**, Ref 09 §4).

*Memory/Ownership Note:* Clearly decide whether deleting a `Composite` recursively destroys its children (owned tree) or leaves shared children alive (DAG / Flyweight leaves).

---

## 4. Decorator Pattern (3 Variants)

**Intent:** Dynamically stack responsibilities onto individual objects via transparent enclosures sharing the exact same interface—avoiding combinatorial subclasses like `CompressedEncryptedBufferedStream`.

1. **Classic OOP Transparent Enclosure (GoF):** `CompressionDecorator(EncryptionDecorator(FileStream()))`. *Watch wrapping order:* compressing after encrypting fails because ciphertext is incompressible random noise!
2. **Functional / Higher-Order Decorator (`@decorator`):** Wraps functions with cross-cutting concerns (`@retry`, `@timed`, `@require_auth`) with zero wrapper classes (always preserve metadata via `@functools.wraps`).
3. **Middleware / Interceptor Decorator:** Composes request/response transforms (`(req) => res`) in HTTP/gRPC servers and clients.

**Liability:** Breaks reference identity (`decorator !== wrapped`) and creates deep stack traces if over-stacked.

---

## 5. Facade Pattern (4 Variants)

**Intent:** Provide a unified, simplified entry point shielding callers from subsystem complexity and churn.

1. **Transparent Subsystem Facade (GoF):** Offers a clean default API (`VideoConverter.convert()`) while still permitting power users to drop down to low-level subsystem classes.
2. **Opaque Facade / Anti-Corruption Layer (ACL):** Strictly blocks callers from touching subsystem internals or catching vendor-specific exceptions (translates all DTOs and errors at the boundary).
3. **Application Service Layer:** Orchestrates repositories, transactions, domain services, and gateways behind cohesive use-case operations.
4. **Backend-for-Frontend (BFF):** Client-specific server facade aggregating multiple microservices into the exact payload needed by Mobile vs. Web vs. TV.

---

## 6. Flyweight Pattern (3 Variants)

**Intent:** Support millions of fine-grained objects by separating **Intrinsic state** (shared, **strictly immutable**, cached inside the Flyweight) from **Extrinsic state** (unique per instance, stored outside and passed on method calls).

1. **Canonical Flyweight + Factory Cache:** Deduplicates intrinsic instances by key (`TreeTypeFactory.get("oak")`).
2. **Value Interning:** Runtime symbol/string interning (`sys.intern`, JVM string pool).
3. **Unshared Concrete Flyweight (GoF):** Composite nodes (`Row`) that contain shared Flyweight leaves (`Character`) without themselves being shared.

*Modern Performance Reality:* For dense numeric simulations/games, **Structure of Arrays (SoA) / ECS** (Ref 09) beats OOP Flyweights due to pointer-chasing cache misses.

---

## 7. Proxy Pattern (9 Distinct Variants)

**Intent:** Interpose a surrogate implementing the **exact same interface** as the real subject to control access, lifecycle, locality, concurrency, or caching transparently.

| Variant | Responsibility | Real-World Example |
| :--- | :--- | :--- |
| **7A. Virtual Proxy** | Defers expensive creation/loading until first real call | Lazy high-res images, lazy ORM collections |
| **7B. Protection Proxy** | Enforces authN / authZ / rate limits before delegating | Role-based access guard around admin operations |
| **7C. Remote Proxy** | Local stub forwarding calls over network IPC/RPC | gRPC / REST / RMI generated client stubs |
| **7D. Caching Proxy** | Memoizes deterministic results with TTL / invalidation | API/DB response cache wrapping upstream service |
| **7E. Logging / Telemetry Proxy** | Emits structured logs, traces, and metrics around calls | OpenTelemetry wrapper around repositories/LLM clients |
| **7F. Smart Reference Proxy** | Manages ref-counting, connection checkout, or RAII cleanup | C++ `std::shared_ptr`, Rust `Arc<T>`, DB pool handle |
| **7G. Copy-on-Write (CoW) Proxy** | Shares backing buffer until first write triggers a copy | Swift `Array`/`String` CoW, persistent collections |
| **7H. Firewall Proxy** | Protects an internal network resource from untrusted external input | WAF / reverse proxy sanitizing payloads before forwarding |
| **7I. Synchronization Proxy** | Serializes concurrent access to a non-thread-safe subject | Java `Collections.synchronizedList`, thread-safe facade |

---

## 8. Extended Structural Patterns

* **Null Object / Special Case (Fowler):** Provide a safe no-op or domain-edge-case implementation (`NullLogger`, `GuestCustomer`, `FreeTierPlan`) implementing the interface to eradicate repetitive `if (x != null)` checks. Never use Null Object to swallow genuine failures that should raise errors.
* **Type Object:** Turn what would be an exploding subclass hierarchy (`Orc`, `Goblin`, `FreePlan`, `ProPlan`) into an immutable data object (`MonsterBreed`, `SubscriptionPlan`) referenced via composition—new variants become database/JSON records instead of code deployments.
* **Twin Pattern:** Simulate multiple inheritance cleanly in single-inheritance languages (Java/C#) by pairing two mutually referencing objects (`BallThread` <-> `BallSprite`), each inheriting from one of the two needed base classes.
* **Private Class Data:** Isolate constructor-initialized immutable state inside a separate nested value object (dissolves into `final`/`readonly`/`frozen=True` in modern languages).
* **Extension Object:** Attach optional capability interfaces dynamically (`part.getExtension("cad")`) without bloating the core domain class—ubiquitous in IDE plugin platforms and COM `QueryInterface`.
* **Marker Interface (vs. Annotations/Attributes):** Empty interface (`Serializable`, Rust `Send`/`Sync` auto-traits) signaling metadata to the compiler/runtime. Prefer compiler-checked marker traits in Rust/Java when type constraints depend on them; prefer `@annotations`/`[Attributes]` for runtime reflection metadata.

---

## 9. Polyglot Implementation Skeletons

### Rust — Type-Safe Composite + Trait Object (`Box<dyn Priced>`)
```rust
trait Priced { fn price_cents(&self) -> u64; }

struct Product { cents: u64 }
impl Priced for Product { fn price_cents(&self) -> u64 { self.cents } }

struct Bundle { items: Vec<Box<dyn Priced>> }
impl Bundle {
    fn add(&mut self, item: Box<dyn Priced>) { self.items.push(item); } // Only on Composite!
}
impl Priced for Bundle {
    fn price_cents(&self) -> u64 { self.items.iter().map(|i| i.price_cents()).sum() }
}
```

### TypeScript — Function Adapter & Pluggable Tree Adapter
```typescript
// Pluggable Adapter (GoF): generic component adapts ANY tree via callbacks
function walkTree<T>(root: T, getChildren: (n: T) => readonly T[], visit: (n: T, depth: number) => void, depth = 0): void {
  visit(root, depth);
  for (const child of getChildren(root)) walkTree(child, getChildren, visit, depth + 1);
}
```
