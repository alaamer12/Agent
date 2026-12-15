# Reference 01: Python Mental Models, Semantics & Core Idioms

## Table of Contents
1. [The Zen of Python as Concrete Engineering Tie-Breakers](#1-the-zen-of-python-as-concrete-engineering-tie-breakers)
2. [Memory & Name-Binding ("Labels, Not Boxes")](#2-memory--name-binding-labels-not-boxes)
3. [Text vs. Binary: The Unicode Sandwich & String Formatting Security](#3-text-vs-binary-the-unicode-sandwich--string-formatting-security)
4. [Assertions, Trailing Commas & Five Underscore Conventions](#4-assertions-trailing-commas--five-underscore-conventions)
5. [Control Flow: EAFP, `try...else...finally`, `for...else` & Guard Clauses](#5-control-flow-eafp-tryelsefinally-forelse--guard-clauses)
6. [Unpacking, Return Arity & Slicing Discipline](#6-unpacking-return-arity--slicing-discipline)
7. [Modern Python Idioms: Walrus (`:=`), Advanced `match/case` & `pathlib`](#7-modern-python-idioms-walrus--advanced-matchcase--pathlib)

---

## 1. The Zen of Python as Concrete Engineering Tie-Breakers

Tim Peters' *Zen of Python* (`import this`) is not poetic decoration—it resolves everyday design ambiguity:

* **"Flat is better than nested."** Replace 4-level `if/else` pyramids with guard clauses (early returns), `itertools`, and dictionary lookups.
* **"Sparse is better than dense."** One logical line of code should express one clear English sentence (Raymond Hettinger's rule). Never cram three loops and two ternaries onto a single line, and never fragment a single thought across five throwaway variables.
* **"Explicit is better than implicit."** Avoid `from module import *`, hidden global mutations, and silent `except: pass`. For functions with a logical return value, prefer an explicit `return None` rather than relying on Python's implicit `None` fallthrough (procedures called purely for side effects may omit `return`).
* **"Simple is better than complex."** Start with plain functions, tuples, dicts, and `@dataclass`. Introduce custom descriptors, metaclasses, or deep hierarchies only when invariants genuinely demand them.
* **"Readability counts" (Helper Functions Beat Clever One-Liners):** The moment a single expression combines `.get()`, indexing, and `or` fallbacks, extract a small named helper function:

```python
from urllib.parse import parse_qs

# ❌ Dense, visually noisy, hard to debug
params = parse_qs("red=5&blue=0&green=", keep_blank_values=True)
red = int(params.get("red", [""])[0] or 0)

# ✅ Readable, reusable, self-documenting
def get_first_int(values: dict[str, list[str]], key: str, default: int = 0) -> int:
    found = values.get(key, [""])
    return int(found[0]) if found and found[0] else default

red = get_first_int(params, "red")
```

---

## 2. Memory & Name-Binding ("Labels, Not Boxes")

In C, C++, or Java, a variable is a typed **box** in memory holding a value. In Python, a variable is a **label (sticky note)** attached to an object on the heap. Assignment (`b = a`) never copies an object—it attaches a second label to the exact same object.

### 2.1 Identity (`is`) vs. Value Equality (`==`)
* `==` delegates to `__eq__` and checks whether two objects have **equal contents** (two twin cats look identical -> `cat_a == cat_b` is `True`).
* `is` checks **pointer identity** (`id(a) == id(b)` — are these two labels pointing to the *same* cat?).
* **Rule:** Use `is` / `is not` **only** for singletons: `None`, `True`, `False`, `Ellipsis`, or private `object()` sentinels. Never compare strings or integers with `is` (`1000 is 1000` depends on compiler constant folding and small-int interning `[-5, 256]`).

### 2.2 Mutable & Dynamic Default Arguments
Default argument expressions are evaluated **once at `def` time** (when the module loads), *not* on every call. This breaks both mutable defaults (`[]`, `{}`) and dynamic calls (`datetime.now()`, `uuid.uuid4()`):

```python
from collections.abc import Sequence
from datetime import datetime, timezone

# ❌ Bug: Every call shares ONE list and ONE frozen module-load timestamp!
def record_audit_buggy(
    action: str,
    tags: list[str] = [],
    at: datetime = datetime.now(timezone.utc),
) -> dict[str, object]:
    tags.append("audited")
    return {"action": action, "tags": tags, "at": at}

# ✅ Pythonic: Default to None, document actual default, allocate fresh per call
def record_audit(
    action: str,
    tags: Sequence[str] | None = None,
    at: datetime | None = None,
) -> dict[str, object]:
    """Record an audit entry.

    Args:
        action: Action identifier.
        tags: Optional initial tags (defaults to an empty list).
        at: UTC timestamp (defaults to current UTC time).
    """
    resolved_tags = [] if tags is None else list(tags)
    resolved_tags.append("audited")
    resolved_at = datetime.now(timezone.utc) if at is None else at
    return {"action": action, "tags": resolved_tags, "at": resolved_at}
```

### 2.3 Command-Query Separation on Caller-Owned Collections
Follow Python's standard library contract (`list.sort()` vs. `sorted()`):
* **Either** mutate the caller's collection in place and return `None` (making mutation unmistakable at the call site),
* **Or** return a new collection without modifying the caller's input.
Never silently mutate a caller's `list`/`dict` *and* return it.

### 2.4 Shallow vs. Deep Copying & Immutability
* `list(xs)`, `dict(d)`, `set(s)`, `xs[:]`, and `copy.copy(obj)` create a **shallow** one-level copy: outer container is independent, but nested mutable children remain aliased!
* `copy.deepcopy(obj)` recursively clones the entire object graph (slower, handles cycles, customizable via `__copy__`/`__deepcopy__`).
* **Best architectural defense:** Model inner elements as immutable `@dataclass(frozen=True, slots=True)` objects so cheap shallow copies (`list(items)`) are 100% immune to aliasing bugs.

---

## 3. Text vs. Binary: The Unicode Sandwich & String Formatting Security

### 3.1 `bytes` vs. `str` (The Unicode Sandwich)
* `bytes` stores raw unsigned 8-bit values (`0..255`) with no implied text encoding.
* `str` stores abstract Unicode code points with no implied binary encoding.
* `bytes` and `str` are deliberately incompatible: `b"a" + "b"` raises `TypeError`, `b"foo" == "foo"` is always `False`, and `b"a" < "b"` raises `TypeError`.
* **The Unicode Sandwich Rule:**
  1. **Input boundary:** Decode incoming `bytes` -> `str` once (`raw.decode("utf-8")`).
  2. **Core logic:** Operate exclusively on `str` (never guess encodings inside business logic).
  3. **Output boundary:** Encode `str` -> `bytes` once (`text.encode("utf-8")`).
* Always open binary files with `'rb'`/`'wb'` and pass `encoding="utf-8"` explicitly on text files (`path.read_text(encoding="utf-8")`). Never rely on the OS default locale (Windows often defaults to `cp1252`).

### 3.2 String Formatting Decision Rule (Including Python 3.14 `t-strings`)

1. **Developer-authored strings (99% of code):** Always use **f-strings** (PEP 498 & PEP 701 in Python 3.12+ allows nested quotes, backslashes, and comments inside `{...}`):
   ```python
   item, price, places = "espresso", 4.5, 2
   print(f"{item.title():<12} = ${price:.{places}f}")  # Dynamic format specifier
   print(f"{item=}, {price=}")                         # Debug shorthand: item='espresso', price=4.5
   print(f"{item!r}")                                  # Force repr() conversion
   ```
   *(Exception: inside stdlib `logging`, use lazy `%s` placeholders—see `references/10-testing-security-logging-and-tooling.md` §3.)*

2. **Untrusted / user-supplied format strings:** **NEVER** call `user_input.format(...)`! Python's `.format()` mini-language allows attribute traversal that can exfiltrate globals and secrets:
   ```python
   # ❌ CRITICAL SECURITY VULNERABILITY:
   # user_input = "{err.__init__.__globals__[SECRET_KEY]}"
   # user_input.format(err=err)  -> Leaks SECRET_KEY!

   # ✅ Safe for user-supplied templates (Python 3.x):
   from string import Template

   def render_user_message(user_template: str, **values: object) -> str:
       return Template(user_template).safe_substitute(values)
   ```

3. **Python 3.14+ Template Strings (`t"..."`, PEP 750):** For library authors building safe SQL, HTML, or shell DSLs, `t"SELECT * FROM users WHERE id = {user_id}"` evaluates to a `string.templatelib.Template` object separating static string parts from `Interpolation` objects—allowing automatic escaping/parameterization before rendering to `str`. Never use plain f-strings to build SQL queries or shell commands!

---

## 4. Assertions, Trailing Commas & Five Underscore Conventions

### 4.1 `assert` Pitfalls (Internal Debugging Self-Checks Only)
* **Caveat #1 — Never use `assert` for security, authorization, or user input validation:** Running Python with `-O`, `-OO`, or `PYTHONOPTIMIZE=1` strips every `assert` completely (`__debug__` becomes `False`).
  ```python
  # ❌ Dangerous: Disabling assertions lets any user delete products!
  def delete_product_unsafe(prod_id: str, user) -> None:
      assert user.is_admin(), "Must be admin"
      ...

  # ✅ Always use explicit guards + semantic exceptions for runtime checks:
  def delete_product(prod_id: str, user) -> None:
      if not user.is_admin():
          raise PermissionError("Admin privileges required to delete products")
      ...
  ```
* **Caveat #2 — Parenthesized `assert` never fails:** `assert (count == 10, "wrong count")` tests the truthiness of a non-empty 2-tuple, which is **always `True`**! Always write `assert count == 10, "wrong count"`.
* **Proper use:** Internal "this branch should be mathematically impossible" self-checks and `pytest` test assertions.

### 4.2 Trailing Commas & Implicit Adjacent String Concatenation
Always place a trailing comma after the last item in multiline lists, dicts, sets, tuples, and calls. It keeps Git diffs to a single added/removed line and prevents Python's adjacent string literal concatenation from silently merging two strings when you forget a comma:

```python
# ❌ Missing comma after 'Dilbert' silently produces ['Alice', 'Bob', 'DilbertJane']!
names_bug = [
    "Alice",
    "Bob",
    "Dilbert"
    "Jane",
]

# ✅ Trailing commas on every line prevent silent merging and keep diffs clean
names = [
    "Alice",
    "Bob",
    "Dilbert",
    "Jane",
]
```

### 4.3 Five Underscore & Dunder Naming Conventions

| Pattern | Meaning | Interpreter Behavior |
| :--- | :--- | :--- |
| `_var` | Protected / internal API hint ("consenting adults") | Excluded from `from mod import *` (unless listed in `__all__`) |
| `var_` | Avoids keyword collision (`class_`, `type_`, `from_`) | Pure PEP 8 convention |
| `__var` | Triggers **name mangling** (`_ClassName__var`) inside class bodies | Enforced by compiler; reserve strictly for preventing subclass name collisions in public base classes |
| `__var__` | Reserved for Python Data Model special methods (`__repr__`, `__iter__`) | **No name mangling**; never invent custom `__dunder__` names |
| `_` | Throwaway / "don't care" variable in loops & unpacking | Valid variable name (also holds last expression in interactive REPL) |

---

## 5. Control Flow: EAFP, `try...else...finally`, `for...else` & Guard Clauses

*(For replacing multi-branch `if/elif` chains with dictionary dispatch tables and decorator registries, see `references/07-behavioral-and-resilience-patterns.md` §9.)*

### 5.1 EAFP vs. LBYL
Python prefers **EAFP** (*Easier to Ask for Forgiveness than Permission*):
1. **Eliminates TOCTOU race conditions:** `if path.exists(): path.open()` races with other processes; catching `FileNotFoundError` is atomic.
2. **Avoids duplicate lookups:** `if k in d: return d[k]` hashes `k` twice; `try: return d[k] except KeyError:` hashes it once.
3. **Harmonizes with Duck Typing:** Tests capability rather than class ancestry.

> **When to use LBYL instead:** If failure happens frequently (>50% of iterations inside a hot loop), exception stack unwinding costs more than a branch—prefer `dict.get()`, set membership, or a cheap pre-check.

### 5.2 Minimal `try` + `except` + `else` + `finally`
Wrap **only** the single operation that can raise the expected exception in `try:`. Put code that should run *only if `try:` succeeded* inside `else:` so unrelated errors are never swallowed accidentally:

```python
import json
from pathlib import Path

def load_config(path: Path) -> dict[str, object]:
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    else:
        # JSONDecodeError propagates cleanly instead of being caught as FileNotFoundError
        return json.loads(raw)
```

* **Python 3.14 (PEP 758):** Parentheses around multiple exception types are now optional (`except ValueError, TypeError:`), though `(ValueError, TypeError) as exc:` remains required when binding `as exc` and for <3.14 compatibility.
* **Never put `return`, `break`, or `continue` inside `finally:` (PEP 765):** Doing so silently discards any active exception propagating out of `try:` (Python 3.14 emits a `SyntaxWarning`).

### 5.3 The `for ... else:` Nuance
A loop's `else:` executes **only if the loop finished normally without encountering `break`** (mentally: `nobreak`). Note that it *also* runs if the iterable is empty. Because even experienced Python engineers routinely misread `for...else` as "if the loop didn't run," **Effective Python recommends preferring an early-return helper function, `any()`, or `next(..., default)`** in shared codebases:

```python
from collections.abc import Iterable

# ✅ Unambiguous to every reader (zero for...else confusion)
def is_coprime(a: int, b: int) -> bool:
    for divisor in range(2, min(a, b) + 1):
        if a % divisor == 0 and b % divisor == 0:
            return False
    return True

# Or using built-in short-circuiting:
def has_even(numbers: Iterable[int]) -> bool:
    return any(n % 2 == 0 for n in numbers)
```

### 5.4 Guard Clauses (Flatten Nested Conditionals)
```python
def process_order(order: object | None) -> str:
    if order is None:
        return "skipped:missing"
    if not getattr(order, "is_paid", False):
        raise ValueError("Cannot ship an unpaid order")
    if not getattr(order, "items", ()):
        return "skipped:empty"
    return "shipped"
```

---

## 6. Unpacking, Return Arity & Slicing Discipline

* **Prefer unpacking over indexing:** `first, second = pair` and `for rank, (name, cal) in enumerate(snacks, start=1):` eliminate index noise and off-by-one bugs.
* **Prefer catch-all unpacking (`*rest`) over index slicing:**
  ```python
  header, *rows = csv_lines
  oldest, *middle, youngest = sorted_ages
  ```
  *Memory warning:* Starred targets always materialize into a `list`—only use catch-all unpacking on iterators known to fit comfortably in memory.
* **Never unpack more than 3 return values:** `min_v, max_v, avg_v, med_v, cnt = get_stats(xs)` is notoriously easy to transpose silently (`avg_v, med_v` swapped). Return a `@dataclass(frozen=True, slots=True)` or `NamedTuple` once a function returns 4+ values.
* **Clean slicing rules:**
  * Omit `0` and `len(seq)` (`seq[:5]`, `seq[5:]`).
  * Beware `seq[-n:]` when `n == 0`: `-0 == 0`, so `seq[-0:]` returns a **full copy** instead of an empty list!
  * **Never combine `start`, `end`, and `stride` in one expression** (`x[-2:2:-2]` is unreadable). Split into two steps (stride first, slice second) or use `itertools.islice`.
  * **Never reverse UTF-8 `bytes` with `[::-1]`:** Reversing individual bytes corrupts multi-byte Unicode characters. Reverse decoded `str` or use `reversed()`.

---

## 7. Modern Python Idioms: Walrus (`:=`), Advanced `match/case` & `pathlib`

### 7.1 Assignment Expressions (Walrus `:=`)
Use `:=` to avoid repeating expressions in `while` loops (eliminating "loop-and-a-half" `while True: ... if not x: break`), `if/elif` chains, and comprehension `if` filters. Always wrap `:=` in parentheses when used as a subexpression (`if (count := get_count()) >= 4:`):

```python
while chunk := stream.read(8192):
    process(chunk)

if (count := inventory.get("banana", 0)) >= 2:
    make_smoothie(count)
elif (count := inventory.get("apple", 0)) >= 4:
    make_cider(count)
else:
    serve_water()
```

### 7.2 Structural Pattern Matching (`match / case`, Python 3.10+)
Reserve `match` for destructuring nested dicts, sequences, class instances, AST nodes, and tagged unions—never simple 2-way `if/else`. Leverage **OR patterns (`|`)**, **guards (`if`)**, **AS bindings (`as`)**, and **class patterns**:

```python
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Move:
    x: int
    y: int

@dataclass(frozen=True, slots=True)
class Click:
    button: str

def handle_event(event: object) -> str:
    match event:
        case Move(x=0, y=0):
            return "origin"
        case Move(x=x, y=y) if x == y:
            return f"diagonal:{x}"
        case Move(x=x, y=y):
            return f"move:{x},{y}"
        case Click(button=("left" | "right") as btn):
            return f"click:{btn}"
        case {"action": "quit", **meta}:
            return f"quit:{meta.get('reason', 'user')}"
        case _:
            raise ValueError(f"Unsupported event: {event!r}")
```

### 7.3 `pathlib.Path` Over `os.path`
Use `Path` objects everywhere for filesystem paths; pass `encoding="utf-8"` explicitly on text helpers:

```python
from pathlib import Path

config_file = Path.home() / ".config" / "myapp" / "settings.toml"
if config_file.is_file():
    raw_toml = config_file.read_text(encoding="utf-8")
```
