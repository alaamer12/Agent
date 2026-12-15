# Reference 10: Testing (`pytest`), Security, Logging, Packaging & Modern Tooling

## Table of Contents
1. [Idiomatic Testing with `pytest` & Property-Based Testing](#1-idiomatic-testing-with-pytest--property-based-testing)
2. [Python Security Hygiene Checklist](#2-python-security-hygiene-checklist)
3. [Production Logging & Structured Observability](#3-production-logging--structured-observability)
4. [Packaging, Modules, Circular Imports & Safe Deprecations](#4-packaging-modules-circular-imports--safe-deprecations)
5. [The Modern 2026 Python Toolchain (`uv`, `ruff`, `mypy`/`pyright`/`ty`)](#5-the-modern-2026-python-toolchain-uv-ruff-mypypyrightty)

---

## 1. Idiomatic Testing with `pytest` & Property-Based Testing

`pytest` is the idiomatic standard over `unittest.TestCase` boilerplate: write plain functions, rely on `pytest`'s rich `assert` diff rewriting, and structure tests with **Arrange – Act – Assert**.

### 1.1 Essential `pytest` Idioms
* **Fixtures + `yield` teardown:** Compose isolated setup/cleanup cleanly; prefer narrow `function` scope by default (`session` scope only for immutable/expensive read-only fixtures).
* **Built-in fixtures:** Use **`tmp_path`** (a `pathlib.Path` temp directory) instead of writing files into the repo, **`monkeypatch`** for isolated env vars/attributes, and **`caplog`/`capsys`** to assert logs and stdout.
* **Data-driven tests with `@pytest.mark.parametrize(..., ids=...)`:** Eliminate copy-pasted test functions and make failure reports readable.
* **Fakes Over Mocks:** Inject lightweight in-memory fake implementations of your `Protocol`s (zero monkey-patching). When `unittest.mock` *is* unavoidable, **always pass `autospec=True`** (`create_autospec(Client, instance=True)`) so renamed or nonexistent methods fail loudly instead of silently returning `MagicMock`!
* **Property-Based Testing (`hypothesis`):** For parsers, serializers, financial math, and state machines, generate hundreds of edge-case inputs automatically (`@given(st.text())`) to catch corner cases hand-written examples miss.

```python
from pathlib import Path
import pytest

@pytest.fixture
def sample_config(tmp_path: Path) -> Path:
    cfg = tmp_path / "settings.json"
    cfg.write_text('{"timeout": 5}', encoding="utf-8")
    return cfg

@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0%", 0),
        ("45%", 45),
        (" 100% ", 100),
    ],
    ids=["zero", "typical", "whitespace_max"],
)
def test_percentage_parse(raw: str, expected: int) -> None:
    cleaned = int(raw.strip().removesuffix("%"))
    assert cleaned == expected
```

---

## 2. Python Security Hygiene Checklist

| Risk Area | Dangerous Pattern (NEVER Do) | Safe Pythonic Standard |
| :--- | :--- | :--- |
| **Deserialization** | `pickle.loads(untrusted)` (arbitrary code execution!) | `json.loads()`, Pydantic v2, MsgPack, or Protobuf. (Only use `pickle` between mutually trusted Python processes, with `copyreg` for schema evolution.) |
| **YAML / Expression Parsing** | `yaml.load(text)` / `eval(user_expr)` | `yaml.safe_load(text)` / `ast.literal_eval(text)` |
| **SQL Injection** | `cur.execute(f"SELECT * FROM u WHERE id = {uid}")` | Parameterized queries (`cur.execute("... WHERE id = ?", (uid,))`), `typing.LiteralString`, or Python 3.14 `t-strings` |
| **Command Injection** | `subprocess.run(f"ls {user_dir}", shell=True)` | Argument list with `shell=False`: `subprocess.run(["ls", user_dir], check=True)` |
| **Crypto / Tokens / OTPs** | `random.choice(...)` / `random.randint(...)` (predictable PRNG!) | **`secrets.token_urlsafe(32)`** / `secrets.choice(...)` / `secrets.compare_digest(a, b)` (constant-time comparison!) |
| **User Format Strings** | `user_tmpl.format(obj=x)` (leaks `__globals__`) | `string.Template(user_tmpl).safe_substitute(...)` |
| **XML Parsing** | `xml.etree.ElementTree.fromstring(untrusted)` (XXE / Billion Laughs) | `defusedxml.ElementTree` |

---

## 3. Production Logging & Structured Observability

* **Never use `print()` in libraries or production services.** Use module-scoped loggers: `logger = logging.getLogger(__name__)` (inherits hierarchical configuration automatically).
* **Libraries must attach `logging.NullHandler()`** on their root package logger and **never** configure handlers or call `logging.basicConfig()` (that belongs strictly to the application entry point).
* **Use lazy `%s` formatting in stdlib `logging`** so arguments aren't formatted if the log level is disabled:
  ```python
  import logging

  logger = logging.getLogger(__name__)

  # ❌ Eagerly allocates and formats string even when DEBUG is disabled
  logger.debug(f"Processing payload for user={user_id}: {heavy_obj}")

  # ✅ Lazy: formatting is skipped entirely if DEBUG is off
  logger.debug("Processing payload for user=%s: %r", user_id, heavy_obj)
  ```
* **Log exceptions with full tracebacks:** Inside `except`, call `logger.exception("Failed to charge order=%s", order_id)` (automatically attaches `exc_info=True`). Never log-and-re-raise at every layer (causes duplicate log spam—log once at the handling boundary).
* **Structured JSON Logging (`structlog`) for Production Services:** Emit machine-parseable JSON logs with bound request context (`structlog.contextvars.bind_contextvars(request_id=...)`) instead of unstructured regex-fragile text lines.

---

## 4. Packaging, Modules, Circular Imports & Safe Deprecations

### 4.1 Modern `src/` Package Layout & Public API Boundaries
```text
my-package/
├── pyproject.toml           # Single source of truth (metadata, deps, ruff, mypy, pytest)
├── uv.lock                  # Committed reproducible lockfile (never commit .venv/)
├── src/
│   └── my_package/
│       ├── __init__.py      # Exposes stable public API via explicit __all__
│       ├── py.typed         # PEP 561 marker telling mypy/pyright this package ships types
│       └── ...
└── tests/
```
* **Why `src/` layout?** Prevents tests from accidentally importing the uninstalled local directory instead of the installed package.
* **Explicit `__all__`:** Declare `__all__ = [...]` in `__init__.py` to separate your stable public API from internal submodules (and prefer absolute imports `from my_package.core import X` over implicit imports).
* **Docstrings & Interactive Exploration:** Write concise Google/NumPy-style docstrings for every public module, class, and function (describing args, return value, and raised exceptions). Remember `dir()`, `help()`, and `breakpoint()` (`pdb`) for zero-setup interactive debugging.

### 4.2 Breaking Circular Dependencies (Best -> Fallback)
1. **Refactor shared types/protocols/exceptions into a third leaf module** imported by both sides (**best**).
2. **Import -> Configure -> Run:** Keep module top-level pure (definitions only); perform wiring in a startup function.
3. **Type-only imports (`if TYPE_CHECKING:`)** to break annotation-only cycles with zero runtime cost.
4. **Local import inside a function** only as a targeted last resort.

### 4.3 Safe API Deprecation with `warnings`
Emit `DeprecationWarning` with `stacklevel=2` (pointing at the *caller's* line, not your library's line) when evolving public APIs, and enforce clean upgrades in CI via `pytest -W error::DeprecationWarning`:

```python
import warnings

def legacy_charge(amount: float) -> None:
    warnings.warn(
        "legacy_charge() is deprecated; use charge_cents(amount_cents: int) instead.",
        DeprecationWarning,
        stacklevel=2,
    )
```

---

## 5. The Modern 2026 Python Toolchain (`uv`, `ruff`, `mypy`/`pyright`/`ty`)

Consolidate environment management, linting, formatting, and static analysis inside `pyproject.toml`:

* **`uv` (Environment, Python versions, Dependencies & Lockfile):** Replaces `venv` + `pip` + `pip-tools` + `pyenv`. Always commit `uv.lock`; run commands via `uv run pytest` (and `uv sync --frozen` in CI).
* **`ruff` (Linting + Formatting):** Replaces `black` + `isort` + `flake8` + `pyupgrade` at Rust speed:
  ```toml
  [tool.ruff]
  line-length = 100
  target-version = "py312"

  [tool.ruff.lint]
  select = ["E", "F", "I", "UP", "B", "SIM", "RUF", "S", "ASYNC", "PT"]
  ```
* **Static Type Checking:** Enforce `mypy --strict`, `pyright` (strict), or Astral's `ty check` in CI before merging.
* **Standard Pre-Commit Verification Loop:**
  ```bash
  uv run ruff check --fix .
  uv run ruff format .
  uv run mypy --strict src/
  uv run pytest -W error::DeprecationWarning
  ```

### 1.2 Full `pytest` Patterns: `yield` Teardown, `monkeypatch`, `caplog`, `autospec` & `hypothesis`
```python
from collections.abc import Iterator
import logging
from unittest.mock import create_autospec
import pytest

class PaymentAPI:
    def charge(self, amount_cents: int) -> str:
        raise NotImplementedError

@pytest.fixture
def isolated_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("API_TIMEOUT", "2")
    yield
    # Explicit post-test cleanup runs even if the test fails

def test_logging_and_autospec(
    isolated_env: None,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # `autospec=True` / `create_autospec` fails loudly if you call a typo'd method!
    client = create_autospec(PaymentAPI, instance=True)
    client.charge.return_value = "tx_99"

    logger = logging.getLogger("billing.test")
    with caplog.at_level(logging.INFO):
        tx_id = client.charge(500)
        logger.info("Charged transaction=%s", tx_id)

    assert tx_id == "tx_99"
    assert "Charged transaction=tx_99" in caplog.text
    client.charge.assert_called_once_with(500)

# Property-based testing with Hypothesis (catches edge cases across hundreds of inputs):
# from hypothesis import given, strategies as st
# @given(st.integers(min_value=0, max_value=100))
# def test_percentage_roundtrip(val: int) -> None:
#     assert Percentage.parse(f"{val}%").value == val
```

### 3.1 Library Logger Setup & Structured JSON Logging (`structlog`)
```python
# Inside a reusable library's __init__.py: NEVER call logging.basicConfig()!
import logging
logging.getLogger(__name__).addHandler(logging.NullHandler())

# Inside a production service entry point (using structlog):
# import structlog
# structlog.configure(
#     processors=[
#         structlog.contextvars.merge_contextvars,
#         structlog.processors.add_log_level,
#         structlog.processors.TimeStamper(fmt="iso", utc=True),
#         structlog.processors.JSONRenderer(),
#     ],
# )
# log = structlog.get_logger()
# structlog.contextvars.bind_contextvars(request_id="req_abc123")
# log.info("order_paid", order_id="ord_42", amount_cents=4999)
```

### 4.4 Breaking Circular Imports Cleanly (`TYPE_CHECKING` + Leaf Module)
```python
# ❌ Circular import: orders.py imports users.User AND users.py imports orders.Order
# ✅ Fix 1 (Best): Move shared IDs/Protocols into `domain/types.py` imported by both.
# ✅ Fix 2 (Annotation-only cycle): Guard type-only imports with TYPE_CHECKING:
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from my_app.domain.users import User  # Imported only by mypy/pyright, zero runtime cost!

def assign_owner(order_id: str, owner: User) -> str:
    return f"{order_id}:{owner.id}"
```

### 5.1 Production `pyproject.toml` Baseline (2026 Stack)
```toml
[project]
name = "my-service"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = []

[dependency-groups]
dev = ["pytest>=8.3", "pytest-asyncio>=0.24", "hypothesis>=6.115", "ruff>=0.8", "mypy>=1.13"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM", "RUF", "S", "ASYNC", "PT"]
ignore = ["S101"]  # Allow `assert` in pytest tests (or scope via per-file-ignores)

[tool.ruff.lint.per-file-ignores]
"tests/**/*.py" = ["S101"]

[tool.mypy]
python_version = "3.12"
strict = true
warn_unreachable = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q --strict-markers -W error::DeprecationWarning"
```
