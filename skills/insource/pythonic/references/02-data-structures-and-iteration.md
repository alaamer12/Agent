# Reference 02: Stdlib Data Structures, Python Data Model & Lazy Iteration

## Table of Contents
1. [Standard Library Data Structure Selection Guide](#1-standard-library-data-structure-selection-guide)
2. [Dictionary Internals, Key-Dependent Defaults & Multi-Criteria Sorting](#2-dictionary-internals-key-dependent-defaults--multi-criteria-sorting)
3. [The Python Data Model & `collections.abc` Custom Containers](#3-the-python-data-model--collectionsabc-custom-containers)
4. [Comprehensions: Readability Limits & Walrus Scoping](#4-comprehensions-readability-limits--walrus-scoping)
5. [Iterator Protocol, Generators, `yield from` & Avoiding `.send`/`.throw`](#5-iterator-protocol-generators-yield-from--avoiding-sendthrow)
6. [The Exhaustible Iterator Trap (Defensive Iteration)](#6-the-exhaustible-iterator-trap-defensive-iteration)
7. [`itertools` Playbook, Set Algebra & Simultaneous State Updates](#7-itertools-playbook-set-algebra--simultaneous-state-updates)

---

## 1. Standard Library Data Structure Selection Guide

Python favors friendly names (`list`, `dict`, `set`) that hide underlying data structures and algorithmic costs (`list` is a dynamic array, *not* a linked list). Choose the right stdlib primitive by access pattern:

| Need / Abstract Data Type | Pythonic Type | Time Complexity & Engineering Notes |
| :--- | :--- | :--- |
| General key-value map | `dict` | $O(1)$ avg lookup/insert/delete; preserves insertion order (3.7+ spec) |
| Auto-initialized missing keys | `collections.defaultdict(factory)` | Prefer over `dict.setdefault()` for internal state; avoids allocating unused defaults |
| Key-dependent missing defaults | Subclass `dict` + `__missing__(self, key)` | When default creation needs the key itself (e.g., lazy file/cache loading) |
| Read-only view over internal dict | `types.MappingProxyType(d)` | Zero-copy read-only facade; reflects live changes to underlying `d` |
| Layered lookup (CLI > env > defaults) | `collections.ChainMap(a, b, c)` | Searches left-to-right without copying; writes modify only the first mapping |
| Multiset / frequency bag | `collections.Counter` | `len(c)` = unique items; `c.total()` = sum of all counts |
| Mutable / hashable immutable set | `set` / `frozenset` | $O(1)$ membership; `frozenset` is hashable (valid dict key / nested set item). Use `set()`, never `{}` for an empty set |
| Single-thread LIFO Stack / FIFO Queue | `collections.deque` | True $O(1)$ at both ends (`append`, `pop`, `popleft`); **never** use `list.pop(0)` ($O(n)$ shift!) |
| Multi-thread producer-consumer queue | `queue.Queue`, `LifoQueue`, `PriorityQueue` | Built-in locking + backpressure (`maxsize`) |
| Single-thread Priority Queue | `heapq` (`heappush` / `heappop`) | $O(\log n)$ binary min-heap on a plain list; zero lock overhead |
| Binary search on sorted sequence | `bisect` (`bisect_left` / `bisect_right`) | $O(\log n)$ search vs. $O(n)$ linear `list.index()` |
| Tightly packed homogeneous numbers | `array.array` (or NumPy / Polars) | Compact contiguous C primitives; far less RAM than boxed `list[float]` |
| Zero-copy binary buffer slicing | `memoryview` + `bytearray` | Slicing `bytes` copies $O(n)$; slicing `memoryview` is $O(1)$ zero-copy |
| Binary C struct wire serialization | `struct.Struct` | Packs/unpacks fixed-width binary protocols (`Struct(">I2f")`) |

---

## 2. Dictionary Internals, Key-Dependent Defaults & Multi-Criteria Sorting

### 2.1 Hash + Equality Identity Semantics
Python dicts consider two keys identical **if and only if** `hash(k1) == hash(k2)` **and** `k1 == k2`. When overwriting an existing key's value, Python **preserves the original key object**.
Because `bool` subclasses `int` (`True == 1 == 1.0` and `hash(True) == hash(1) == hash(1.0) == 1`):
```python
assert {True: "yes", 1: "no", 1.0: "maybe"} == {True: "maybe"}
```
**Invariant:** Any custom class implementing `__eq__` and `__hash__` must guarantee `a == b` implies `hash(a) == hash(b)`, and hashed fields must be immutable (which `@dataclass(frozen=True)` enforces automatically).

### 2.2 Handling Missing Keys: `get()` vs. `defaultdict` vs. `__missing__`
1. **External dict you don't control:** Prefer `d.get(key, default)` (or `if (items := d.get(key)) is None:`) over `key in d` (double hash lookup) or `setdefault()` (confusing name + always evaluates its default argument even when the key exists!).
2. **Internal state with uniform defaults:** Use `defaultdict(list)` or `defaultdict(set)`.
3. **Key-dependent defaults (where `defaultdict`'s zero-arg factory cannot see `key`):** Subclass `dict` and implement `__missing__`:

```python
from pathlib import Path

class LazyTextStore(dict[Path, str]):
    def __missing__(self, path: Path) -> str:
        text = path.read_text(encoding="utf-8")
        self[path] = text
        return text
```

### 2.3 Merging Dicts & Insertion-Order Duck-Typing Caveats
* **Non-mutating merge (Python 3.9+):** `merged = defaults | env_overrides` (right-hand side wins; prefer over `{**a, **b}` or `.update()` chains).
* **Insertion-order caution:** Built-in `dict` guarantees insertion order, but arbitrary `collections.abc.MutableMapping` implementations (like a sorted map) do not. Never assume `next(iter(mapping))` returns the first-inserted key unless the parameter is explicitly typed as `dict[K, V]` rather than `Mapping[K, V]`.

### 2.4 Complex Sorting (`key=` & Timsort Stability)
* Use `key=lambda item: (-item.weight, item.name)` (or `operator.attrgetter` / `itemgetter`) to sort by multiple criteria with mixed directions when numeric negation applies.
* When a field cannot be negated with unary `-` (e.g., strings descending + weight ascending), exploit Python's **stable Timsort**: call `.sort()` from lowest-priority criterion first to highest-priority criterion last:
  ```python
  tools.sort(key=lambda t: t.name)                   # Secondary: name ascending
  tools.sort(key=lambda t: t.weight, reverse=True)   # Primary: weight descending
  ```

---

## 3. The Python Data Model & `collections.abc` Custom Containers

Pythonic containers speak built-in syntax (`len()`, `in`, `for`, `[]`, `bool()`, `repr()`) via dunder methods instead of custom Java-style methods (`.size()`, `.getAt(i)`).

* **Always implement `__repr__` first** using `f"{self.__class__.__name__}(...{val!r})"`: `__repr__` is unambiguous for developers and containers (`[obj]` always calls `repr(obj)`), and Python automatically falls back to `__repr__` whenever `__str__` is absent.
* **Inherit from `collections.abc`** (`Sequence`, `MutableSequence`, `Mapping`, `MutableMapping`, `Set`) for custom container types: implementing only the required abstract methods (e.g., `__getitem__` and `__len__` for `Sequence`) grants `__iter__`, `__contains__`, `__reversed__`, `.index()`, and `.count()` automatically:

```python
from collections.abc import Sequence
from typing import overload

class CardDeck(Sequence[str]):
    def __init__(self, cards: Sequence[str]) -> None:
        self._cards = tuple(cards)

    def __len__(self) -> int:
        return len(self._cards)

    @overload
    def __getitem__(self, index: int) -> str: ...
    @overload
    def __getitem__(self, index: slice) -> "CardDeck": ...

    def __getitem__(self, index: int | slice) -> "str | CardDeck":
        if isinstance(index, slice):
            return CardDeck(self._cards[index])
        return self._cards[index]

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({list(self._cards)!r})"
```

---

## 4. Comprehensions: Readability Limits & Walrus Scoping

* **Prefer comprehensions over `map`/`filter` + `lambda`:** `[x * x for x in xs if x % 2 == 0]` is clearer and faster than `list(map(lambda x: x * x, filter(lambda x: x % 2 == 0, xs)))`. (Built-in single-arg functions like `map(str.strip, lines)` are still fine.)
* **Maximum two control subexpressions:** Allow at most two `for`/`if` clauses (two loops, two conditions, or one loop + one condition). Beyond that, write explicit `for`/`if` loops or a generator function.
* **Walrus `:=` inside comprehensions:** Place `:=` in the **`if` filter clause** to compute once and reuse in the output expression:
  ```python
  stock = {"nails": 125, "screws": 35, "clips": 3}
  order = ["screws", "clips"]

  shippable = {
      name: batches
      for name in order
      if (batches := stock.get(name, 0) // 8) > 0
  }
  ```
  *Avoid* placing `:=` in the value expression without an `if`—unlike regular comprehension loop variables, walrus targets leak into the enclosing scope.

---

## 5. Iterator Protocol, Generators, `yield from` & Avoiding `.send`/`.throw`

### 5.1 Mechanics & Lazy Pipelines
A `for x in obj:` loop calls `iter(obj)` (`__iter__`), then repeatedly calls `next(it)` (`__next__`) until `StopIteration`. Prefer **generator functions (`yield`)** and **generator expressions (`(x for x in ...)`)** over boilerplate iterator classes—they suspend local state between items and stream arbitrarily large files in $O(1)$ RAM.

* **Drop redundant parentheses** when a generator expression is a function's sole argument: `sum(x * x for x in range(100))`.
* **Compose nested generators with `yield from`:** Cleaner and ~10–15% faster than manual `for x in child(): yield x`:
  ```python
  from collections.abc import Iterator

  def animation_deltas() -> Iterator[float]:
      yield from (5.0 for _ in range(4))
      yield from (0.0 for _ in range(3))
      yield from (3.0 for _ in range(2))
  ```
* **Convert C-style sentinel APIs with two-argument `iter(callable, sentinel)`:**
  ```python
  from collections.abc import Iterator
  from functools import partial
  from pathlib import Path

  def stream_blocks(path: Path, size: int = 4096) -> Iterator[bytes]:
      with path.open("rb") as handle:
          yield from iter(partial(handle.read, size), b"")
  ```
* **Avoid `gen.send()` and `gen.throw()`:** Mixing `send()` with `yield from` emits unexpected `None` values at sub-generator transitions, and `throw()` produces tangled exception-based control flow. Instead:
  * Pass an input `Iterator` into cascading generators when streaming external inputs.
  * Write a small iterable class (`__iter__` + `.reset()`) when external callers must trigger state transitions.

---

## 6. The Exhaustible Iterator Trap (Defensive Iteration)

Iterators are **one-shot stateful streams**. Iterating an exhausted generator produces `[]` silently with no error:

```python
from collections.abc import Iterable, Iterator

# ❌ Bug: sum(numbers) exhausts a generator; the comprehension sees nothing and returns []!
def normalize_buggy(numbers: Iterable[float]) -> list[float]:
    total = sum(numbers)
    return [100.0 * x / total for x in numbers]
```

Choose one of two explicit defenses based on expected data size:
1. **Fits in memory:** Materialize once (`values = list(numbers)`) or type the parameter as `Sequence[float]`.
2. **Huge / streaming input (must not copy into RAM):** Reject one-shot iterators explicitly and require a **reusable iterable container** whose `__iter__` yields a fresh generator each pass:

```python
from collections.abc import Iterable, Iterator
from pathlib import Path

class NumbersFile:
    """Reusable iterable container: each `iter()` opens a fresh stream."""
    def __init__(self, path: Path) -> None:
        self._path = path

    def __iter__(self) -> Iterator[float]:
        with self._path.open(encoding="utf-8") as handle:
            for line in handle:
                yield float(line)

def normalize_streaming(numbers: Iterable[float]) -> list[float]:
    if isinstance(numbers, Iterator):  # equivalent to `iter(numbers) is numbers`
        raise TypeError("Expected a reusable iterable container, not a one-shot Iterator")
    total = sum(numbers)
    if total == 0:
        raise ValueError("Cannot normalize zero-sum data")
    return [100.0 * x / total for x in numbers]
```

---

## 7. `itertools` Playbook, Set Algebra & Simultaneous State Updates

### 7.1 Traversal & `itertools` Essentials
* Never loop with `for i in range(len(items)):` — use `for item in items:`, `enumerate(items, start=1)`, or `zip(a, b, strict=True)` (Python 3.10+ catches silent truncation bugs!).
* Never mutate a `list` or `dict` while iterating over it—filter into a new collection or iterate over a snapshot (`for k in list(d):`).
* Reach for `itertools` before writing nested loops:
  * **Linking:** `chain`, `chain.from_iterable`, `repeat`, `cycle`, `zip_longest(a, b, fillvalue=None)` (when unequal lengths should pad).
  * **Filtering & Windowing:** `islice` (slice iterators lazily), `takewhile`, `dropwhile`, `filterfalse`, `batched(iterable, n)` (Python 3.12+ chunking!), `pairwise` (sliding pairs).
  * **Combinatorics & Folding:** `accumulate`, `product` (replaces nested Cartesian loops), `permutations`, `combinations`.

### 7.2 Set Algebra & Atomic Tuple Updates
```python
# Set algebra beats nested loops for diffs, intersections, and permission checks
required_scopes = {"read", "write", "admin"}
granted_scopes = {"read", "write"}
missing_scopes = required_scopes - granted_scopes   # {'admin'}
is_authorized = required_scopes <= granted_scopes   # False

# Atomic simultaneous state transition (no temporary variable, no ordering bug)
def fibonacci(count: int):
    curr, nxt = 0, 1
    for _ in range(count):
        yield curr
        curr, nxt = nxt, curr + nxt
```

### 1.1 Concrete Stdlib Patterns (`deque`, `heapq`, `bisect`, `ChainMap`, `MappingProxyType`, `memoryview`)

```python
from bisect import bisect_left
from collections import ChainMap, Counter, deque
from dataclasses import dataclass, field
import heapq
from types import MappingProxyType

# 1. O(1) FIFO queue & bounded sliding window with deque
recent_events: deque[str] = deque(maxlen=3)
for ev in ("a", "b", "c", "d"):
    recent_events.append(ev)  # Automatically drops oldest -> deque(['b', 'c', 'd'])
oldest = recent_events.popleft()  # O(1), unlike list.pop(0) which is O(n)

# 2. O(log n) priority queue with heapq + tie-safe dataclass
@dataclass(order=True, frozen=True, slots=True)
class PrioritizedTask:
    priority: int
    seq: int
    payload: dict[str, object] = field(compare=False)

heap: list[PrioritizedTask] = []
heapq.heappush(heap, PrioritizedTask(2, 1, {"job": "email"}))
heapq.heappush(heap, PrioritizedTask(1, 2, {"job": "charge_card"}))
next_task = heapq.heappop(heap)  # PrioritizedTask(priority=1, ...)

# 3. O(log n) binary search on sorted sequences with bisect
def sorted_contains[T](sorted_seq: list[T], target: T) -> bool:
    idx = bisect_left(sorted_seq, target)
    return idx < len(sorted_seq) and sorted_seq[idx] == target

# 4. Layered read-only config lookup without copying dicts
cli_args = {"timeout": 5}
env_vars = {"timeout": 30, "retries": 3}
defaults = {"timeout": 60, "retries": 1, "debug": False}
effective = ChainMap(cli_args, env_vars, defaults)
assert effective["timeout"] == 5 and effective["retries"] == 3

# 5. Zero-copy read-only view over internal state
_internal_registry = {"v1": "legacy", "v2": "current"}
PUBLIC_REGISTRY = MappingProxyType(_internal_registry)

# 6. Zero-copy binary slicing with memoryview + bytearray
buf = bytearray(1024)
view = memoryview(buf)
header_slice = view[:64]   # O(1) zero-copy view; writing updates `buf` directly
```

### 7.3 `itertools.batched` & The `itertools.groupby` Sorting Trap
```python
from itertools import batched, groupby

# Python 3.12+: Lazy fixed-size batching (ideal for bulk DB inserts / API calls)
for batch in batched(range(10), 4):
    # Yields (0, 1, 2, 3), (4, 5, 6, 7), (8, 9)
    ...

# CRITICAL CAVEAT: itertools.groupby ONLY groups *consecutive* equal keys!
# Always sort by the exact same key function first.
rows = [("eng", "Amr"), ("ops", "Sara"), ("eng", "Omar")]
rows_sorted = sorted(rows, key=lambda r: r[0])
grouped = {
    dept: [name for _, name in members]
    for dept, members in groupby(rows_sorted, key=lambda r: r[0])
}
# {'eng': ['Amr', 'Omar'], 'ops': ['Sara']}
```
