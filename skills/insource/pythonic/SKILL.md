---
name: pythonic
last_updated_at: 2026/12/17
description: >-
  Write, refactor, review, and architect idiomatic, production-grade Python 3.12+
  (through 3.14) code using Python's native data model, modern static typing
  (Protocol, PEP 695 generics, TypeIs, ParamSpec), stdlib data structures,
  functional composition, concurrency primitives, security/testing/logging
  discipline, and modern design patterns. Use when writing new Python modules,
  packages, APIs, or AI agents; refactoring Java/C#-style OOP boilerplate;
  reviewing Python code quality; choosing data structures or concurrency models;
  or auditing codebases for non-Pythonic anti-patterns.
license: MIT
compatibility: Designed for Python >= 3.12 (notes Python 3.13/3.14 additions explicitly).
metadata:
  author: Engineering Editorial
  version: "4.0.0"
  domain: software-engineering
  language: python
specialized: python
state: stable

---

# Pythonic Engineering: Idiomatic Design, Architecture & Production Mastery

Write Python that embraces Python's actual runtime model—labels bound to heap objects, first-class functions and classes, structural duck typing, lazy streams, and batteries-included stdlib primitives—rather than translating Java, C++, or C# habits into Python syntax.

## Core Mental Model (Non-Negotiable Defaults)

1. **Labels, Not Boxes:** Variables are names bound to objects on the heap. Use `is` only for singletons (`None`, `True`, `False`, `Ellipsis`, or private `object()` sentinels). Never use mutable or dynamic default arguments (`[]`, `{}`, `datetime.now()`).
2. **Behavior Over Inheritance:** Prefer structural typing (`typing.Protocol`), `collections.abc` interfaces, and first-class `Callable`s over deep nominal hierarchies or `abc.ABC` unless sharing template implementation logic.
3. **Parse, Don't Validate:** Decode and validate untrusted data once at boundaries (Unicode Sandwich for `bytes` -> `str`, Pydantic v2 / smart constructors for payloads) into immutable `@dataclass(frozen=True, slots=True)` domain types whose shapes make illegal states unrepresentable.
4. **Flat & Sparse Over Nested & Dense:** Use guard clauses (early returns), dispatch tables, and narrow `try...except...else` blocks. Cap comprehensions at two control subexpressions. One logical line should express one clear English thought.
5. **Dissolve GoF Boilerplate:** Before writing a `Strategy`, `Factory`, `Command`, `Decorator`, `Iterator`, or `Singleton` class, check whether a plain function, closure, `functools.partial`, `@decorator`, generator (`yield`), or Python module solves it natively.
6. **Stop Writing Two-Method Classes:** If a class only defines `__init__` and one stateless method, replace it with a function, closure, or `functools.partial`.
7. **Separate Business Logic from Administrative Logic:** Keep retries, caching, timing, locking, transactions, and resource lifecycles in `@functools.wraps` decorators and `with` / `ExitStack` context managers—never tangled inside domain calculations.
8. **Design for Production Reality:** Respect the GIL (and know Python 3.14 subinterpreters/free-threading), use `Decimal`/minor units for money, UTC `datetime` internally, `pytest` with fakes over brittle mocks, structured logging, and strict security hygiene (`secrets`, parameterized SQL, `string.Template`/`t-strings`).

---

## Workflow Routing

Select the workflow matching the user's request:

- **Creating new Python modules, APIs, packages, or AI agents** -> **Workflow A: Idiomatic Design & Implementation**.
- **Refactoring legacy, imperative, or OOP-heavy Python** -> **Workflow B: Progressive Refactoring Loop**.
- **Reviewing or auditing a Python file or repository** -> **Workflow C: Structured Two-Pass Code Review**.

### Workflow A: Idiomatic Design & Implementation
1. **Scale structure to complexity:** Flat module for one-off utilities or PoCs -> 2-layer (domain + adapters) for small apps -> 4-layer Clean Architecture (domain / application / infrastructure / api) for production services. Never over-engineer trivial CRUD.
2. **Model the domain first:** Define immutable value objects (`@dataclass(frozen=True, kw_only=True, slots=True)`), domain root exceptions, and narrow `Protocol` boundaries before writing orchestration code.
3. **Load only needed references:** Read **only** the specific file(s) from the [Reference Routing Table](#reference-routing-table) relevant to the current design problem.
4. **Craft clear boundaries:** Accept general `collections.abc` types (`Iterable`, `Sequence`, `Mapping`), return concrete types (`list`, `dict`, `tuple`, `Iterator`), enforce clarity with `/` (positional-only) and `*` (keyword-only), and pass `encoding="utf-8"` on all text I/O.
5. **Final self-check:** Audit your output against the [Master Anti-Patterns Guardrails](#master-anti-patterns-guardrails) before delivering it.

### Workflow B: Progressive Refactoring Loop
1. **Scan for structural & semantic smells:** Check against the [Master Anti-Patterns Guardrails](#master-anti-patterns-guardrails) (mutable/dynamic defaults, `assert` used for auth/validation, `range(len(...))`, boolean flag explosions, Java-style getters/setters, two-method classes, unchained exceptions, exhaustible iterators iterated twice, `list.pop(0)`, blocking I/O in `async`).
2. **Isolate external boundaries:** Wrap third-party SDKs behind a thin domain `Protocol` + Facade/Adapter so external vendor objects and exceptions never leak into core logic.
3. **Flatten control flow & eliminate boilerplate:**
   - Replace status/type `if/elif` chains with module-level dispatch dicts, decorator registries, or `@singledispatch` / `@singledispatchmethod`.
   - Replace 3+ boolean flags with composable `Callable` policies or `Specification` rules (`&`, `|`, `~`).
   - Replace 5+ co-occurring parameters with a self-validating Parameter Object (`__post_init__`).
   - Replace metaclasses with `__init_subclass__`, `__set_name__` descriptors, or class decorators.
4. **Verify correctness:** Confirm exception chaining (`raise ... from exc`), immutability guarantees, concurrency safety, and edge cases remain intact.

### Workflow C: Structured Two-Pass Code Review
1. **Pass 1 (Safety, Semantics & Idioms):** Audit against every row of [Master Anti-Patterns Guardrails](#master-anti-patterns-guardrails) plus security/logging checks (untrusted `format`/`pickle`/`yaml`/`eval`, SQL f-strings, `print()` in libraries).
2. **Pass 2 (Architecture, Data Structures, Types & Concurrency):** Inspect domain/framework coupling, algorithmic complexity (`deque`/`bisect`/`heapq`), typing precision (`object` vs `Any`, `Protocol` variance), and GIL/event-loop behavior.
3. **Load targeted references** only for patterns directly relevant to the findings.
4. **Format the review:** Use [assets/review-report-template.md](assets/review-report-template.md) with concrete Before/After Python 3.12+ diffs and a prioritized refactoring checklist.

---

## Reference Routing Table (Load On Demand)

Each concept has **one single authoritative home** (zero cross-file duplication; all files are one level deep under `references/`):

| Task / Design Problem | Authoritative Reference File |
| :--- | :--- |
| Zen of Python, memory/aliasing ("Labels, Not Boxes"), shallow vs deep copy, mutable & dynamic defaults, Unicode Sandwich (`bytes` vs `str`), string formatting security (`f-strings`, `string.Template`, Python 3.14 `t-strings`), `assert` caveats, trailing commas, 5 underscore conventions, EAFP vs LBYL, `try...else...finally`, `for...else` nuance, guard clauses, unpacking (`*rest`, <=3 returns), slicing discipline, `:=`, advanced `match/case`, `pathlib` | [references/01-mental-models-and-core-idioms.md](references/01-mental-models-and-core-idioms.md) |
| Stdlib data structure selection & Big-O (`dict`, `defaultdict`, `__missing__`, `ChainMap`, `MappingProxyType`, `Counter`, `frozenset`, `deque`, `heapq`, `bisect`, `array`, `memoryview`), dict hash+eq & insertion-order caveats, multi-criteria Timsort stability, Python Data Model & `collections.abc` containers, comprehensions (max 2 clauses, `:=` scoping), iterator protocol, generators (`yield`, `yield from`, `iter(callable, sentinel)`, avoiding `.send`/`.throw`), exhaustible iterator trap, `itertools` playbook, set algebra, simultaneous tuple updates | [references/02-data-structures-and-iteration.md](references/02-data-structures-and-iteration.md) |
| Modern static typing (3.12–3.14): `object` vs `Any`, PEP 695 generics (`def f[T]`, `type Alias[T]`), `Protocol` vs `abc.ABC` & variance, `@runtime_checkable`, `@override`, `TypeIs` vs `TypeGuard`, `ParamSpec`/`Concatenate`, `NewType`, `LiteralString`, `TypedDict`, `Annotated`, PEP 649 deferred annotations; "Parse, Don't Validate", illegal states unrepresentable, value objects, `@dataclass` vs `NamedTuple` vs Pydantic v2, `StrEnum` & `@verify(UNIQUE)`, avoiding deep built-in nesting | [references/03-type-system-and-data-modeling.md](references/03-type-system-and-data-modeling.md) |
| Function & API signatures: Postel's Law, `/` & `*`, `*args`/`**kwargs` & unpacking, raising exceptions vs returning `None`, explicit `return None`, root package exception hierarchies & chaining, closures & `nonlocal` vs `__call__`; OOP mechanics: class vs instance variable shadowing, `@classmethod`/`@staticmethod`, `super()` & C3 MRO, stateless mix-ins, `_protected` vs `__private`, `__slots__`, descriptors (`__set_name__`), `__getattr__`/`__getattribute__`/`__setattr__`, `__init_subclass__` & class decorators over metaclasses | [references/04-functions-apis-and-oop-mechanics.md](references/04-functions-apis-and-oop-mechanics.md) |
| GoF dissolution map, Jack Diederich's "Stop Writing Classes", Singleton anti-pattern & Pythonic alternatives (DI, module-level, Prebound Methods, `@lru_cache(maxsize=1)`), private `object()` sentinels, plain attributes + `@property` (fast & side-effect-free), separating business logic from administrative logic: `@functools.wraps` decorators (`@lru_cache` on methods leak trap!), context managers (`@contextmanager`, DSLs, `suppress`, `ExitStack`/`AsyncExitStack`) | [references/05-gof-dissolution-and-native-patterns.md](references/05-gof-dissolution-and-native-patterns.md) |
| Creational & Structural Patterns: Type Object, Facade (SDK boundary), Composite (`Protocol` trees without leaf bloat), Parameter Object (data clumps + stamp coupling warning), Builder (multi-step cross-field validation), Adapter (object composition vs `partial`), Bridge ($M+N$ composition), Factory (separating creation/wiring from business use) | [references/06-creational-and-structural-patterns.md](references/06-creational-and-structural-patterns.md) |
| Behavioral, Dispatch & Resilience Patterns: Visitor vs `@singledispatch`/`@singledispatchmethod`, Memento (frozen snapshots + generic caretaker), Policies over boolean flags, State (`Protocol` states vs transition tables), Fluent Interface (`Self` + `replace`), Specification (`&`, `|`, `~`), Retry (exponential backoff, full jitter, idempotency, `tenacity`), Deferred Resource Loading (`@cached_property` & local imports), Dispatch Tables & Decorator Registries, Functional Strategy & parameter normalization, Command (atomic `Batch` rollback + undo/redo controller) | [references/07-behavioral-and-resilience-patterns.md](references/07-behavioral-and-resilience-patterns.md) |
| Concurrency, Parallelism & Performance: GIL reality, Python 3.14 free-threading (`3.14t`) & subinterpreters (`InterpreterPoolExecutor`), `subprocess` pipelines & timeouts, `ThreadPoolExecutor` + `Lock` + bounded `Queue`, structured `asyncio` (`TaskGroup`, `except*`, `to_thread`, semaphores, `debug=True`), `ProcessPoolExecutor`, `Decimal`/minor units for money, timezone-aware `datetime` (UTC), profiling (`cProfile`, `timeit`, `dis`), memory debugging (`tracemalloc`, `weakref`) | [references/08-concurrency-performance-and-robustness.md](references/08-concurrency-performance-and-robustness.md) |
| Architecture & AI Agents: Complexity-scaled Clean/Hexagonal Architecture (FastAPI 4-layer Dependency Rule), CQRS (read DTOs vs write entities), Event Sourcing (`from_events` state folding & trade-offs), practical SOLID in Python, lightweight Dependency Injection & Composition Root, Production AI Agent Patterns (`LLMClient`, structured outputs, `ToolRegistry`, bounded `AgentState`, guardrail pipelines) | [references/09-architecture-solid-and-ai-agents.md](references/09-architecture-solid-and-ai-agents.md) |
| Testing, Security, Logging & 2026 Tooling: Idiomatic `pytest` (fixtures, `yield` teardown, `parametrize`, `tmp_path`, `monkeypatch`, fakes vs `autospec=True` mocks, `hypothesis`), Security Checklist (`pickle`/`yaml`/`eval`, `secrets`, SQL parameterization, `subprocess`), Observability (`logging.getLogger(__name__)`, lazy `%s`, `NullHandler`, `structlog`), Packaging & Tooling (`src/` layout, `pyproject.toml`, `py.typed`, `__all__`, circular imports, `warnings`, `uv`, `ruff`, `mypy`/`pyright`/`ty`) | [references/10-testing-security-logging-and-tooling.md](references/10-testing-security-logging-and-tooling.md) |

---

## Quick Decision Trees

### 1. Abstraction Mechanism
- **Immutable data with invariants?** -> `@dataclass(frozen=True, kw_only=True, slots=True)` (or Pydantic v2 at untrusted I/O boundaries)
- **Polymorphism across unrelated classes you don't own?** -> `typing.Protocol`
- **Shared template methods + enforced subclass contracts?** -> `abc.ABC` + `@abstractmethod`
- **Stateless swappable behavior?** -> `Callable[[...], ...]` + `functools.partial` or closures
- **Behavior selected by runtime key/tag?** -> Module-level `dict[Key, Callable]` or `@register` decorator
- **Behavior selected by runtime argument type?** -> `@functools.singledispatch` / `@singledispatchmethod`
- **Subclass validation / registration / class-wide wrapping?** -> `__init_subclass__` or class decorator (rarely a metaclass)

### 2. Concurrency & Parallelism
- **High-fanout network I/O (100s–10,000s sockets)?** -> `asyncio` + `TaskGroup` (offload sync calls via `asyncio.to_thread`)
- **Moderate blocking I/O with sync SDKs?** -> `concurrent.futures.ThreadPoolExecutor`
- **CPU-bound Python code (GIL-limited)?** -> `ProcessPoolExecutor`, Python 3.14 `InterpreterPoolExecutor` / free-threaded build, or C/Rust libraries (`numpy`/`polars`)
- **External CLI tools / UNIX pipelines?** -> `subprocess.run` / `Popen` with list args (`shell=False`) and `timeout`

### 3. Error Handling
- **Rare failure (<20%) or I/O TOCTOU race?** -> **EAFP**: narrow `try:` + specific `except` + `else:` for success-path logic.
- **Frequent failure (>50% in tight loops)?** -> **LBYL**: `dict.get()`, set membership, or cheap guard clause.
- **Translating errors across layers?** -> Chain explicitly via `raise DomainError(...) from exc`.
- **Internal impossible-state self-check (never auth/input validation)?** -> `assert cond, "msg"` (never wrap in parentheses!).
- **Intentionally ignoring a benign exception?** -> `with contextlib.suppress(FileNotFoundError):` instead of `except: pass`.

---

## Master Anti-Patterns Guardrails

Single authoritative checklist of non-Pythonic patterns to never generate and always flag during review:

| Anti-Pattern (Never Generate) | Required Pythonic Replacement |
| :--- | :--- |
| `def fn(x=[], t=datetime.now()):` | `def fn(x: Sequence[T] \| None = None, t: datetime \| None = None):` |
| `assert user.is_admin()` or `assert (cond, "msg")` | `if not user.is_admin(): raise AuthError(...)` / `assert cond, "msg"` |
| `user_str.format(obj=x)` or `f"SELECT * WHERE id={uid}"` | `string.Template` / Python 3.14 `t-strings` / parameterized SQL (`?`, `%s`) |
| `pickle.loads(untrusted)` / `yaml.load(raw)` / `eval(...)` | `json.loads` / `yaml.safe_load` / `ast.literal_eval` |
| `random.choice` for tokens, passwords, or OTPs | `secrets.token_urlsafe()` / `secrets.choice()` |
| `for i in range(len(seq)): use(seq[i])` | `for item in seq:` or `enumerate(seq)` / `zip(..., strict=True)` |
| `if len(items) == 0:` / `if flag == True:` / `if x == None:` | `if not items:` / `if flag:` / `if x is None:` |
| Long `if x == "a": ... elif x == "b": ...` chains | Module-level dispatch `dict`, `@register` registry, or `@singledispatch` |
| Ambiguous `for...else` / `found = False` loops | Early-return helper function, `any(...)`, or `next(..., default)` |
| Unpacking >3 return values (`a, b, c, d = fn()`) | Return `@dataclass(frozen=True, slots=True)` or `NamedTuple` |
| Returning `None` to signal error on falsy-capable output | Raise a domain exception and annotate return as non-`None` |
| Large `try:` block or bare `except: pass` | Minimal `try:` + specific `except` + `else:` (or `contextlib.suppress`) |
| `raise DomainError("msg")` inside `except` | `raise DomainError("msg") from exc` |
| `return` / `break` / `continue` inside `finally:` | Never put control-flow jumps in `finally:` (silently swallows exceptions; PEP 765) |
| `q.pop(0)` on `list` as FIFO queue / `list.index()` on sorted list | `collections.deque.popleft()` ($O(1)$) / `bisect.bisect_left()` ($O(\log n)$) |
| `float` for money/currency calculations | `decimal.Decimal("19.99")` (from `str`) or integer minor units (cents) |
| GoF `Singleton` class (`__new__` / metaclass) | Dependency Injection, module-level object, or `@lru_cache(maxsize=1)` |
| `@functools.lru_cache` directly on an instance method | Cache a pure helper or use `@cached_property` (avoids pinning `self` forever!) |
| Two-method class (`__init__` + 1 stateless method) | Plain function, closure, or `functools.partial` |
| `get_x()` / `set_x()` boilerplate methods | Plain attributes -> `@property` -> `__set_name__` descriptor |
| `if type(x) == list:` | Duck typing, `collections.abc.Sequence`, or `typing.Protocol` |
| `fn(user_id, True, False, True)` (mystery bools) | Keyword-only flags `(*, hard=True, notify=False)` or `Callable` policies |
| Iterating an `Iterable[T]` parameter twice | Materialize once (`list(items)`), require `Sequence[T]`, or reject `Iterator` |
| `s = ""; for p in parts: s += p` / `os.path.join` | `"".join(parts)` / `Path(...) / "sub"` with `encoding="utf-8"` |
| Mutating caller's `list`/`dict` AND returning it | Mutate in place & return `None`, OR return a new copy without mutating |
| Blocking I/O in `async def` / threads for pure-Python CPU | `await asyncio.to_thread(...)` / `ProcessPoolExecutor` |
| `logger.info(f"User {u}")` or `print()` in libraries | `logger.info("User %s", u)` (lazy formatting) or `structlog` structured events |
