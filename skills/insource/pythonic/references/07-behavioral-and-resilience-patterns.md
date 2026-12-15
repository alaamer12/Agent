# Reference 07: Behavioral, Dispatch & Resilience Patterns in Modern Python

## Table of Contents
1. [Visitor Pattern vs. `@singledispatch` & `@singledispatchmethod`](#1-visitor-pattern-vs-singledispatch--singledispatchmethod)
2. [Memento Pattern (Immutable Snapshots + Generic Caretaker)](#2-memento-pattern-immutable-snapshots--generic-caretaker)
3. [Policies Over Boolean Flags (Solving $2^n$ Branch Explosion)](#3-policies-over-boolean-flags-solving-2n-branch-explosion)
4. [State Pattern (`Protocol` States vs. Transition Tables)](#4-state-pattern-protocol-states-vs-transition-tables)
5. [Fluent Interface (`typing.Self` + `dataclasses.replace`)](#5-fluent-interface-typingself--dataclassesreplace)
6. [Specification Pattern (Composable Business Rules with `&`, `|`, `~`)](#6-specification-pattern-composable-business-rules-with---)
7. [Retry Pattern (Exponential Backoff, Full Jitter & Idempotency)](#7-retry-pattern-exponential-backoff-full-jitter--idempotency)
8. [Deferred Resource Loading (`@cached_property` & Local Imports)](#8-deferred-resource-loading-cached_property--local-imports)
9. [Dictionary Dispatch Tables & Decorator Registries](#9-dictionary-dispatch-tables--decorator-registries)
10. [Functional Strategy & Parameter Normalization (`partial`, Closures, `__call__`)](#10-functional-strategy--parameter-normalization-partial-closures-__call__)
11. [Command Pattern: Atomic `Batch` Rollback & Undo/Redo Controller](#11-command-pattern-atomic-batch-rollback--undoredo-controller)

---

## 1. Visitor Pattern vs. `@singledispatch` & `@singledispatchmethod`

To solve **The Expression Problem** (adding new operations across heterogeneous node types without modifying every node class or writing double-dispatch `accept()` boilerplate), use `@functools.singledispatch` for functions—and **`@functools.singledispatchmethod`** when dispatching inside a class method (dispatches on the first non-`self` argument!):

```python
from dataclasses import dataclass
from functools import singledispatch, singledispatchmethod

@dataclass(frozen=True, slots=True)
class TextNode:
    content: str

@dataclass(frozen=True, slots=True)
class ImageNode:
    url: str
    alt: str

@singledispatch
def render_html(node: object) -> str:
    raise TypeError(f"Unsupported node type: {type(node).__name__}")

@render_html.register
def _(node: TextNode) -> str:
    return f"<p>{node.content}</p>"

@render_html.register
def _(node: ImageNode) -> str:
    return f'<img src="{node.url}" alt="{node.alt}" />'

class MarkdownRenderer:
    def __init__(self, *, base_url: str = "") -> None:
        self.base_url = base_url

    @singledispatchmethod
    def render(self, node: object) -> str:
        raise TypeError(f"Unsupported node type: {type(node).__name__}")

    @render.register
    def _(self, node: TextNode) -> str:
        return node.content

    @render.register
    def _(self, node: ImageNode) -> str:
        return f"![{node.alt}]({self.base_url}{node.url})"
```

---

## 2. Memento Pattern (Immutable Snapshots + Generic Caretaker)

Capture essential state inside an immutable `@dataclass(frozen=True)` snapshot and manage undo/redo stacks in a generic `History[S]` caretaker without breaking encapsulation:

```python
from dataclasses import dataclass
from typing import Protocol

class Snapshotable[S](Protocol):
    def create_snapshot(self) -> S: ...
    def restore(self, snapshot: S) -> None: ...

@dataclass(frozen=True, slots=True)
class EditorSnapshot:
    content: str
    cursor: int

@dataclass
class TextEditor:
    content: str = ""
    cursor: int = 0

    def create_snapshot(self) -> EditorSnapshot:
        return EditorSnapshot(self.content, self.cursor)

    def restore(self, snapshot: EditorSnapshot) -> None:
        self.content = snapshot.content
        self.cursor = snapshot.cursor

class History[S]:
    def __init__(self, originator: Snapshotable[S]) -> None:
        self._originator = originator
        self._undo: list[S] = []
        self._redo: list[S] = []

    def backup(self) -> None:
        self._undo.append(self._originator.create_snapshot())
        self._redo.clear()

    def undo(self) -> None:
        if not self._undo:
            return
        self._redo.append(self._originator.create_snapshot())
        self._originator.restore(self._undo.pop())

    def redo(self) -> None:
        if not self._redo:
            return
        self._undo.append(self._originator.create_snapshot())
        self._originator.restore(self._redo.pop())
```

---

## 3. Policies Over Boolean Flags (Solving $2^n$ Branch Explosion)

Functions with 3+ boolean flags (`apply_vip=True, apply_holiday=False, free_ship=True, tax_exempt=False`) create $2^n$ tangled execution paths. Replace flags with an ordered pipeline of composable `Callable` policies (note: policy order is explicit because flat vs. percentage transforms are non-commutative):

```python
from collections.abc import Callable, Sequence
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Order:
    subtotal: float
    is_vip: bool
    item_count: int

type PricingPolicy = Callable[[Order, float], float]

def vip_policy(order: Order, total: float) -> float:
    return total * 0.85 if order.is_vip else total

def bulk_policy(order: Order, total: float) -> float:
    return total - 20.0 if order.item_count >= 10 else total

def holiday_promo(rate: float) -> PricingPolicy:
    def apply(order: Order, total: float) -> float:
        return total * (1.0 - rate)
    return apply

def apply_policies(order: Order, policies: Sequence[PricingPolicy]) -> float:
    total = order.subtotal
    for policy in policies:
        total = policy(order, total)
    return max(0.0, total)
```

*When NOT to use:* A single binary toggle (`sorted(items, reverse=True)`) is clean as a keyword-only boolean.

---

## 4. State Pattern (`Protocol` States vs. Transition Tables)

### 4.1 Behavior-Heavy States: Stateless State Objects + `Protocol`
When each state alters method behavior (`edit`, `publish`), delegate to lightweight state classes implementing a shared `Protocol`:

```python
from dataclasses import dataclass, field
from typing import Protocol

class DocumentState(Protocol):
    def edit(self, doc: "Document", text: str) -> None: ...
    def publish(self, doc: "Document") -> None: ...

class DraftState:
    def edit(self, doc: "Document", text: str) -> None:
        doc.content = text

    def publish(self, doc: "Document") -> None:
        doc.state = PublishedState()

class PublishedState:
    def edit(self, doc: "Document", text: str) -> None:
        raise PermissionError("Cannot edit a published document")

    def publish(self, doc: "Document") -> None:
        raise ValueError("Document is already published")

@dataclass
class Document:
    content: str = ""
    state: DocumentState = field(default_factory=DraftState)

    def edit(self, text: str) -> None:
        self.state.edit(self, text)

    def publish(self) -> None:
        self.state.publish(self)
```

### 4.2 Transition-Only States: Declarative Transition Table
When you only validate allowed transitions without distinct per-state behavior, skip state classes and use a `dict[Status, set[Status]]`:

```python
from enum import StrEnum

class DocStatus(StrEnum):
    DRAFT = "draft"
    REVIEW = "review"
    PUBLISHED = "published"

ALLOWED_TRANSITIONS: dict[DocStatus, set[DocStatus]] = {
    DocStatus.DRAFT: {DocStatus.REVIEW},
    DocStatus.REVIEW: {DocStatus.DRAFT, DocStatus.PUBLISHED},
    DocStatus.PUBLISHED: set(),
}

def advance_status(current: DocStatus, target: DocStatus) -> DocStatus:
    if target not in ALLOWED_TRANSITIONS[current]:
        raise ValueError(f"Illegal state transition: {current} -> {target}")
    return target
```

---

## 5. Fluent Interface (`typing.Self` + `dataclasses.replace`)

Combine `@dataclass(frozen=True)` with `dataclasses.replace` and `typing.Self` so chained builder/query methods return fresh instances and never corrupt reusable base templates:

```python
from dataclasses import dataclass, replace
from typing import Self

@dataclass(frozen=True, slots=True)
class Query:
    table: str
    clauses: tuple[str, ...] = ()
    limit_count: int | None = None

    def where(self, clause: str) -> Self:
        return replace(self, clauses=(*self.clauses, clause))

    def limit(self, count: int) -> Self:
        return replace(self, limit_count=count)

    def build(self) -> str:
        sql = f"SELECT * FROM {self.table}"
        if self.clauses:
            sql += " WHERE " + " AND ".join(self.clauses)
        if self.limit_count is not None:
            sql += f" LIMIT {self.limit_count}"
        return sql
```

---

## 6. Specification Pattern (Composable Business Rules with `&`, `|`, `~`)

Wrap reusable predicates in a generic `Spec[T]` supporting `&`, `|`, `~`, and `__call__` so complex eligibility rules stay DRY and read like domain English:

```python
from collections.abc import Callable

class Spec[T]:
    def __init__(self, predicate: Callable[[T], bool]) -> None:
        self._predicate = predicate

    def __call__(self, candidate: T) -> bool:
        return self._predicate(candidate)

    def __and__(self, other: "Spec[T]") -> "Spec[T]":
        return Spec(lambda x: self(x) and other(x))

    def __or__(self, other: "Spec[T]") -> "Spec[T]":
        return Spec(lambda x: self(x) or other(x))

    def __invert__(self) -> "Spec[T]":
        return Spec(lambda x: not self(x))

def rule[T](fn: Callable[[T], bool]) -> Spec[T]:
    return Spec(fn)
```

---

## 7. Retry Pattern (Exponential Backoff, Full Jitter & Idempotency)

* Retry **only transient** exceptions (`TimeoutError`, `ConnectionError`, HTTP 429/503)—never permanent validation/auth errors (`ValueError`, HTTP 400/401).
* Always add randomized **full jitter** (`random.uniform(0.0, base * 2**(attempt - 1))`) to avoid thundering-herd retry storms.
* **Idempotency Warning:** Never blindly retry non-idempotent mutations (payments, order creation) without passing an **Idempotency Key** downstream.
* **Production default:** Use **`tenacity`** (supports async, custom wait strategies, and logging hooks); use the zero-dependency version below only in minimal environments:

```python
from collections.abc import Callable
from functools import wraps
import random
import time

def retry_transient[**P, R](
    exceptions: tuple[type[Exception], ...],
    *,
    max_attempts: int = 3,
    base_delay: float = 0.5,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorator(fn: Callable[P, R]) -> Callable[P, R]:
        @wraps(fn)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            for attempt in range(1, max_attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except exceptions:
                    if attempt == max_attempts:
                        raise
                    delay = random.uniform(0.0, base_delay * (2 ** (attempt - 1)))
                    time.sleep(delay)
            raise AssertionError("Unreachable")
        return wrapper
    return decorator
```

---

## 8. Deferred Resource Loading (`@cached_property` & Local Imports)

*(For lazy streaming of large sequences via `yield` and `iter(callable, sentinel)`, see `references/02-data-structures-and-iteration.md` §5.1.)*

Defer heavy file parsing and optional heavy library imports (`pandas`, `torch`, `polars`) until actually accessed:

```python
from functools import cached_property
import json
from pathlib import Path

class AnalyticsReport:
    def __init__(self, data_path: Path) -> None:
        self.data_path = data_path  # Instant: zero I/O during __init__

    @cached_property
    def raw_records(self) -> list[dict[str, object]]:
        return json.loads(self.data_path.read_text(encoding="utf-8"))

    def to_dataframe(self):
        import polars as pl  # Lazy import: skipped unless method is called
        return pl.DataFrame(self.raw_records)
```

**Trade-offs:** Lazy loading defers missing-file/corrupt-config errors until first access—for critical startup configuration, **fail fast** eagerly. Note also that `@cached_property` does not acquire a thread lock in Python 3.12+.

---

## 9. Dictionary Dispatch Tables & Decorator Registries

Always define dispatch dictionaries **once at module scope** (never reconstruct a dict of lambdas inside a hot function). For extensible plugin/event systems, combine the dictionary with a self-registering decorator:

```python
from collections.abc import Callable
import json

type Exporter = Callable[[list[dict[str, object]]], str]
EXPORTERS: dict[str, Exporter] = {}

def register_exporter(fmt: str):
    def decorator(fn: Exporter) -> Exporter:
        if fmt in EXPORTERS:
            raise ValueError(f"Exporter already registered for: {fmt!r}")
        EXPORTERS[fmt] = fn
        return fn
    return decorator

@register_exporter("csv")
def export_csv(rows: list[dict[str, object]]) -> str:
    return "\n".join(",".join(map(str, r.values())) for r in rows)

@register_exporter("json")
def export_json(rows: list[dict[str, object]]) -> str:
    return json.dumps(rows)

def export_data(fmt: str, rows: list[dict[str, object]]) -> str:
    try:
        exporter = EXPORTERS[fmt]
    except KeyError as exc:
        raise ValueError(f"Unsupported format: {fmt!r}") from exc
    return exporter(rows)
```

> **Import-Side-Effect Note:** Decorated handlers register only when their module is imported—ensure plugin modules are imported at startup or discovered via `importlib.metadata.entry_points()`.

---

## 10. Functional Strategy & Parameter Normalization (`partial`, Closures, `__call__`)

For stateless strategies, define a `Callable` type alias instead of single-method classes. When different strategies require **different configuration parameters** (`window_size=5` vs. `max_price=150.0`), normalize them to one clean `Callable` signature without bloating caller signatures:

```python
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

type TradingStrategy = Callable[[list[float]], bool]

# Option 1: functools.partial (clean, inspectable, picklable)
def should_buy_avg(prices: list[float], *, window_size: int) -> bool:
    recent = prices[-window_size:]
    return bool(recent) and prices[-1] < (sum(recent) / len(recent))

avg_5_strategy: TradingStrategy = partial(should_buy_avg, window_size=5)

# Option 2: Closure (ideal when upfront validation or precomputation is needed)
def make_threshold_strategy(max_price: float) -> TradingStrategy:
    if max_price <= 0:
        raise ValueError("max_price must be positive")
    def decide(prices: list[float]) -> bool:
        return bool(prices) and prices[-1] < max_price
    return decide

# Option 3: Frozen callable dataclass (when rich config/introspection is needed)
@dataclass(frozen=True, slots=True)
class WindowAverageStrategy:
    window_size: int = 5

    def __call__(self, prices: list[float]) -> bool:
        recent = prices[-self.window_size:]
        return bool(recent) and prices[-1] < (sum(recent) / len(recent))
```

---

## 11. Command Pattern: Atomic `Batch` Rollback & Undo/Redo Controller

Command shines in financial ledgers, background job queues, macros, and editors. Pair a `Transaction` `Protocol` with an atomic composite `Batch` (automatically rolls back completed steps in reverse order if a later step fails) and an isolated `TransactionController`:

```python
from dataclasses import dataclass, field
from typing import Protocol

class Transaction(Protocol):
    def execute(self) -> None: ...
    def undo(self) -> None: ...

@dataclass
class Batch:
    """Composite Command: all-or-nothing execution with reverse rollback."""
    commands: list[Transaction] = field(default_factory=list)

    def execute(self) -> None:
        completed: list[Transaction] = []
        try:
            for cmd in self.commands:
                cmd.execute()
                completed.append(cmd)
        except Exception:
            for cmd in reversed(completed):
                cmd.undo()
            raise

    def undo(self) -> None:
        for cmd in reversed(self.commands):
            cmd.undo()

@dataclass
class TransactionController:
    undo_stack: list[Transaction] = field(default_factory=list)
    redo_stack: list[Transaction] = field(default_factory=list)

    def execute(self, tx: Transaction) -> None:
        tx.execute()
        self.undo_stack.append(tx)
        self.redo_stack.clear()

    def undo(self) -> None:
        if not self.undo_stack:
            return
        tx = self.undo_stack.pop()
        tx.undo()
        self.redo_stack.append(tx)

    def redo(self) -> None:
        if not self.redo_stack:
            return
        tx = self.redo_stack.pop()
        tx.execute()
        self.undo_stack.append(tx)
```
