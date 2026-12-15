# 02 - The Dependency Rule, Port Design, and 12 Stealth Leaks

## 1. The Dependency Rule (The Monotonic Rank Invariant)

> **Source-code dependencies MUST point strictly inward (toward higher-level policy).**

Mathematically, assign each layer an integer rank from innermost/most-abstract (`1`) to outermost/most-concrete (`N`). An import from file `A` to file `B` is legal **if and only if**:

```text
rank(layer(A)) >= rank(layer(B))
```

This single invariant unifies BOTH architectural modes:

- **Classic Clean Architecture Mode (`classic-clean`):**
  `domain (1) <- application (2) <- adapters (3) <- infrastructure/main (4)`
- **OpenAI Forward-Only Mode (`forward-layers`):**
  `types (1) <- config (2) <- repo (3) <- service (4) <- runtime (5) <- ui (6)` (plus `providers` as explicit cross-cutting entry).

### Allowed vs. Forbidden Dependency Matrix (Classic Clean Mode)

| Source (From) \ Target (To) | Circle 1: Domain | Circle 2: Application | Circle 3: Adapters | Circle 4: Infra / Main |
| :--- | :--- | :--- | :--- | :--- |
| **Circle 1: Domain** | Allowed (same domain or `shared/domain` leaf) | **FORBIDDEN** | **FORBIDDEN** | **FORBIDDEN** |
| **Circle 2: Application** | Allowed | Allowed (no cycles; prefer composition) | **FORBIDDEN** *(invert via Port; see Two-Speed rule)* | **FORBIDDEN** |
| **Circle 3: Adapters** | Allowed (mapping only) | Allowed (invokes Use Cases / implements Ports) | Same adapter cohesion group only *(Driving -> Driven bypass FORBIDDEN)* | Allowed (only the driver/SDK wrapped by this adapter) |
| **Circle 4: Infra / Main** | Wiring only | Wiring only | Wiring only | Allowed |

**Critical Anti-Bypass Rule:** Inside Circle 3, Driving adapters (`http/`, `actions/`, `cli/`, `routes/`) MUST NOT import Driven persistence adapters (`db/`, `repositories/`, `prisma/`, `sql/`) directly on write paths. Bypassing Circle 2 silently skips domain authorization, invariants, and transaction boundaries (Simon Brown's "relaxed layered architecture" trap, Ch. 34).

---

## 2. Flow of Control vs. Direction of Dependencies

### Calling Inward (Flow == Import)

```text
Runtime Flow:         HttpController (C3)  ----calls---->  CancelOrder (C2)
Source-Code Import:   HttpController (C3)  ---imports--->  CancelOrder (C2)
```

Dependencies naturally point inward. Do not add an unnecessary `ICancelOrderInputPort` interface unless you are physically splitting Circle 2 and Circle 3 into separate binary deployment units (e.g., separate JAR/DLL packages where hiding transitive types is required).

### Calling Outward (Flow != Import -> Invert via Port)

```text
Runtime Flow:         CancelOrder (C2)  ----calls---->  StripePaymentAdapter (C3)
Source-Code Import:   CancelOrder (C2)  ---imports--->  PaymentGateway <<Port>> (C2)
                      StripePaymentAdapter (C3) --implements/imports--> PaymentGateway (C2)
Wiring:               Main (C4) creates StripePaymentAdapter and injects it into CancelOrder
```

### Lightest Native Inversion Mechanism Per Language

Match the mechanism to the language's own idiom - structural typing where it exists, nominal interfaces where it doesn't:

- **TypeScript:** Structural `interface` or plain function type (`type RefundPayment = (ref: PaymentRef) => Promise<Result<RefundId, RefundError>>`).
- **Python:** `typing.Protocol` (structural subtyping - adapters do not even need to inherit from the Port!) or `Callable`.
- **Go:** Consumer-defined small `interface` declared inside the `application` package next to the Use Case.
- **Rust:** `trait` declared in `application` crate, implemented in `adapters` crate (generics for static dispatch or `Arc<dyn Trait>` for dynamic dispatch).
- **C# / Java / Kotlin:** Narrow `interface` declared in Application assembly, implemented in Infrastructure assembly.
- **Ruby / PHP / Swift:** Duck-typed callable/`Proc`/closure or protocol (`Swift.Protocol`) / PHP `interface` - same rule: the consumer declares the contract in its own vocabulary, the adapter satisfies it structurally or nominally.

---

## 3. Four Port Design Rules

### Rule 1: The Consumer Owns the Port

Every Outbound Port MUST be declared inside the **inner circle that consumes it** (Circle 2), NEVER inside `adapters/` or `infrastructure/`. If `application/cancel_order.py` imports `adapters/stripe/gateway_interface.py`, the dependency still points outward.

### Rule 2: Domain Vocabulary Only (Kill Leaky Ports)

A Port that leaks vendor SDK types, parameter names, or pagination cursors is fake decoupling:

```ts
// BAD: Leaky Port (disguised Stripe dependency)
export interface PaymentPort {
  createStripeRefund(paymentIntentId: string): Promise<Stripe.Response<Stripe.Refund>>;
}

// GOOD: Domain-Shaped Port (swappable across Stripe, LemonSqueezy, Paymob, InMemoryFake)
export interface PaymentGateway {
  refund(ref: PaymentRef, reason: RefundReason): Promise<Result<RefundReceipt, PaymentError>>;
}
```

Same contract, other idioms - the shape is identical, only the syntax changes:

```python
# Python: typing.Protocol - the adapter never has to inherit this
from typing import Protocol

class PaymentGateway(Protocol):
    async def refund(self, ref: PaymentRef, reason: RefundReason) -> Result[RefundReceipt, PaymentError]: ...
```

```go
// Go: consumer-defined interface in the application package
type PaymentGateway interface {
    Refund(ctx context.Context, ref PaymentRef, reason RefundReason) (RefundReceipt, error)
}
```

### Rule 3: Narrow, Role-Segregated Ports (Architectural ISP)

Avoid 25-method `UserRepository` God Interfaces. Declare focused ports (`OrderLoader`, `OrderSaver`, `ActiveWorkspaceSeatCounter`) or compact aggregate repos (`findById`, `save`). A single concrete `PostgresOrderRepository` in Circle 3 can implement multiple narrow Circle 2 ports simultaneously, while each Use Case and unit test depends only on the 1-2 methods it actually uses.

### Rule 4: Anti-Boilerplate Interface Rule (When NOT to Invert)

Use Khononov's volatility test:

- **Invert:** External APIs, payment/email/LLM providers, queues, object storage, clocks, randomness/IDs, OS/hardware, and cross-slice boundaries.
- **Do NOT invert:** Pure Circle 1 calculations (`calculateTax`, `applyDiscount`), Value Objects, or internal deterministic helpers. Concrete calls inside Circle 1/2 are faster for agents to trace and eliminate Pole B clutter.

---

## 4. Twelve Stealth Outward Leaks AI Agents Routinely Miss

Standard PR reviews miss these because the code compiles and local unit tests stay green. Treat every item below as a **hard Dependency Rule breach**:

1. **Type-Only Outer Imports (TypeScript/Python):** `import type { User, Prisma } from '@prisma/client'` or `if TYPE_CHECKING: from sqlalchemy.orm import Session` inside `domain/` or `application/`. Even erased types couple your domain contract to ORM codegen.
2. **ORM / Web / DI Decorators on Core Entities:** `@Entity()`, `@Column()`, `@Injectable()`, `@app.get()`, Mongoose schemas, or inheriting from SQLAlchemy `Base` / Django `Model` inside Circle 1.
3. **Outer Exceptions Caught or Thrown Inside Core:** Catching `PrismaClientKnownRequestError`, `IntegrityError`, or `StripeError` inside Circle 2, or throwing `HTTPException(404)` / `BadRequestException` from Circle 1/2. Translate infrastructure errors inside Circle 3 Driven Adapters into typed Domain/Port Errors.
4. **Ambient Runtime Globals Inside Pure Policy:** Calling `new Date()`, `Date.now()`, `datetime.now()`, `time.time()`, `crypto.randomUUID()`, `uuid.uuid4()`, `Math.random()`, `process.env`, `os.environ`, or framework request context (`cookies()`, `headers()`) directly inside Circle 1/2. Pass explicit values into Circle 1; inject `Clock`, `IdGenerator`, or typed `Config` into Circle 2.
5. **Query-Builder / Filter Leakage in Port Signatures:** `findOrders(where: Prisma.OrderWhereInput)` or `find(session: AsyncSession)` or `execute(sql: string)`. Passing ORM query ASTs or live DB sessions into Port signatures breaks isolation completely.
6. **Barrel-File Transitive Poisoning:** Importing one pure constant from `src/index.ts` or `orders/__init__.py` when that barrel re-exports HTTP controllers or DB clients. Module graphs and bundlers pull Circle 3/4 transitively into Circle 1.
7. **Transport Validation Schemas as Core Domain Types:** `type Order = z.infer<typeof createOrderHttpSchema>` or inheriting a Domain Entity from a FastAPI `BaseModel`. API schemas evolve with HTTP versioning; Domain Entities evolve with business invariants.
8. **Global Service Locator / Ambient DI Lookups:** Calling `container.resolve(OrderRepo)` or `getService('payments')` inside a Use Case hides dependencies from the signature and binds Circle 2 to the DI container. Always pass dependencies explicitly via constructor or function parameters.
9. **ORM Lazy-Loading Proxies Masquerading as Entities:** Returning an attached Hibernate/SQLAlchemy/EF model across a repository boundary so reading `order.items` silently fires SQL inside pure policy. Always materialize detached plain Domain objects inside the Circle 3 mapper.
10. **Vendor Enum & Pagination Cursor Leaks:** Returning raw `StripeStatus` strings or Prisma cursor objects through a Port instead of domain enums (`'paid' | 'pending' | 'failed'`) and opaque plain cursor strings.
11. **Side-Effecting Static Imports:** Importing a Circle 3 module solely for its side effects (`import '../adapters/db/init'`) or triggering DB connection pool initialization at module import time.
12. **Hidden Cross-Slice Internal Imports:** `billing/application` importing `orders/adapters/db/order_repo.py` directly instead of calling `orders`'s public application contract or consuming a shared domain event.

---

## 5. Multi-Stream Boundaries & Cycle Breaking (ADP)

Complex systems do not have just two outer streams (UI + DB). High-level policy frequently sits at the apex of **4+ streams**: Web/API stream, Persistence stream, Webhook/Queue stream, Billing/External SDK stream, and AI/LLM Inference stream. Every stream's source-code dependencies point inward to the core policy.

### Breaking Dependency Cycles Deterministically

If Module A and Module B form a cycle (e.g., `Domain` imports `Authorizer`, while `Authorizer` imports `Application` -> `Domain`), break the cycle using one of two moves (Ch. 14):

1. **Apply DIP:** Define a narrow interface (`PermissionPolicy`) inside the higher-level module (`Domain` or `Application`) and have `Authorizer` implement it. The dependency arrow flips and the cycle breaks.
2. **Extract a Leaf Shared-Domain Module:** Move the minimal shared primitives (`Actor`, `WorkspaceId`, `Permission` enum) into a zero-outgoing-dependency leaf module (`shared/domain`) that both sides import safely.
