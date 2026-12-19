# 02 — Command Architecture, 3-Tier Layering, Naming & Extensibility

> **Worked Before/After Examples:** See `examples/01-parsing-flags-and-commands.md` for concrete avoid-vs-prefer implementations, runtime proofs, and test assertions.

Covers **`CLI-001`–`CLI-012`** (Command Architecture & Naming) and **`CLI-226`–`CLI-240`** (Extensibility & Internal Architecture).

Most CLIs rot after 10 commands: every subcommand lives in one monolithic file, commands call other commands via subprocess strings, verbs drift (`update` vs `upgrade`, `show` vs `get` vs `view`), and adding a plugin or hook breaks unrelated commands.

---

## 1. The Git-Inspired 3-Tier Command Architecture (`[Architecture Rec]`)

Git survived 20+ years and 150+ subcommands because it explicitly separated low-level atomic primitives from ergonomic user workflows. Every medium-to-large CLI should adopt this 3-tier split internally — and optionally expose plumbing commands for debugging and automation:

| Tier | Role | Stability & Debug Contract | Example (`mycli` / general CLI) |
|---|---|---|---|
| **Tier 1: Plumbing (Low-Level Atomic Primitives)** | Single-purpose, deterministic building blocks operating on typed inputs and emitting typed results (e.g., hash, parse, index, validate single file, acquire lock). | **Highest stability.** Zero interactive prompts, zero formatting logic, independently invocable (`tool plumbing <op>` or internal service API) and unit-testable in isolation. | `docs parse-index`, `hooks resolve-order`, `state verify-lock`, `git hash-object` |
| **Tier 2: Workflow / Mid-Level Services (Use Cases)** | Composes Plumbing primitives into transactional domain workflows with validation, rollback/checkpoints, dry-run planning, and structured progress events. | Owned by `application/` layer. Takes an immutable `CommandInput` + `OperationContext` (cancellation, timeouts, dry-run). **Never parses `argv` and never writes directly to `stdout`/`stderr`.** | `RefreshDocsUseCase`, `RunHooksUseCase`, `FixLintUseCase` |
| **Tier 3: Porcelain (High-Level Ergonomic Commands)** | Thin user-facing CLI subcommands that parse flags, invoke a Tier 2 Use Case, handle TTY confirmations, and feed the typed result to `stdout`/`stderr` Presenters. | Optimized for human clarity, safe defaults, helpful next-step hints, and ergonomics (just as `git switch` & `git restore` replaced overloaded `git checkout`). | `tool docs refresh`, `tool lint fix`, `tool hooks run` |

### Critical Architectural Invariants
1. **Never Stack Commands by Shelling Out to Yourself:** Porcelain command `A` MUST NOT spawn a subprocess running `tool B --flag`. Compose their shared Tier 2/Tier 1 application services in-process so errors, cancellation tokens, dry-run flags, and debug traces propagate deterministically.
2. **Every Command Independently Debuggable:** Any Tier 1/Tier 2 operation can be exercised directly with a DTO or via `--debug` tracing without dragging in unrelated subsystems or global mutable singletons.
3. **Command Pattern + Explicit Registry:** Every CLI command implements a uniform contract (`name`, `aliases`, `summary`, `args_spec`, `options_spec`, `policy`, `execute(input, ctx) -> Result`) registered in one central `CommandRegistry`. Startup/CI tests fail immediately on any name or alias collision (`CLI-009`).

---

## 2. Command Hierarchy & Naming Decision Matrix (`CLI-001`–`CLI-012`)

### Selecting the Right Command Tree Pattern

| CLI Complexity | Recommended Pattern | Example | Avoid When |
|---|---|---|---|
| **1–3 core operations** | Single root command + flags | `rg [opts] PATTERN [PATH]` | Adding unrelated domains (`search` + `login` + `config`) onto one root command (`CLI-006`). |
| **4–12 action-first operations on one domain** | Flat `verb` subcommands | `git status`, `git commit`, `git push` | Command count exceeds ~15 and becomes an unscannable flat wall (`CLI-004`). |
| **10+ operations across multiple resources** | **`noun verb`** (2-level tree) | `mycli docs refresh`, `mycli hooks list`, `mycli config show` | Nesting 4+ levels deep (`tool org team member role grant`) for everyday tasks (`CLI-005`). |
| **Multi-resource + 2–3 high-frequency root shortcuts** | `noun verb` + documented top-level aliases | `tool search` aliasing `tool docs search` | Undocumented or unstable aliases that silently break (`CLI-011`). |

### Standardized Verb Taxonomy (`CLI-001`, `CLI-002`, `CLI-003`)
Pick **one** verb per semantic operation and enforce it across every command group (linted via the Command Registration Quality Gate):

| Semantic Intent | Canonical Verb | Banned Near-Synonyms in Same CLI |
|---|---|---|
| List collection | `list` | `ls`, `all`, `index`, `get-all` (use `ls` only as documented alias if desired) |
| Inspect single item | `show` (or `inspect`) | Mixing `get`, `view`, `describe`, `info` inconsistently across groups |
| Create new resource | `create` (or `add`/`init`) | Mixing `new`, `make`, `create` unpredictably |
| Modify existing resource | `edit` / `set` | Mixing `update` and `upgrade` (`CLI-002` — reserve `upgrade` strictly for version/binary/schema upgrades) |
| Remove resource | `delete` (or `remove`) | Mixing `rm`, `del`, `destroy`, `purge` without distinct destructive semantics |
| Read-only verification | `check` / `validate` | Mixing `verify`, `test`, `lint` for identical semantics |
| Mutating repair | `fix` / `repair` | Auto-mutating inside `check` without explicit `--fix` |
| Regenerate / sync | `refresh` / `sync` | Overloading `update` to mean both metadata refresh and binary upgrade |

### Catch-All Command Ban (`CLI-008`)
- **NEVER** route unknown subcommands to a catch-all default (e.g., interpreting `tool foo` as `tool run foo` or `tool search foo`).
- **Why (`[Pattern]` — `clig.dev`):** Any future subcommand you add (`tool status`) becomes a breaking change for users who previously had a file or script named `status`.
- **Rule:** Reject unknown commands explicitly with exit code `2` and a Levenshtein `"Did you mean ...?"` suggestion.

### Alias Stability Contract (`CLI-011`)
- Treat every alias as part of the public SemVer API. Never remove or repurpose an alias without a deprecation warning period (`stderr`) and migration note.

---

## 3. Clean Internal Module Layout (`CLI-226`–`CLI-240`)

Keep CLI plumbing, domain use cases, and OS infrastructure strictly separated (names adapt naturally to Python, Go, Rust, TypeScript, or C#):

```text
<app>/
├── cli/                        # LAYER 1 & 4: Thin CLI adapter ONLY
│   ├── app.*                   # Entry point, signal wiring, top-level error boundary
│   ├── registry.*              # Central CommandRegistry + collision check + completion source
│   ├── global_options.*        # Shared reusable option definitions (never copy-pasted!)
│   ├── commands/               # One file/package per command group (Porcelain)
│   │   ├── docs.*
│   │   ├── hooks.*
│   │   └── config.*
│   ├── output/                 # Presenters: table, plain, json, ndjson, progress, color policy
│   ├── prompts/                # TTY / controlling-terminal prompts + non-interactive guard
│   └── errors.*                # Domain error -> exit code + 3-part / JSON error renderer
├── application/                # LAYER 2 & 3: Pure Use Cases & Plumbing (zero CLI imports!)
│   ├── context.*               # OperationContext (cancel token, timeout, dry_run, logger, clock)
│   ├── docs/                   # Plumbing + UseCases for docs domain
│   ├── hooks/                  # Hook runner, ordering, recursion guard
│   └── config/                 # Precedence resolver, schema validator, provenance tracker
├── infrastructure/             # OS & external boundaries (mockable via interfaces/protocols)
│   ├── filesystem.*            # Atomic writes, O_NOFOLLOW/dir_fd confinement, lockfiles
│   ├── subprocess.*            # shell=False runner, pipe draining, process-group kill
│   ├── secrets.*               # Keychain/cred file reader + centralized redactor
│   └── logging.*               # Single centralized structured logger -> stderr / log file
└── tests/
    ├── unit/                   # Pure Plumbing/Parser/Formatter tests (fast, <1s)
    ├── integration/            # Workflows with temp dirs, fake network, isolated HOME
    ├── cli/                    # Subprocess & PTY tests (stdout/stderr/exit/NO_COLOR/SIGPIPE)
    └── e2e/                    # Installed wheel/binary/package execution tests
```

**Dependency Direction Rule:** `cli -> application -> infrastructure (via interfaces)`. `application/` MUST NEVER import parser libraries (`argparse`/`click`/`cobra`/`clap`) or terminal libraries (`rich`/`chalk`).

---

## 4. Plugin & Hook Engineering (`CLI-233`–`CLI-238`)

When a CLI supports user plugins or lifecycle hooks (like `pre-refresh`, `post-lint`, or custom commands):

1. **Command Collision & Precedence (`CLI-233`):** Built-in commands ALWAYS win over plugins (or require explicit namespace `tool ext <plugin>`). Detect duplicate plugin names at discovery time and surface a clear warning rather than silently shadowing built-ins.
2. **Failure Isolation (`CLI-234`):** Loading/discovering plugins MUST wrap each plugin in an isolated error boundary. One broken plugin syntax error or missing dependency MUST NOT prevent `tool --help`, `tool doctor`, or built-in commands from running. Report broken plugins in `tool doctor` and on `stderr` when invoked.
3. **Least-Privilege Capabilities (`CLI-235`):** Never pass full parent `os.environ` (containing cloud/API secrets) blindly into untrusted plugins/hooks; pass an explicit allowlisted environment + declared workspace scope.
4. **Deterministic Hook Ordering (`CLI-236`):** Sort hooks deterministically by `(priority: int, source_tier: project|user|builtin, lexical_name: str)` — never rely on filesystem `readdir()` order (which varies across filesystems!).
5. **Recursion & Re-Entry Prevention (`CLI-237`):** Maintain an inherited environment guard (`<APP>_HOOK_DEPTH` and `<APP>_ACTIVE_HOOKS=hookA,hookB`). Refuse re-entry if `hook_id in ACTIVE_HOOKS` or `depth > MAX_HOOK_DEPTH` (default `3`), exiting with a clear cycle diagnostic instead of a fork bomb.
6. **Timeout & Failure Policy (`CLI-238`):** Every hook declares an explicit `timeout_ms` (e.g., 30s default) and failure policy: `fail-fast` (abort workflow for pre-commit/validation hooks), `warn-continue` (log warning for telemetry/notification hooks), or `best-effort`. Kill the hook's entire process group on timeout.

---

## 5. Command Shortcuts & Subcommand Aliases Policy (`CLI-011`, `CLI-314`)

Distinguish **Command Shortcuts (Aliases)** (`tool ls`, `tool st`) from **Flag Short Options** (`-l`, `-v`):

| Rule | Policy Contract |
|---|---|
| **When to Add a Command Alias** | Add short aliases ONLY for top-5 daily-frequency read/navigation commands (`ls` -> `list`, `rm` -> `delete` only if safe/confirmed, `st` -> `status`). Never invent cryptic 2-letter aliases for rare or high-blast-radius commands (`purge`, `reset`). |
| **Single Canonical Name in Help** | Show the canonical full command name first in `--help` with aliases listed cleanly beside it: `list (aliases: ls)`. Never list alias and canonical command as separate duplicate rows! |
| **Collision & Completion Discipline** | Register every alias in `CommandRegistry` so collision tests (`CLI-009`) catch clashes automatically. In shell completions, prefer completing canonical names (or only expanding aliases when explicitly typed) so Tab menus stay uncluttered. |
| **SemVer Stability** | Once shipped, aliases are public API — never silently delete or repurpose an alias without a deprecation cycle. |

---

## 6. Concrete Command Pattern & Plumbing/Porcelain Decoupling (`CLI-227`, `CLI-239`, `CLI-291`)

Every command receives a validated immutable DTO and an `OperationContext` — making Plumbing primitives trivially debuggable and unit-testable with zero CLI/TTY bootstrapping:

```python
# application/docs/refresh.py — Pure Tier 1/2 Plumbing & UseCase (ZERO CLI or Rich imports!)
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

@dataclass(frozen=True)
class RefreshInput:
    root: Path
    dry_run: bool = False
    force: bool = False

@dataclass(frozen=True)
class RefreshEvent:
    index: int
    total: int
    path: Path
    status: str  # "planned" | "updated" | "unchanged" | "failed"
    error: str | None = None

class OperationContext(Protocol):
    @property
    def cancelled(self) -> bool: ...
    def emit(self, event: RefreshEvent) -> None: ...

def refresh_docs(inp: RefreshInput, ctx: OperationContext, fs) -> list[RefreshEvent]:
    targets = fs.discover_docs(inp.root)
    results: list[RefreshEvent] = []
    for i, target in enumerate(targets, 1):
        if ctx.cancelled:
            break
        ev = fs.plan_or_apply_one(target, dry_run=inp.dry_run, force=inp.force)
        ev = RefreshEvent(i, len(targets), target, ev.status, ev.error)
        ctx.emit(ev)
        results.append(ev)
    return results
```

Because `refresh_docs` never prints or parses `argv`, you can **(a)** call it directly in a unit test or debugger, **(b)** compose it inside another Porcelain command without shelling out to `subprocess.run(["mycli", "docs", "refresh"])`, and **(c)** attach either a TTY progress bar, a `--json` presenter, or a `-o report.json` writer on top without touching a line of domain logic.

---

## 7. Centralized Logging & Observability Architecture (`CLI-231`, `CLI-315`, `CLI-316`)

Never let each subcommand configure its own logger or scatter `print("[DEBUG] ...")` statements:

| Flag / Mode | Log Level | Destination | Purpose |
|---|---|---|---|
| `-q` / `--quiet` | `ERROR` | `stderr` | Suppresses info/progress; hard errors still print. |
| *(default)* | `WARNING` | `stderr` | Clean user-facing experience; warnings + errors only. |
| `-v` | `INFO` | `stderr` | High-level operational milestones (config paths loaded, files scanned, timing). |
| `-vv` | `DEBUG` | `stderr` | Detailed decision trace (cache hits/misses, SQL/HTTP metadata, hook resolution). |
| `-vvv` / `--debug` | `TRACE` | `stderr` + optional `--log-file` | Full diagnostic trace + exception stack traces (secrets STILL redacted!). |
| `--explain` / `--plan` | Structured summary | `stdout` / `stderr` | Explains *why* a complex command chose specific files/rules/actions without burying the user in raw `DEBUG` noise. |

**Mandatory Logging Rules:**
1. **Single Bootstrap:** Configure logging ONCE in `cli/app` before dispatching subcommands, attaching `SecretRedactor` as a mandatory filter on every handler.
2. **Silence Chatty Dependencies (`CLI-315`):** Explicitly pin third-party library loggers (`urllib3`, `httpx`, `asyncio`, `git`, `boto3`) to `WARNING` at `-v` so user info logs aren't drowned in HTTP pool internals (unlock them only at `-vvv`/`--debug`).
3. **Structured File Logs (`--log-file`):** Emit newline-delimited JSON (`timestamp_utc`, `level`, `command`, `run_id`, `step`, `duration_ms`, `message`) with `0o600` permissions in `$XDG_STATE_HOME/<app>/logs/` with bounded rotation.
