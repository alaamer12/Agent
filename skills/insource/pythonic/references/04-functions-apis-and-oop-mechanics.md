# Reference 04: Function Signatures, API Discipline & Deep Python OOP Mechanics

## Table of Contents
1. [Pythonic API Signatures: Postel's Law, `/`, `*` & `*args`/`**kwargs`](#1-pythonic-api-signatures-postels-law---argskwargs)
2. [Error Semantics: Raising Exceptions Over `None` & Root Package Hierarchies](#2-error-semantics-raising-exceptions-over-none--root-package-hierarchies)
3. [Closures, LEGB Scoping & `nonlocal` vs. Callable Objects (`__call__`)](#3-closures-legb-scoping--nonlocal-vs-callable-objects-__call__)
4. [Class Mechanics: Variable Shadowing, Method Types, `super()` & Mix-ins](#4-class-mechanics-variable-shadowing-method-types-super--mix-ins)
5. [`__slots__` Memory Optimization & Caveats](#5-__slots__-memory-optimization--caveats)
6. [Descriptors (`__set_name__`) & Dynamic Attribute Hooks](#6-descriptors-__set_name__--dynamic-attribute-hooks)
7. [Replacing Metaclasses with `__init_subclass__` and Class Decorators](#7-replacing-metaclasses-with-__init_subclass__-and-class-decorators)

---

## 1. Pythonic API Signatures: Postel's Law, `/`, `*` & `*args`/`**kwargs`

### 1.1 Postel's Law ("Accept General, Return Specific")
* **Parameters:** Annotate with abstract `collections.abc` protocols (`Iterable[T]`, `Sequence[T]`, `Mapping[K, V]`, `os.PathLike[str]`) so callers can pass lists, tuples, generators, views, or custom mappings freely.
* **Return types:** Return concrete types (`list[T]`, `dict[K, V]`, `tuple[T, ...]`, `Path`) or `Iterator[T]` for lazy streams.

### 1.2 Positional-Only (`/`) & Keyword-Only (`*`) Boundaries
* Place `/` after required positional arguments whose parameter names are internal details you want freedom to rename later without breaking callers.
* Place `*` before optional switches/flags so call sites read like English (`delete_user(42, hard_delete=True, notify=False)` instead of `delete_user(42, True, False)`).

```python
def safe_divide(
    numerator: float,
    denominator: float,
    /,
    ndigits: int = 10,
    *,
    ignore_overflow: bool = False,
    ignore_zero_division: bool = False,
) -> float:
    try:
        return round(numerator / denominator, ndigits)
    except OverflowError:
        if ignore_overflow:
            return 0.0
        raise
    except ZeroDivisionError:
        if ignore_zero_division:
            return float("inf")
        raise
```

### 1.3 `*args`, `**kwargs` & Argument Unpacking Caveats
* **`*args` exhausts generators into a `tuple`:** Never pass a huge generator via `fn(*gen)`—it loads every element into RAM before the function even starts.
* **Never add new positional parameters before `*args`:** Doing so silently shifts arguments for all existing callers. Always extend `*args` functions using **keyword-only** parameters after `*args`.
* **Argument unpacking (`*seq`, `**mapping`):** Great for forwarding arguments in wrappers/decorators and bridging plain dicts/tuples into functions cleanly.

---

## 2. Error Semantics: Raising Exceptions Over `None` & Root Package Hierarchies

### 2.1 Prefer Raising Exceptions to Returning `None`
Returning `None` to signal failure is a classic Python bug factory whenever a valid return value can be falsy (`0`, `0.0`, `""`, `[]`):

```python
# ❌ Bug: caller writes `if not result:` and treats valid 0.0 / 5 == 0.0 as an error!
def divide_none(a: float, b: float) -> float | None:
    try:
        return a / b
    except ZeroDivisionError:
        return None

# ✅ Pythonic: Raise a semantic exception; return type is strictly `float`
def divide(a: float, b: float) -> float:
    """Divide `a` by `b`. Raises `ValueError` if `b` is zero."""
    try:
        return a / b
    except ZeroDivisionError as exc:
        raise ValueError("Denominator cannot be zero") from exc
```

### 2.2 Root Package Exception Hierarchies & Explicit Chaining
Every reusable library or domain module should define **one root exception class** so callers can catch any failure from your API without using a dangerous bare `except Exception:`:

```python
class BillingError(Exception):
    """Base exception for all billing domain failures."""

class InsufficientFundsError(BillingError):
    def __init__(self, account_id: str, required_cents: int, available_cents: int) -> None:
        super().__init__(
            f"Account {account_id} needs {required_cents}c but only has {available_cents}c"
        )
        self.account_id = account_id
        self.required_cents = required_cents
        self.available_cents = available_cents

class CardDeclinedError(BillingError):
    """Raised when the upstream payment processor declines a charge."""
```

Always translate lower-level exceptions with **`raise DomainError(...) from exc`** (or `from None` only when deliberately hiding sensitive internal tracebacks).

---

## 3. Closures, LEGB Scoping & `nonlocal` vs. Callable Objects (`__call__`)

Python resolves name *reads* in **LEGB** order (Local -> Enclosing -> Global -> Built-in), but **assigning to a name inside a function always binds a new local variable** unless declared `nonlocal` (enclosing function scope) or `global` (module scope).

* Keep `nonlocal` strictly for tiny 5-line closures.
* Once a hook or callback maintains mutable state across invocations, **replace the `nonlocal` closure with a small class implementing `__call__`**—state becomes explicit, inspectable, and clean to test:

```python
from collections import defaultdict

class MissingKeyCounter:
    """Callable hook for defaultdict that tracks how many missing keys were created."""
    def __init__(self) -> None:
        self.added = 0

    def __call__(self) -> int:
        self.added += 1
        return 0

counter = MissingKeyCounter()
totals: defaultdict[str, int] = defaultdict(counter, {"green": 12})
totals["red"] += 5
assert counter.added == 1
```

---

## 4. Class Mechanics: Variable Shadowing, Method Types, `super()` & Mix-ins

### 4.1 Class Variable vs. Instance Variable Shadowing Pitfall
Class attributes live on the class namespace and are shared by all instances. Assigning `self.num_instances += 1` reads the class variable, adds `1`, and writes a brand-new **instance attribute** that silently shadows the class attribute!

```python
class CountedObject:
    num_instances = 0

    def __init__(self) -> None:
        # ✅ Mutate explicitly on the class, never `self.num_instances += 1`!
        type(self).num_instances += 1
```

### 4.2 Instance Methods vs. `@classmethod` vs. `@staticmethod`
* **Instance method (`self`):** Accesses and mutates instance state (and class state via `type(self)`).
* **`@classmethod` (`cls`):** Ideal for **alternative constructors** (`Pizza.margherita()`) and **polymorphic subclass construction** (calling `cls(...)` instead of hardcoding the class name, so subclasses automatically construct instances of themselves).
* **`@staticmethod` (no `self` or `cls`):** Communicates and enforces that a helper is pure and independent of instance/class state—trivial to unit-test without constructing an instance.

### 4.3 Always Initialize Parents with Zero-Arg `super()`
Calling `Parent.__init__(self, ...)` directly breaks under multiple or diamond inheritance by invoking the top base class's `__init__` multiple times. Zero-argument `super().__init__(...)` follows Python's deterministic **C3 MRO linearization** (`cls.mro()`), guaranteeing every ancestor initializes exactly once in predictable order.

### 4.4 Prefer Stateless Mix-ins & `_protected` Over `__private`
* **Stateless Mix-ins:** Avoid stateful multiple inheritance. If composing reusable capabilities across unrelated classes, keep mix-ins stateless (no `__init__`, no instance fields) with pluggable hook methods subclasses can override via `super()`.
* **Consenting Adults (`_protected` vs. `__private`):** Prefer single-underscore `_protected` attributes and document internal subclass contracts. Reserve `__double_leading` name mangling solely for public base classes where unpredictable third-party subclasses might collide with generic attribute names like `value`.

---

## 5. `__slots__` Memory Optimization & Caveats

By default, every Python object stores its attributes in a per-instance hash table (`__dict__`), consuming significant memory when allocating millions of small objects. Setting `slots=True` on `@dataclass` (or defining `__slots__ = ("x", "y")`) replaces `__dict__` with a compact fixed-offset C array (often **40–60% less RAM** and faster attribute access).

**Caveats to know:**
* Instances cannot receive arbitrary undeclared attributes at runtime (`AttributeError`).
* Every subclass in an inheritance chain must also declare `__slots__ = (...)` (even empty `()`) or Python re-creates `__dict__`.
* Objects with `__slots__` do not support `weakref` unless `"__weakref__"` is explicitly included in `__slots__`.

---

## 6. Descriptors (`__set_name__`) & Dynamic Attribute Hooks

### 6.1 Reusable Validation via Descriptors + `__set_name__`
When multiple attributes across one or more classes share the same `@property` validation logic, extract a **descriptor** (`__get__`, `__set__`) and implement **`__set_name__(self, owner, name)`**. Python invokes `__set_name__` automatically at class creation time, allowing per-instance storage directly on `instance.__dict__` (zero `WeakKeyDictionary` boilerplate, zero metaclass):

```python
class BoundedInt:
    def __init__(self, *, low: int = 0, high: int = 100) -> None:
        self._low = low
        self._high = high
        self._attr = ""

    def __set_name__(self, owner: type, name: str) -> None:
        self._attr = f"_{name}"

    def __get__(self, instance: object | None, owner: type) -> object:
        if instance is None:
            return self
        return getattr(instance, self._attr, self._low)

    def __set__(self, instance: object, value: int) -> None:
        if not (self._low <= value <= self._high):
            raise ValueError(f"{self._attr[1:]} must be in {self._low}..{self._high}, got {value}")
        setattr(instance, self._attr, value)

class ExamScores:
    math = BoundedInt(low=0, high=100)
    physics = BoundedInt(low=0, high=100)
```

### 6.2 `__getattr__` vs. `__getattribute__` vs. `__setattr__`
* **`__getattr__(self, name)`:** Triggered **only when an attribute is missing** from `self.__dict__` (ideal for lazy schemaless record loading; call `setattr(self, name, val)` to cache it for fast subsequent lookups).
* **`__getattribute__(self, name)` & `__setattr__(self, name, value)`:** Triggered on **every** attribute read/write. Always fetch/set internal backing state via **`super().__getattribute__("_data")`** and **`super().__setattr__(...)`**—reading `self._data` inside `__getattribute__` causes an immediate `RecursionError`.

---

## 7. Replacing Metaclasses with `__init_subclass__` and Class Decorators

Custom metaclasses (`class Meta(type):`) rarely compose: inheriting from two classes with unrelated metaclasses crashes with `TypeError: metaclass conflict`. Replace 95% of metaclass use cases with two composable Python 3.6+ features:

1. **`__init_subclass__` (Subclass validation & auto-registration):** Always call `super().__init_subclass__(**kwargs)` so multiple/diamond inheritance composes cleanly.
2. **Class Decorators (Class-wide method wrapping/augmentation):** Simple `def decorate(cls): ... return cls` functions compose cleanly with any number of other decorators and even existing metaclasses (like `ABCMeta`).

```python
class Codec:
    _registry: dict[str, type["Codec"]] = {}

    def __init_subclass__(cls, *, format_name: str, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        if format_name in Codec._registry:
            raise ValueError(f"Duplicate codec registered: {format_name!r}")
        Codec._registry[format_name] = cls

class ParquetCodec(Codec, format_name="parquet"):
    pass
```

### 4.5 Polymorphic `@classmethod` Constructors (Generic Factory Without Coupling)
Because Python supports only a single `__init__`, use `@classmethod` polymorphism (`cls(...)`) to wire generic pipelines without hardcoding concrete classes:

```python
from collections.abc import Iterator
from pathlib import Path

class InputSource:
    def read(self) -> str:
        raise NotImplementedError

    @classmethod
    def generate_inputs(cls, config: dict[str, str]) -> Iterator["InputSource"]:
        raise NotImplementedError

class FileInputSource(InputSource):
    def __init__(self, path: Path) -> None:
        self.path = path

    def read(self) -> str:
        return self.path.read_text(encoding="utf-8")

    @classmethod
    def generate_inputs(cls, config: dict[str, str]) -> Iterator["FileInputSource"]:
        for file_path in sorted(Path(config["data_dir"]).iterdir()):
            if file_path.is_file():
                yield cls(file_path)  # Calls subclass constructor polymorphically!
```

### 4.6 Diamond Inheritance with `super()` & Stateless Mix-in Composition
```python
import json

class BaseValue:
    def __init__(self, value: int) -> None:
        self.value = value

class TimesSeven(BaseValue):
    def __init__(self, value: int) -> None:
        super().__init__(value)
        self.value *= 7

class PlusNine(BaseValue):
    def __init__(self, value: int) -> None:
        super().__init__(value)
        self.value += 9

class Combined(TimesSeven, PlusNine):
    """MRO: Combined -> TimesSeven -> PlusNine -> BaseValue -> object.
    BaseValue.__init__ runs ONCE; PlusNine adds 9, then TimesSeven multiplies by 7."""
    def __init__(self, value: int) -> None:
        super().__init__(value)

assert Combined(5).value == 7 * (5 + 9)  # 98

# Stateless Mix-in example (no __init__, pluggable hooks)
class ToDictMixin:
    def to_dict(self) -> dict[str, object]:
        return {k: self._convert(v) for k, v in self.__dict__.items()}

    def _convert(self, value: object) -> object:
        if isinstance(value, ToDictMixin):
            return value.to_dict()
        if isinstance(value, list):
            return [self._convert(i) for i in value]
        return value

class JsonMixin:
    def to_json(self) -> str:
        return json.dumps(self.to_dict())  # type: ignore[attr-defined]
```

### 7.1 Composable Class Decorator Over Metaclass (Method-Wide Wrapping)
```python
from functools import wraps
import types

_WRAP_TYPES = (
    types.FunctionType,
    types.MethodType,
    types.BuiltinFunctionType,
    types.MethodDescriptorType,
)

def _trace_method(fn):
    if getattr(fn, "_is_traced", False):
        return fn
    @wraps(fn)
    def wrapper(*args, **kwargs):
        result = fn(*args, **kwargs)
        print(f"{fn.__name__} -> {result!r}")
        return result
    wrapper._is_traced = True  # type: ignore[attr-defined]
    return wrapper

def trace_public_methods[T: type](cls: T) -> T:
    """Composes freely with any metaclass (including ABCMeta) and other decorators."""
    for name, attr in list(vars(cls).items()):
        if not name.startswith("_") and isinstance(attr, _WRAP_TYPES):
            setattr(cls, name, _trace_method(attr))
    return cls
```
