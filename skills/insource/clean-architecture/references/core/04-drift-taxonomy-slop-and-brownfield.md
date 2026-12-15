# 04 - LLM Architectural Drift Taxonomy, Slop Catalog, Failure Modes & Brownfield Playbook

## 1. The 6 Families of LLM Architectural Drift (ACL GroundLM 2026 Framework)

Research on real AI-edited repositories shows that "architectural violation" is not one bug; it splits into **5 mechanically detectable drift families** plus **1 inferential drift family**:

| # | Drift Family | What the AI Agent Does | Primary Sensor |
| :--- | :--- | :--- | :--- |
| **1** | **Boundary & Layer Violation** | Imports ORM/HTTP/SDK inside `domain/` or `application/`; creates circular imports; Driving adapter bypasses `application/` to call DB directly. | **Computational** (`arch_harness.py check`, `dependency-cruiser`, `import-linter`) |
| **2** | **Invariant & Policy Erosion** | Leaks `Date.now()` / `process.env` into pure policy; throws `HTTPException` from Circle 2; stamps `@Entity()` ORM decorators onto Circle 1; moves business `if` rules into route handlers. | **Computational** (`arch_harness.py check` ambient-global, decorator, and transport-exception rules) |
| **3** | **Sprawl & Unvetted Dependency Drift** | Duplicates existing domain logic instead of reusing it (Bugs Deja-Vu); bloats files into 600-line God modules; adds new third-party packages without approval; creates rogue `utils/` folders bypassing layer contracts. | **Computational** (`arch_harness.py map` + sprawl threshold + exhaustive layer checks) |
| **4** | **Boundary Shape & Contract Drift** | Passes raw ORM rows, untyped `any`/`dict` blobs, or HTTP `Request` objects across layers instead of parsing at the edge. | **Computational** (strict type-checker + boundary contract checks) |
| **5** | **Capability Regression** | During a refactor or clean-up, silently drops an existing auth check, rate limit, idempotency key, timeout, or edge-case validation while new unit tests still pass. | **Inferential** (mandatory `git diff` capability check) + integration tests |
| **6** | **Convention Divergence** | Violates unwritten house architecture (e.g., mixes `throw` and `Result` error styles, invents a competing folder structure, creates anemic mirror entities). | **Inferential** (semantic diff rubric) -> promote recurring issues to rules (Steering Loop) |

---

## 2. Pole A Catalog: Shortcut Slop (Boundary Collapse)

### Slop A1: Fat Route Handler / Server Action / Controller

**Bad (TypeScript / Next.js Server Action - mixes auth, DB, business rules, Stripe):**

```ts
export async function cancelOrderAction(orderId: string) {
  const session = await auth();
  const order = await prisma.order.findUnique({ where: { id: orderId } });
  if (!order || order.userId !== session.userId) throw new Error("Forbidden");
  if (order.status === "SHIPPED") throw new Error("Already shipped");
  await stripe.refunds.create({ payment_intent: order.stripePiId });
  await prisma.order.update({ where: { id: orderId }, data: { status: "CANCELLED" } });
}
```

**Good (Two-Speed Clean Architecture - Functional Core + Imperative Shell + Humble Adapter):**

```ts
// Circle 1: orders/domain/order.ts (Functional Core - zero external imports)
export function cancelOrder(order: Order, actor: Actor): Result<Order, OrderError> {
  if (!order.isOwnedBy(actor)) return err({ code: "FORBIDDEN" });
  if (order.status === "SHIPPED") return err({ code: "ALREADY_SHIPPED" });
  return ok({ ...order, status: "CANCELLED" });
}

// Circle 2: orders/application/cancel-order.ts (Imperative Shell)
export async function executeCancelOrder(
  cmd: { orderId: OrderId; actor: Actor },
  ports: { orders: OrderRepo; payments: PaymentGateway }
): Promise<Result<CancelReceipt, OrderError>> {
  const order = await ports.orders.findById(cmd.orderId);
  if (!order) return err({ code: "NOT_FOUND" });
  const next = cancelOrder(order, cmd.actor);
  if (!next.ok) return next;
  const refund = await ports.payments.refund(order.paymentRef);
  if (!refund.ok) return err({ code: "REFUND_FAILED", cause: refund.error });
  await ports.orders.save(next.value);
  return ok({ orderId: order.id, refundId: refund.value.refundId });
}

// Circle 3: orders/adapters/http/cancel-order-action.ts (Humble Driving Adapter)
export async function cancelOrderAction(rawOrderId: unknown) {
  const actor = await resolveActorFromSession();
  const orderId = parseOrderId(rawOrderId); // Parse at the boundary!
  const result = await cancelOrderUseCase({ orderId, actor });
  return mapResultToActionResponse(result);
}
```

### Slop A2: ORM-Infected Domain Entity (Python & Go)

**Bad (Python):** `class Order(SQLAlchemyBase): ...` inside `domain/order.py`.
**Good (Python):** Keep SQLAlchemy models private inside `orders/adapters/db/tables.py`, and keep Circle 1 pure:

```python
# orders/domain/order.py (Circle 1 - stdlib only)
from dataclasses import dataclass

@dataclass(frozen=True)
class Order:
    id: str
    total_cents: int
    status: str

    def __post_init__(self) -> None:
        if self.total_cents <= 0:
            raise ValueError("Order total must be positive")

    def cancel(self) -> "Order":
        if self.status == "SHIPPED":
            raise OrderAlreadyShippedError(self.id)
        return Order(id=self.id, total_cents=self.total_cents, status="CANCELLED")
```

**Good (Go):** Unexported struct fields + constructor in `orders/domain/order.go`, consumer-owned `type PaymentGateway interface` in `orders/application/`, and `gorm`/`sqlx` structs strictly inside `orders/adapters/db/`.

**Good (Rust / C#):** `struct Order` + private fields + `Order::cancel(self) -> Result<Order, OrderError>` in the `domain` crate/module, `trait PaymentGateway` owned by `application`, and `sqlx::FromRow` / EF `IEntityTypeConfiguration` mappings strictly inside `adapters/db/`.

### Slop A3: Ambient Globals & Transport Exceptions in Core

- **Bad:** Calling the language's ambient clock/env/randomness (`datetime.now()`, `Date.now()`, `System.currentTimeMillis()`, `Instant.now()`, `os.environ["MAX_SEATS"]`, `System.getenv("MAX_SEATS")`, `uuid4()`, `UUID.randomUUID()`, `rand::random()`) or raising a transport exception (`HTTPException(409)`, `BadRequestException`, `HttpResponseException`) inside `domain/` or `application/`.
- **Good:** Pass `now` / `max_seats` explicitly into Circle 1; inject `Clock` / `IdGenerator` / typed `PolicyConfig` into Circle 2; return Domain Errors and map them to HTTP status codes in Circle 3.

---

## 3. Pole B Catalog: Cargo-Cult Enterprise Slop (Ceremony Bloat)

| Pole B Anti-Pattern | Symptom | Surgical Fix |
| :--- | :--- | :--- |
| **B1: Anemic Mirror Entities** | `UserEntity` mirrors DB columns 1:1 with zero invariants while rules sit in `UserService`. | Move invariants into Entity/Value Objects, or downgrade to Thin CRUD / Read DTO. |
| **B2: Single-Impl `I*` Explosion** | `ITaxCalculator` / `TaxCalculatorImpl` for a pure deterministic function. | Delete the interface. Invert only volatile I/O or multi-implementation boundaries. |
| **B3: 12-File Read Queries** | `GET /orders` hydrates ORM -> Entity -> Interactor -> OutputPort -> Presenter -> ViewModel. | Use CQRS-Lite: narrow Read Query port projecting SQL directly into flat `OrderSummaryDto`. |
| **B4: Forced Callback Presenters on REST** | `UseCase.execute()` returns `void` and calls `outputPort.present()` just to return JSON. | Return `Promise<Result<Output, DomainError>>` directly; reserve `OutputPort` for streaming or reactive GUIs. |
| **B5: 4x Identical DTO Clones** | Four nearly identical structs + mappers inside the same trust zone. | Keep only the 3 real membranes (Transport Input, Persistence/Vendor, Public Response). |
| **B6: Global Layer Dumping Grounds** | 60 unrelated files stuffed in `src/entities/` and `src/controllers/`. | Organize by vertical feature slice (`orders/domain`, `orders/application`, `orders/adapters`). |

---

## 4. Architectural Failure-Mode Table (Detection, Cause, Recovery, Cleanup)

| Scenario | Detection | Root Cause | Recovery | Cleanup | Observable Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Outward import added under deadline pressure** | `arch_harness.py check` exit `1` (`dependency-rule-inward-only`) | Agent optimizes for quick compile over graph health | Declare narrow Port in Circle 2; move implementation to Circle 3; wire in `Main` | Remove outward import and re-run `check` | Build gate turns green; Circle 1/2 stay isolated |
| **Stealth type-only ORM import (`import type` / `TYPE_CHECKING`)** | `arch_harness.py check` (`no-external-framework-in-core`) or `depcruise` (`tsPreCompilationDeps: true`) | Agent copies ORM types to save defining a domain struct | Define plain domain struct/Value Object in Circle 1; map inside Circle 3 adapter | Delete type-only outer import | Domain compiles independently of ORM schema codegen |
| **Ambient global (`Date.now()` / `process.env`) in Core** | `arch_harness.py check` (`no-ambient-globals-in-core`) | Agent reaches for runtime globals inside pure policy | Pass `now`/config as arguments into Circle 1 or inject `Clock`/typed `Config` in Circle 2 | Delete ambient calls; add deterministic unit test | Tests become 100% deterministic without clock/env monkey-patching |
| **Agent duplicates existing business rule in new route (Bugs Deja-Vu)** | `arch_harness.py map` missed before planning, caught in Inferential Review | No Living Architecture Map loaded before coding | Consolidate true duplicate into Circle 1 policy; call from both Use Cases | Delete duplicated branch; verify both callers pass tests | Single source of truth for policy |
| **Capability Regression during Clean Arch refactor** | Inferential Sensor diff check or regression test failure | Agent simplified handler into clean layers but dropped an old auth/rate-limit/idempotency check | Restore missing guard in the proper layer (AuthN/rate-limit in Circle 3; domain AuthZ in Circle 1/2) | Add explicit regression test locking the invariant | Behavior preserved 100% while structure improves |
| **Brownfield repo floods agent with 80 legacy violations** | Full-repo `check` returns massive historical noise | Applying strict greenfield check to legacy codebase without baseline | Generate baseline (`--write-baseline .arch-baseline.json`) and enforce `--changed-only --baseline` | Shrink baseline one slice at a time via Strangler Playbook | Zero noise; new violations blocked immediately |
| **Agent invents rogue `utils/` folder to dodge layer rules** | `import-linter` (`exhaustive = true`) or `arch_harness.py map` unmapped-file report | Agent sidesteps forbidden layer edge via untyped dumping folder | Move pure helpers to `shared/domain` (if domain) or co-locate inside the owning adapter | Delete rogue catch-all folder | Graph remains strictly partitioned |
| **Hook / CI gate never actually tested** | Silent false green; violations slip onto `main` | Misconfigured glob pattern in linter config | Inject one deliberate forbidden import, confirm exit `1`, then revert and confirm exit `0` | Commit verified config as required CI check | Gate is proven active |

---

## 5. Brownfield / Legacy Refactoring Playbook (Strangler + Baseline Ratchet)

Never perform a big-bang "rewrite the whole repo in Clean Architecture." Use the **Baseline Ratchet Strategy**:

1. **Snapshot Legacy Debt (Zero Disruption):**
   ```bash
   python scripts/arch_harness.py init --root .
   python scripts/arch_harness.py check --root . --write-baseline .arch-baseline.json
   ```
   Now CI runs `arch_harness.py check --root . --baseline .arch-baseline.json`: existing violations do not block shipping, while **every single new violation fails immediately**.
2. **Pick One High-Churn / High-Bug Vertical Slice:** Start where business logic changes weekly (e.g., checkout, billing, workspace permissions).
3. **Extract Pure Circle 1 First (Lowest Risk):** Pull pure calculations and state-transition `if` blocks out of the fat route into `domain/`. Add fast zero-mock unit tests.
4. **Wrap Orchestration in Circle 2 + Thin Circle 3 Adapter:** Move DB/SDK calls behind a narrow Port/Repo while keeping the original HTTP route URL and response contract identical.
5. **Verify Zero Capability Regression:** Diff old handler vs. new pipeline line-by-line for auth, validation, idempotency, error status codes, and logging.
6. **Ratchet the Baseline Down:** Re-run `--write-baseline .arch-baseline.json` after each migrated slice and verify violation count strictly decreased in PR review.
