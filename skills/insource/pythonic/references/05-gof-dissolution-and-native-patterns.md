# Reference 05: GoF Pattern Dissolution & Native Python Architectural Patterns

## Table of Contents
1. [How Classic Gang of Four (GoF) Patterns Dissolve in Python](#1-how-classic-gang-of-four-gof-patterns-dissolve-in-python)
2. [Jack Diederich's Rule: "Stop Writing Classes"](#2-jack-diederichs-rule-stop-writing-classes)
3. [Why Classical Singletons Fail & Their Pythonic Alternatives](#3-why-classical-singletons-fail--their-pythonic-alternatives)
4. [The Private `object()` Sentinel Pattern](#4-the-private-object-sentinel-pattern)
5. [Plain Attributes + `@property` Over `get_x()` / `set_x()`](#5-plain-attributes--property-over-get_x--set_x)
6. [Separating Business Logic from Administrative Logic (Decorators & Context Managers)](#6-separating-business-logic-from-administrative-logic-decorators--context-managers)

---

## 1. How Classic Gang of Four (GoF) Patterns Dissolve in Python

Many Gang of Four (GoF) patterns exist solely to compensate for C++98 and Java 1.4 lacking first-class functions, modules as objects, generators, and dynamic binding. In Python, they dissolve into native language features:

| Classic GoF Pattern | C++ / Java Boilerplate | Idiomatic Python Equivalent |
| :--- | :--- | :--- |
| **Singleton** | Private constructor + `getInstance()` + lock | Dependency Injection, **Python module** (`sys.modules`), Prebound Methods, or `@lru_cache(maxsize=1)` |
| **Strategy** | `IStrategy` interface + concrete strategy classes | **Plain functions**, `Callable`, `functools.partial`, or dispatch `dict` |
| **Factory** | `AbstractFactory` + `ConcreteFactory` hierarchy | **Classes are callables** (`cls(*args)`) or simple factory functions |
| **Decorator** | Wrapper class hierarchy implementing interface | **`@decorator` syntax** with `@functools.wraps` |
| **Iterator** | Custom `Iterator` class with `hasNext()` / `next()` | **Generator functions (`yield`)** and generator expressions |
| **Command** | `Command` interface + `execute()` wrapper classes | **Closures** or `functools.partial` (use classes only when undo/audit state is needed) |
| **Template Method** | Abstract base class with overridable hook methods | **Higher-order function** accepting callback parameters |

---

## 2. Jack Diederich's Rule: "Stop Writing Classes"

> *"If a class has only two methods and one of them is `__init__`, it is not a class—it is a function wearing a trench coat."*

```python
# ❌ Boilerplate two-method class
class PrefixFormatter:
    def __init__(self, prefix: str) -> None:
        self.prefix = prefix

    def format(self, message: str) -> str:
        return f"[{self.prefix}] {message}"

# ✅ Idiomatic closure
def make_formatter(prefix: str):
    def format_message(message: str) -> str:
        return f"[{prefix}] {message}"
    return format_message
```

Graduate from a function/closure to a `@dataclass` only when you need **multiple cohesive methods**, **mutable state transitions**, or **rich introspection**.

---

## 3. Why Classical Singletons Fail & Their Pythonic Alternatives

Classical GoF Singletons (`__new__` overrides or metaclasses) are **disguised global state**. They hide dependencies, cause order-dependent leaks between unit tests, and tightly couple every caller to `MySingleton.get_instance()`.

### 3.1 Dependency Injection from the Composition Root (Best for Services & I/O)
Instantiate the shared resource **once** at startup (`main.py`) and pass it explicitly to consumers (see `references/09-architecture-solid-and-ai-agents.md` §5).

### 3.2 Module-Level Objects & The Prebound Method Pattern (Stdlib Idiom)
Python modules are imported once and cached in `sys.modules`. Standard library modules (`random`, `calendar`, `reprlib`, `secrets`) encapsulate state in a class, instantiate **one private default instance** at module scope, and expose its bound methods as top-level module functions—giving casual callers zero-ceremony functions (`random.randint(...)`) while power users and tests can construct isolated instances (`random.Random(42)`):

```python
class SequenceGenerator:
    def __init__(self, start: int = 0) -> None:
        self._current = start

    def next_id(self) -> int:
        self._current += 1
        return self._current

    def reset(self, value: int = 0) -> None:
        self._current = value

_default_generator = SequenceGenerator()

# Expose bound methods at module scope
next_id = _default_generator.next_id
reset = _default_generator.reset
```

> **Import-Time Safety Rule:** Never open network sockets, connect to databases, or perform heavy I/O inside a module-level prebound instance. Keep import-time instances pure and in-memory.

### 3.3 Lazy Cached Factory (`@functools.lru_cache(maxsize=1)`)
Ideal for immutable settings/configuration factories (pairs cleanly with FastAPI `Depends`), with one-line test isolation via `.cache_clear()`:

```python
from dataclasses import dataclass
from functools import lru_cache

@dataclass(frozen=True, slots=True)
class Settings:
    db_url: str = "sqlite:///app.db"

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
```

---

## 4. The Private `object()` Sentinel Pattern

When `None` is a valid domain value (JSON fields, cache entries, optional overrides), `default=None` cannot distinguish "argument omitted" from "caller explicitly passed `None`." Use a private `object()` sentinel (or a single-member `Enum` if you want clean static typing with `Literal`):

```python
from enum import Enum

class _MissingType(Enum):
    TOKEN = 0

_MISSING = _MissingType.TOKEN

def pop_setting[T](
    settings: dict[str, T],
    key: str,
    default: T | _MissingType = _MISSING,
) -> T:
    if key in settings:
        return settings.pop(key)
    if default is _MISSING:
        raise KeyError(f"Required setting missing: {key!r}")
    return default
```

---

## 5. Plain Attributes + `@property` Over `get_x()` / `set_x()`

Never write Java-style `get_ohms()` / `set_ohms()` accessors. Start with plain public attributes; upgrade to `@property` later if you need validation, immutability, or backward-compatible migration of an existing attribute into a computed value—without breaking any caller's syntax:

```python
class CelsiusReading:
    def __init__(self, celsius: float) -> None:
        self.celsius = celsius  # Invokes @celsius.setter immediately during __init__!

    @property
    def celsius(self) -> float:
        return self._celsius

    @celsius.setter
    def celsius(self, value: float) -> None:
        if value < -273.15:
            raise ValueError("Temperature cannot be below absolute zero (-273.15 C)")
        self._celsius = value

    @property
    def fahrenheit(self) -> float:
        return (self._celsius * 9.0 / 5.0) + 32.0
```

**Rule of Least Surprise for `@property`:**
* Keep `@property` getters **fast and side-effect-free**—never run network/DB I/O or mutate unrelated attributes inside a property getter (use a regular method for slow work).
* If multiple attributes share identical validation, graduate to a `__set_name__` descriptor (see `references/04-functions-apis-and-oop-mechanics.md` §6.1).

---

## 6. Separating Business Logic from Administrative Logic (Decorators & Context Managers)

Keep **business logic** (domain computation) cleanly separated from **administrative logic** (logging, auth, caching, retries, timing, locks, transactions, file/socket cleanup).

### 6.1 Debuggable Decorators (`@functools.wraps`) & The `@lru_cache` Method Leak Trap
* **Always apply `@functools.wraps(fn)`** inside every decorator wrapper so `__name__`, `__doc__`, `__annotations__`, `help()`, debuggers, and `pickle` continue working.
* **Stacking order:** Stacked decorators apply **bottom-to-top** (`@outer` above `@inner` equals `outer(inner(fn))`).
* **Critical Memory Leak Trap — Never put `@functools.lru_cache` directly on an instance method:** The cache lives on the *class* and stores `self` as part of the cache key, pinning every instance in memory forever so it can never be garbage-collected! Instead, cache a pure `@staticmethod` / module function, or use `@functools.cached_property` for zero-arg per-instance caching.

### 6.2 Context Managers: `with`, `@contextmanager`, `suppress` & `ExitStack`
* Use `with` for every acquire/release `try...finally` lifecycle (files, locks, DB transactions, temporary directories, clean stateful DSLs).
* Use **`contextlib.suppress(FileNotFoundError)`** instead of `try: ... except FileNotFoundError: pass`.
* Use **`contextlib.ExitStack` / `AsyncExitStack`** whenever you must manage a **dynamic** number of context managers (e.g., opening a variable list of files or conditionally acquiring a lock) without nested `with` pyramids:

```python
from contextlib import ExitStack, contextmanager
from pathlib import Path
import time

@contextmanager
def measure_latency(label: str):
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        print(f"[{label}] {elapsed_ms:.2f} ms")

def merge_files(input_paths: list[Path], output_path: Path) -> None:
    """Safely opens an arbitrary number of input files and guarantees all close."""
    with ExitStack() as stack:
        readers = [stack.enter_context(p.open(encoding="utf-8")) for p in input_paths]
        writer = stack.enter_context(output_path.open("w", encoding="utf-8"))
        for reader in readers:
            writer.writelines(reader)
```
