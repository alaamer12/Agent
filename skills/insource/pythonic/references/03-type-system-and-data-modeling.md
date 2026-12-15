# Reference 03: Modern Type System (3.12–3.14) & Domain Data Modeling

## Table of Contents
1. [Structural `Protocol`s, Nominal `ABC`s & Variance](#1-structural-protocols-nominal-abcs--variance)
2. [Modern Typing Toolkit (PEP 695, `@override`, `TypeIs`, `ParamSpec`, `LiteralString`)](#2-modern-typing-toolkit-pep-695-override-typeis-paramspec-literalstring)
3. ["Parse, Don't Validate" & Making Illegal States Unrepresentable](#3-parse-dont-validate--making-illegal-states-unrepresentable)
4. [Choosing a Data Container: `@dataclass` vs. `NamedTuple` vs. `TypedDict` vs. Pydantic v2](#4-choosing-a-data-container-dataclass-vs-namedtuple-vs-typeddict-vs-pydantic-v2)
5. [Smart Constructors, Value Objects, `StrEnum` & Avoiding Deep Built-in Nesting](#5-smart-constructors-value-objects-strenum--avoiding-deep-built-in-nesting)

---

## 1. Structural `Protocol`s, Nominal `ABC`s & Variance

In Python, compatibility is determined by **shape and behavior**, not nominal `implements` declarations.

### 1.1 `typing.Protocol` (Static Duck Typing — PEP 544)
```python
from typing import Protocol, runtime_checkable

class SupportsPublish(Protocol):
    def publish(self, topic: str, payload: bytes) -> None: ...

@runtime_checkable
class HealthCheckable(Protocol):
    def ping(self) -> bool: ...

class KafkaProducer:  # Zero inheritance required!
    def publish(self, topic: str, payload: bytes) -> None:
        print(f"Kafka -> {topic} ({len(payload)} bytes)")

def emit(bus: SupportsPublish, topic: str, payload: bytes) -> None:
    bus.publish(topic, payload)
```

| Criterion | `typing.Protocol` (Structural) | `abc.ABC` (Nominal) |
| :--- | :--- | :--- |
| **Coupling** | Zero—works with stdlib & third-party classes you don't own | Tight—subclasses must explicitly inherit |
| **Shared Logic** | Pure interface contract | Ideal when sharing template methods alongside `@abstractmethod` |
| **Enforcement** | Static type checker (`mypy`/`pyright`/`ty`) or `@runtime_checkable` | Runtime on instantiation (`TypeError` if abstract methods remain) |
| **Default** | **Default for boundaries, repositories, clients, callbacks** | Closed hierarchies requiring shared base implementation |

### 1.2 `object` vs. `Any` & Container Variance
* **Prefer `object` over `Any` for unknown values:** `Any` disables static type checking entirely (both input and output); `object` accepts any value *safely* and forces you to narrow its type (`isinstance`, `match`, `TypeIs`) before operating on it.
* **Variance rule of thumb:**
  * Mutable containers (`list[T]`, `dict[K, V]`) are **invariant**: `list[Dog]` is *not* a `list[Animal]` (otherwise someone could `.append(Cat())`). Accept `Sequence[Animal]` (covariant, read-only) instead!
  * Read-only return positions are **covariant**; callable input parameters are **contravariant**. Python 3.12+ PEP 695 syntax (`class Box[T]:`) infers variance automatically!

---

## 2. Modern Typing Toolkit (PEP 695, `@override`, `TypeIs`, `ParamSpec`, `LiteralString`)

### 2.1 PEP 695 Native Generic Syntax (Python 3.12+)
Eliminates verbose top-level `T = TypeVar("T")` and `Generic[T]` boilerplate, and evaluates `type` aliases lazily (supporting recursive types without string quotes):

```python
from collections.abc import Sequence

# Generic function
def first_or_none[T](items: Sequence[T]) -> T | None:
    return items[0] if items else None

# Recursive type alias (lazy evaluation built in!)
type JsonValue = None | bool | int | float | str | list[JsonValue] | dict[str, JsonValue]

# Generic class with automatic variance inference
class Stack[T]:
    def __init__(self) -> None:
        self._items: list[T] = []

    def push(self, item: T) -> None:
        self._items.append(item)

    def pop(self) -> T:
        return self._items.pop()
```

*Note (Python 3.14 — PEP 649 & 749):* Function, class, and module annotations are now **lazily evaluated by default**, eliminating most `from __future__ import annotations` string-quoting workarounds for forward references.

### 2.2 `@typing.override` (PEP 698, Python 3.12+)
Decorate overridden methods in subclasses with `@override`. If a parent method is ever renamed or deleted, `mypy`/`pyright` flags the broken override immediately instead of silently turning it into dead code:

```python
from typing import override

class BaseStore:
    def fetch(self, key: str) -> bytes | None: ...

class MemoryStore(BaseStore):
    @override
    def fetch(self, key: str) -> bytes | None:
        return None
```

### 2.3 `TypeIs` (PEP 742, Python 3.13+) Over `TypeGuard`
`TypeIs[T]` narrows types in **both** the `if` and `else` branches (unlike `TypeGuard`, which cannot narrow the `else` branch):

```python
from typing import TypeIs

def is_str_list(val: list[object]) -> TypeIs[list[str]]:
    return all(isinstance(x, str) for x in val)
```

### 2.4 `ParamSpec` & `Concatenate` for Type-Safe Decorators
Never type a decorator as `Callable[..., Any]` (which destroys caller signature checking). Use PEP 695 `[**P, R]` (or `ParamSpec`) so IDEs and type checkers preserve exact argument and return types:

```python
from collections.abc import Callable
from functools import wraps
import time

def timed[**P, R](fn: Callable[P, R]) -> Callable[P, R]:
    @wraps(fn)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(f"{fn.__name__}: {(time.perf_counter() - start) * 1000:.2f} ms")
    return wrapper
```

### 2.5 Domain Safety Helpers: `NewType` & `LiteralString`
* **`NewType` (zero runtime cost):** Prevents mixing up primitive IDs (`UserId` vs `OrderId`):
  ```python
  from typing import NewType

  UserId = NewType("UserId", int)
  OrderId = NewType("OrderId", int)

  def fetch_order(user_id: UserId, order_id: OrderId) -> dict[str, object]: ...
  # fetch_order(OrderId(1), UserId(2))  # Caught statically by mypy/pyright!
  ```
* **`LiteralString` (PEP 675, Python 3.11+):** Accepts only statically known string literals (or combinations of `LiteralString`s), rejecting arbitrary runtime `str`—blocking SQL and shell injection at type-check time!

---

## 3. "Parse, Don't Validate" & Making Illegal States Unrepresentable

Validating a raw `dict` and returning `bool` discards the proof of validation, forcing downstream code into defensive `assert x is not None` checks. Instead, **parse** untrusted input once at the boundary into immutable, narrow domain types whose structure makes invalid states impossible to construct:

```python
from dataclasses import dataclass

# ❌ Non-Pythonic: Nullable fields allow impossible combinations (shipped before paid!)
@dataclass
class AmbiguousOrder:
    order_id: str
    paid_at: str | None = None
    shipped_at: str | None = None

# ✅ Pythonic: Separate immutable state types make illegal transitions unrepresentable
@dataclass(frozen=True, slots=True)
class UnpaidOrder:
    order_id: str
    total_cents: int

@dataclass(frozen=True, slots=True)
class PaidOrder:
    order_id: str
    total_cents: int
    paid_at: str

@dataclass(frozen=True, slots=True)
class ShippedOrder:
    order_id: str
    paid_at: str
    shipped_at: str

type Order = UnpaidOrder | PaidOrder | ShippedOrder

def mark_paid(order: UnpaidOrder, paid_at: str) -> PaidOrder:
    return PaidOrder(order.order_id, order.total_cents, paid_at)

def ship_order(order: PaidOrder, shipped_at: str) -> ShippedOrder:
    # Cannot be called with an UnpaidOrder—enforced statically and structurally!
    return ShippedOrder(order.order_id, order.paid_at, shipped_at)
```

---

## 4. Choosing a Data Container: `@dataclass` vs. `NamedTuple` vs. `TypedDict` vs. Pydantic v2

| Container Type | Best Use Case | Mutability & Runtime Cost |
| :--- | :--- | :--- |
| **`@dataclass(frozen=True, kw_only=True, slots=True)`** | **Default for internal domain entities, value objects & parameter objects.** Zero external deps, fast, low RAM, enforces invariants in `__post_init__`. | Immutable; ~40–50% less RAM with `slots=True` |
| **`typing.NamedTuple`** | Tiny 2–3 field immutable records where tuple unpacking (`x, y = pt`) and minimal memory are explicitly desired. | Immutable; still indexable as a tuple (caution in public APIs) |
| **`typing.TypedDict`** (`Required` / `NotRequired` / `ReadOnly`) | Typing external JSON/dict payloads that must stay plain `dict`s at runtime without wrapping. | Plain `dict` at runtime; zero runtime validation |
| **Pydantic v2 (`BaseModel` + `Annotated`)** | **Untrusted I/O boundaries** (FastAPI requests, env config via `pydantic-settings`, LLM structured outputs, JSON deserialization). | Fast Rust-backed runtime coercion/validation; keep at boundaries, map to pure domain dataclasses inside core logic |

---

## 5. Smart Constructors, Value Objects, `StrEnum` & Avoiding Deep Built-in Nesting

### 5.1 Self-Validating Value Objects
```python
from dataclasses import dataclass
from enum import StrEnum, UNIQUE, verify

@verify(UNIQUE)
class Currency(StrEnum):
    USD = "USD"
    EUR = "EUR"
    EGP = "EGP"

@dataclass(frozen=True, slots=True)
class Percentage:
    value: int

    def __post_init__(self) -> None:
        if not (0 <= self.value <= 100):
            raise ValueError(f"Percentage must be in 0..100, got {self.value}")

    @classmethod
    def parse(cls, raw: str) -> "Percentage":
        return cls(int(raw.strip().removesuffix("%")))

@dataclass(frozen=True, slots=True)
class EmailAddress:
    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip().lower()
        if "@" not in normalized or normalized.startswith("@") or normalized.endswith("@"):
            raise ValueError(f"Invalid email address: {self.value!r}")
        object.__setattr__(self, "value", normalized)
```

### 5.2 Avoid Nesting Built-in Types More Than One Level Deep
Once internal bookkeeping grows into `dict[str, dict[str, list[tuple[int, float, str]]]]`, readability collapses and every caller must remember positional tuple slots. Immediately decompose into small composed classes (`Grade` -> `Subject` -> `Student` -> `Gradebook`) where each class owns one clear responsibility and average/aggregation method.

### 2.6 `Concatenate` + `ParamSpec` (Decorators That Inject Arguments)
When a decorator injects a dependency (such as a request logger or DB session) as the first argument of the wrapped function, `Concatenate` preserves full static type checking for callers:

```python
from collections.abc import Callable
from functools import wraps
from typing import Concatenate

class Session:
    def query(self, sql: str) -> list[str]:
        return [sql]

def with_session[**P, R](
    fn: Callable[Concatenate[Session, P], R],
) -> Callable[P, R]:
    @wraps(fn)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        session = Session()
        return fn(session, *args, **kwargs)
    return wrapper

@with_session
def list_users(session: Session, active_only: bool = True) -> list[str]:
    return session.query(f"active={active_only}")

# Callers omit `session`; mypy/pyright still checks `active_only: bool`!
list_users(active_only=False)
```

### 2.7 `TypedDict` with `Required`, `NotRequired` & `ReadOnly` (PEP 705)
```python
from typing import NotRequired, ReadOnly, Required, TypedDict

class WebhookPayload(TypedDict):
    event_id: Required[ReadOnly[str]]
    event_type: Required[str]
    retry_count: NotRequired[int]
```

### 4.1 Boundary-to-Core Pattern: Pydantic v2 at the Edge -> Pure Frozen Dataclass Inside
Keep framework/validation libraries (`pydantic`) strictly at the **untrusted I/O edge** (HTTP, webhooks, env vars, LLM outputs) and immediately map into framework-free domain dataclasses:

```python
from dataclasses import dataclass
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field

# --- Edge Schema (api/schemas.py) ---
class CreateUserRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    email: Annotated[str, Field(min_length=5, pattern=r"^[^@]+@[^@]+\.[^@]+$")]
    age: Annotated[int, Field(ge=13, le=130)]

# --- Pure Domain Core (domain/models.py — zero Pydantic imports) ---
@dataclass(frozen=True, slots=True)
class NewUserCommand:
    email: str
    age: int

def parse_create_user(raw_json: str) -> NewUserCommand:
    dto = CreateUserRequest.model_validate_json(raw_json)
    return NewUserCommand(email=dto.email.lower(), age=dto.age)
```
