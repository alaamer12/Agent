# 03 - Managed vs. Unmanaged Dependencies, Test Doubles, and Contract-Verified Fakes

## 1. Khorikov's Managed vs. Unmanaged Dependency Classification

Before choosing a test double for any out-of-process dependency, classify it strictly:

| Dependency Class | Definition | Examples | Ring 2 (Testing API / Sociable) | Ring 3 (Contract / Integration) |
| :--- | :--- | :--- | :--- | :--- |
| **Managed Dependency** | Out-of-process state **owned exclusively by your application**; external actors never observe its internal tables directly. | App PostgreSQL / SQLite / MySQL / MongoDB, private Redis cache, internal object bucket. | **Contract-Verified In-Memory Fake** (NEVER `jest.mock` raw ORM methods!). | **Real DB instance** (Testcontainers or ephemeral local DB) executing the **Shared Port Contract Suite**. |
| **Unmanaged Dependency** | External agency **visible to outside actors** or owned by third parties. | Stripe, LemonSqueezy, ZeptoMail, Resend, SMS, LLM APIs, Slack webhooks, partner REST APIs, system `Clock`. | **Deterministic Port Fake / Stub / Spy** at Circle 2 Port (assert outgoing message & inject faults/timeouts). | **WireMock / HTTP Replay / Sandbox** verifying request serialization, auth headers, and vendor error -> DomainError translation. |

**Hard Prohibitions:**
1. NEVER mock Circle 1 domain collaborators (Entities, Value Objects, pure policies).
2. NEVER mock the System Under Test (SUT) inside its own test file.
3. NEVER mock raw ORM query methods (`prisma.order.findUnique`, `session.execute`) inside Use Case tests.

---

## 2. Meszaros's 5 Test Doubles (Prefer Fakes Over Dynamic Mocks)

AI agents conflate all doubles as "mocks" and emit fragile `MagicMock()` / `jest.fn()` pyramids. Pick the lightest correct double:

1. **Dummy:** Unused placeholder parameter.
2. **Stub:** Feeds deterministic **inputs** into the SUT (`FixedClock`, `StubFxRate`). **NEVER assert call counts on Stubs** - asserting interactions on input stubs couples tests to internal implementation!
3. **Spy:** Records outgoing **unmanaged** side effects (`RecordingEmailSender.sent`) so tests assert observable external messages.
4. **Fake:** Lightweight working implementation of a Circle 2 Port (`InMemoryOrderRepository` with a `Map`/`dict`, cloning, and constraint checks). **Default for Ring 2.**
5. **Dynamic Mock (`MagicMock` / `jest.mock`):** Avoid by default. A 20-line strongly typed Fake/Spy catches type mismatches at compile time, resists refactoring, and stays reusable across dozens of tests.

---

## 3. Contract-Verified Fakes: Mathematically Eliminating Fake Drift

**The Fake Drift Risk:** If `InMemoryOrderRepository` ignores unique constraints, allows shared mutable references, or handles `null`/ordering differently from `PostgresOrderRepository`, Ring 2 tests turn green while production fails.

**The Cure (Shared Behavioral Contract Suite):** Write **ONE** contract test suite against the Circle 2 Port interface and execute it identically against **BOTH** `InMemoryOrderRepository` (Ring 2, `<5 ms`) and `PostgresOrderRepository` (Ring 3, Testcontainers):

```text
                  +-------------------------------+
                  |  OrderRepositoryContractTest  |  <-- Written ONCE against Circle 2 Port
                  +---------------+---------------+
                                  |
                +-----------------+-----------------+
                |                                   |
                v                                   v
    InMemoryOrderRepoTest               PostgresOrderRepoTest
    (Ring 2 / <5 ms)                    (Ring 3 / Testcontainers)
    Proves Fake obeys contract          Proves Real SQL obeys contract
```

### Polyglot Contract Test Blueprints

**TypeScript (Vitest / Jest):**

```ts
// tests/contracts/order-repository.contract.ts
export function runOrderRepositoryContract(
  label: string,
  factory: () => Promise<{ repo: OrderRepository; cleanup: () => Promise<void> }>
) {
  describe(`OrderRepository Contract [${label}]`, () => {
    it("persists and rehydrates a detached Order value", async () => {
      const { repo, cleanup } = await factory();
      try {
        const order = buildOrder({ id: "ord_1", totalCents: 2500, status: "PAID" });
        await repo.save(order);
        const loaded = await repo.findById("ord_1");
        expect(loaded).toEqual(order);
        expect(loaded).not.toBe(order); // Blocks Fake shared-reference drift!
      } finally {
        await cleanup();
      }
    });

    it("enforces duplicate externalRef conflict identically", async () => {
      const { repo, cleanup } = await factory();
      try {
        await repo.save(buildOrder({ id: "ord_1", externalRef: "ext_9" }));
        await expect(repo.save(buildOrder({ id: "ord_2", externalRef: "ext_9" }))).rejects.toThrow(
          DuplicateOrderError
        );
      } finally {
        await cleanup();
      }
    });
  });
}
```

**Python (pytest parameterized fixture):**

```python
@pytest.fixture(params=["in_memory", pytest.param("postgres", marks=pytest.mark.integration)])
def order_repo(request, postgres_session) -> OrderRepository:
    if request.param == "in_memory":
        return InMemoryOrderRepository()
    return SqlAlchemyOrderRepository(postgres_session)

def test_save_and_find_returns_detached_equal_order(order_repo: OrderRepository) -> None:
    order = build_order(id="ord_1", total_cents=2500, status="PAID")
    order_repo.save(order)
    loaded = order_repo.find_by_id("ord_1")
    assert loaded == order
```

**Go (`RunOrderRepositoryContract`):**

```go
func RunOrderRepositoryContract(t *testing.T, newRepo func(t *testing.T) application.OrderRepository) {
    t.Helper()
    t.Run("SaveAndFindByID", func(t *testing.T) {
        repo := newRepo(t)
        want := builders.Order(builders.WithID("ord_1"))
        if err := repo.Save(t.Context(), want); err != nil {
            t.Fatalf("save: %v", err)
        }
        got, err := repo.FindByID(t.Context(), want.ID())
        if err != nil || got != want {
            t.Fatalf("got (%v, %v), want (%v, nil)", got, err, want)
        }
    })
}
```

**C# (abstract contract base class inherited by `InMemoryOrderRepoTests` & `PostgresOrderRepoTests`):**
Define `public abstract class OrderRepositoryContractTests` with `protected abstract Task<IOrderRepository> CreateRepoAsync();` and `[Fact]` methods shared across both implementations.

### Four Rules for High-Fidelity Fakes

1. **Deep-clone or freeze on `save()` and `find()`:** Never return live references into the Fake's internal `Map`/`dict`.
2. **Enforce real persistence invariants:** Unique constraints, optimistic locking versions, foreign-key checks, and exact domain errors (`DuplicateEmailError`, `ConcurrencyConflictError`) must match the real DB.
3. **Expose explicit fault-injection hooks on Unmanaged Port Fakes:** `failNextWith(timeoutErr)`, `simulateRateLimit()` so Ring 2 verifies rollback, compensation, and retry behavior deterministically.
4. **Zero Fake business logic:** Fakes simulate storage/transport mechanics only - never duplicate Circle 1 business rules inside a Fake!
