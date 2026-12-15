# Reference 09: Clean Architecture, CQRS, Event Sourcing, SOLID & AI Agents

## Table of Contents
1. [Scaling Architecture to Complexity (Avoid Over-Engineering)](#1-scaling-architecture-to-complexity-avoid-over-engineering)
2. [Clean Architecture in Python / FastAPI (The Dependency Rule)](#2-clean-architecture-in-python--fastapi-the-dependency-rule)
3. [CQRS: Separating Read Models from Write Models](#3-cqrs-separating-read-models-from-write-models)
4. [Event Sourcing: Append-Only Logs & State Folding](#4-event-sourcing-append-only-logs--state-folding)
5. [Practical SOLID Principles & Lightweight Dependency Injection](#5-practical-solid-principles--lightweight-dependency-injection)
6. [Design Patterns for Production AI Agents](#6-design-patterns-for-production-ai-agents)

---

## 1. Scaling Architecture to Complexity (Avoid Over-Engineering)

Match folder and abstraction depth to actual business complexity—start simple and refactor when pain emerges:

| Project Scope | Recommended Structure | When to Use |
| :--- | :--- | :--- |
| **Script / PoC / CLI Utility** | Flat single module (or 2–3 focused modules) | One-off automation, data pipelines, quick prototypes |
| **Small App / MVP** | 2 layers: `domain/` + `adapters/` (API/DB) | Simple web services with modest business rules |
| **Production Service** | 4 concentric layers: `domain/` -> `application/` -> `infrastructure/` + `api/` | Rich domain invariants, multiple third-party integrations, long-lived teams |

---

## 2. Clean Architecture in Python / FastAPI (The Dependency Rule)

Keep core business rules 100% independent of web frameworks (`FastAPI`, `Django`) and ORMs (`SQLAlchemy`) by enforcing **one-way inward imports**:

1. **`domain/`**: Pure Python `@dataclass` entities, value objects, domain root exceptions, and `Protocol` interfaces (**zero imports** from `fastapi`, `sqlalchemy`, `httpx`, or vendor SDKs).
2. **`application/`**: Use-case functions/services orchestrating domain rules against `Protocol` boundaries.
3. **`infrastructure/`**: Concrete SQLAlchemy repositories, HTTP clients, email adapters, and queues implementing domain `Protocol`s.
4. **`api/`**: Thin HTTP routers (Pydantic request/response schemas at the edge), dependency wiring, and mapping domain exceptions to HTTP status codes (`409`, `422`, `404`).

```python
# domain/users.py — 100% pure Python, zero framework imports
from dataclasses import dataclass
from typing import Protocol

class UserDomainError(Exception):
    """Base error for user domain."""

class DuplicateEmailError(UserDomainError):
    """Raised when registering an already-taken email."""

@dataclass(frozen=True, slots=True)
class User:
    id: str
    email: str

class UserRepository(Protocol):
    def get_by_email(self, email: str) -> User | None: ...
    def save(self, user: User) -> None: ...

# application/register_user.py — Pure, framework-free use case
def register_user(email: str, repo: UserRepository, *, id_gen) -> User:
    normalized = email.strip().lower()
    if repo.get_by_email(normalized) is not None:
        raise DuplicateEmailError(f"Email already registered: {normalized}")
    user = User(id=id_gen(), email=normalized)
    repo.save(user)
    return user
```

> **Pragmatism Rule:** Never wrap trivial 1-to-1 CRUD endpoints with zero business rules in 4 layers of indirection. Apply Clean Architecture where domain complexity and external integrations actually live.

---

## 3. CQRS: Separating Read Models from Write Models

You do **not** need separate databases or Kafka to benefit from **Command Query Responsibility Segregation (CQRS)**. Even on a single PostgreSQL/SQLite database, split writes from reads:
* **Commands (Writes):** Route through rich domain entities and repositories to enforce invariants and mutate state cleanly.
* **Queries (Reads):** Bypass heavy ORM object graphs and fetch flat, immutable read-only DTOs (`@dataclass(frozen=True, slots=True)`) directly from optimized SQL joins—eliminating N+1 query nightmares on dashboards and search endpoints:

```python
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class PlaceOrderCommand:
    customer_id: str
    item_ids: tuple[str, ...]

@dataclass(frozen=True, slots=True)
class OrderSummaryDTO:
    order_id: str
    customer_name: str
    total_dollars: float
    status: str

def fetch_recent_orders(db_conn, *, limit: int = 20) -> list[OrderSummaryDTO]:
    rows = db_conn.execute(
        "SELECT o.id, c.name, o.total_cents / 100.0, o.status "
        "FROM orders o JOIN customers c ON c.id = o.customer_id "
        "ORDER BY o.created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    return [OrderSummaryDTO(*row) for row in rows]
```

**When NOT to use:** Small apps where read and write shapes are identical. Only introduce separate read/write databases when scaling requires it (accepting eventual consistency complexity).

---

## 4. Event Sourcing: Append-Only Logs & State Folding

Instead of overwriting rows destructively (`UPDATE accounts SET balance = 50`), record every state change as an immutable domain event (`AccountOpened`, `MoneyDeposited`, `MoneyWithdrawn`) and reconstruct state deterministically by folding events in order:

```python
from collections.abc import Iterable
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class AccountOpened:
    owner: str

@dataclass(frozen=True, slots=True)
class MoneyDeposited:
    amount_cents: int

@dataclass(frozen=True, slots=True)
class MoneyWithdrawn:
    amount_cents: int

type AccountEvent = AccountOpened | MoneyDeposited | MoneyWithdrawn

@dataclass
class BankAccount:
    owner: str = ""
    balance_cents: int = 0

    def apply(self, event: AccountEvent) -> None:
        match event:
            case AccountOpened(owner=owner):
                self.owner = owner
            case MoneyDeposited(amount_cents=amt):
                self.balance_cents += amt
            case MoneyWithdrawn(amount_cents=amt):
                self.balance_cents -= amt

    @classmethod
    def from_events(cls, events: Iterable[AccountEvent]) -> "BankAccount":
        account = cls()
        for event in events:
            account.apply(event)
        return account
```

**Trade-offs & When NOT to use:** Requires **Snapshots** (when streams reach 100k+ events), **Schema Evolution / Upcasting** (migrating old event payloads), and **GDPR Crypto-Shredding**. Never use Event Sourcing for standard CRUD apps where an append-only `audit_log` table suffices.

---

## 5. Practical SOLID Principles & Lightweight Dependency Injection

### 5.1 Pragmatic SOLID in Python
* **S — Single Responsibility:** Separate input parsing, domain rules, and I/O persistence.
* **O — Open/Closed:** Add variants via registries, composition, or `Callable` policies instead of editing sprawling `if/elif` chains.
* **L — Liskov Substitution:** Implementations of a `Protocol` or base class must honor all behavioral contracts—never raise `NotImplementedError` on inherited methods.
* **I — Interface Segregation:** Favor narrow, single-purpose `Protocol`s (`SupportsRead`, `SupportsClose`) over monolithic god-interfaces.
* **D — Dependency Inversion:** Depend on `Protocol`s or `Callable`s at **I/O boundaries** (DBs, HTTP, clocks, randomness) and inject concrete adapters from outside. *Do not invent `Protocol`s for pure in-memory utilities (`math`, `json`, value objects).*

### 5.2 Lightweight Dependency Injection & Composition Root
Python needs **no XML/annotation DI container**. Pass collaborators into constructors/functions and wire concrete instances in **one Composition Root** (`main.py`). Tests pass simple fakes directly—eliminating fragile `unittest.mock.patch` coupling:

```python
from typing import Protocol

class EmailSender(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...

class OrderNotifier:
    def __init__(self, sender: EmailSender) -> None:
        self._sender = sender

    def notify_shipped(self, email: str, order_id: str) -> None:
        self._sender.send(email, "Order Shipped", f"Order {order_id} is on the way!")

# --- Composition Root (main.py) ---
class SmtpEmailSender:
    def send(self, to: str, subject: str, body: str) -> None:
        print(f"[SMTP] Sending to {to}: {subject}")

def build_notifier() -> OrderNotifier:
    return OrderNotifier(sender=SmtpEmailSender())

# --- In Tests (Zero monkey-patching!) ---
class FakeEmailSender:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []

    def send(self, to: str, subject: str, body: str) -> None:
        self.sent.append((to, subject, body))
```

---

## 6. Design Patterns for Production AI Agents

Avoid fragile `while True:` loops hardcoded to one LLM SDK with raw string parsing and unbounded retries. Structure production Python AI agents around five clean components:

1. **LLM Provider Adapter (`Protocol`):** Decouple orchestration from OpenAI/Anthropic/Gemini SDKs.
2. **Typed Structured Outputs:** Parse LLM tool calls and final responses at the boundary with Pydantic v2 / typed dataclasses.
3. **Declarative Tool Registry (`@registry.register`):** Map tool names to typed callables with safe error isolation (tool errors become observations, not crashes).
4. **Bounded `AgentState` (`max_steps` / token budget):** Keep history, step counter, and termination invariants explicit.
5. **Composable Guardrail Policies:** Run input/output safety and schema validators as composable `Callable` policies around agent steps.

```python
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Protocol

class LLMClient(Protocol):
    def complete(self, messages: list[dict[str, str]]) -> dict[str, object]: ...

type OutputGuardrail = Callable[[str], str]

class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Callable[..., str]] = {}

    def register(self, name: str):
        def decorator(fn: Callable[..., str]) -> Callable[..., str]:
            if name in self._tools:
                raise ValueError(f"Duplicate tool registered: {name!r}")
            self._tools[name] = fn
            return fn
        return decorator

    def execute(self, name: str, **kwargs: object) -> str:
        handler = self._tools.get(name)
        if handler is None:
            return f"Error: unknown tool {name!r}"
        try:
            return handler(**kwargs)
        except Exception as exc:
            return f"ToolError({type(exc).__name__}): {exc}"

@dataclass
class AgentState:
    messages: list[dict[str, str]] = field(default_factory=list)
    steps: int = 0
    max_steps: int = 6

def run_agent(
    llm: LLMClient,
    tools: ToolRegistry,
    state: AgentState,
    *,
    guardrails: Sequence[OutputGuardrail] = (),
) -> str:
    while state.steps < state.max_steps:
        state.steps += 1
        reply = llm.complete(state.messages)
        if reply.get("type") == "final":
            content = str(reply.get("content", ""))
            for guard in guardrails:
                content = guard(content)
            return content
        tool_name = str(reply["tool_name"])
        tool_args = reply.get("args", {})
        if not isinstance(tool_args, dict):
            raise TypeError("Tool args must be a dictionary")
        observation = tools.execute(tool_name, **tool_args)
        state.messages.append({"role": "tool", "content": observation})
    raise RuntimeError(f"Agent exceeded max_steps={state.max_steps}")
```
