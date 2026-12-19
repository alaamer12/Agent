---
name: cli
version: 1.0.0
state: stable
last_updated_at: 2026/12/19
specialized: none
argument-hint: "[audit|build|harden] [target path or command]"
lint-accept:
  absolute-path: "Unix system paths (/usr/bin, /opt/homebrew, ~/.zsh_history, /etc/xdg) appear only as canonical examples of what NOT to hardcode in a portability/security playbook; they are not paths on the author's machine."
description: >
  Architect, design, build, audit, and harden production-grade Command-Line Interfaces (CLIs)
  across Python, TypeScript/Node/Bun, Go, Rust, and C#/.NET. Use whenever designing a new CLI,
  structuring command trees (Git-style plumbing/porcelain), designing flags/arguments (--flag/--no-flag,
  short options, --, stdin/stdout -), separating stdout/stderr, controlling output volume and built-in
  exports, handling TTY/pipes/CI/AI-agent execution, building actionable errors and stable exit codes,
  implementing atomic writes/TOCTOU-safe paths/secret redaction/signal cleanup/concurrency locks,
  creating config precedence/doctor/shell completions, or running a /cli codebase audit.
---

# CLI Engineering & Architecture Playbook (`/cli`)

A production CLI is not a pile of argument parsers wired to `print()`. It is simultaneously **four public interfaces sharing one binary**:

1. **A Human Interface** — discoverable, scannable, bounded in output volume, forgiving of typos, and responsive on slow work.
2. **A Unix Pipeline / Scripting Interface** — pure `stdout`, diagnostic `stderr`, clean `SIGPIPE` exit, stable `--plain`/`--json`/`--ndjson`, and deterministic exit codes.
3. **A Headless CI/CD & Automation Interface** — zero interactive hangs, strict `--no-input` / `--yes` / `--dry-run`, atomic writes, concurrency locks, and bounded timeouts.
4. **An AI Coding Agent Interface** — PTY-aware (never fooled when an agent allocates a pseudo-terminal), context-bounded by default, machine-introspectable, and structured in both success and failure.

**Core Architectural Rule:** Never pick between humans, scripts, CI, and AI agents. Build **one pure, independently debuggable Plumbing Core** that returns typed results and emits structured events, then place an **Adaptive Porcelain & Presenter Layer** above it that renders appropriately for `TTY`, `Pipe`, `CI`, `Agent`, or explicit `-o/--output` export without altering command semantics.

---

## 1. The 3-Tier Policy Classification (Preventing Over-Enforcement)

Not every guideline in this playbook carries the same weight. Agents and reviewers MUST classify every rule into one of three tiers so safety bugs are never downgraded to "nice to have" and stylistic preferences are never enforced as build blockers:

| Tier | Name | Enforcement Rule | Representative Scope |
|---|---|---|---|
| **Tier 1 (`T1`)** | **Mandatory Safety & Correctness Invariants** | **Always enforce (`P0`/`P1`).** Violating these corrupts data, leaks secrets, hangs pipelines, breaks security boundaries, or lies via exit codes. | `shell=False` / no command injection, zero secrets in `argv`/logs, atomic writes + TOCTOU-safe paths, non-zero exit on failure, `stdout`/`stderr` separation, no prompts when non-interactive, bounded `Ctrl+C` cleanup, concurrency locks, no empty catch blocks. |
| **Tier 2 (`T2`)** | **Quality, Automation & UX Contracts** | **Enforce for production CLIs (`P1`/`P2`).** Document explicit waivers if a command is purely internal/local. | Strict parsing (`allow_abbrev=False`), `--help` on every subcommand with examples, `NO_COLOR`/`TERM=dumb`, bounded default output volume + `-o` export, `--json` contract, `--dry-run` on mutating ops, `SIGPIPE` silence, config precedence + `config show --effective`, `doctor`, cross-platform E2E tests. |
| **Tier 3 (`T3`)** | **Configurable Project Preferences** | **Defer to project spec.** Decide once per CLI, document it, and enforce internal consistency. | `noun-verb` vs `verb-noun` ordering, `-v` meaning (`--verbose` vs `--version`), `--format json` vs `--json`, default pagination size (`20` vs `25` vs `50`), pager choice, shell support matrix, whether `--no-*` opposites exist for specific flags. |

---

## 2. Canonical 4-Layer Reference Architecture

Every non-trivial CLI MUST respect this strict downward ownership hierarchy. Commands MUST NEVER shell out to their own CLI binary or couple parsing directly to business logic or terminal rendering:

```text
                   [ Human TTY | Pipe | CI | AI Agent ]
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ LAYER 1: CLI Adapter & Strict Parser (Thin Shell)                       │
│  - Parses argv + Env + Config via single Precedence Resolver            │
│  - Enforces exact matching, --, --flag/--no-flag, mutual exclusions     │
│  - Produces immutable, validated CommandInput DTO (zero business logic) │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ LAYER 2: Porcelain Commands (Ergonomic Workflows & Guardrails)          │
│  - Composes Plumbing steps into human-friendly tasks (e.g. `deploy`)    │
│  - Owns --dry-run preview, TTY/CONIN$ confirmations, & progress policy  │
│  - Injects OperationContext (cancellation token, timeout, dryRun flag)  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ LAYER 3: Plumbing Primitives (Atomic, Pure, Independently Debuggable)   │
│  - Single-responsibility use cases; directly unit-testable via DTOs     │
│  - Never prints directly; returns typed Result + emits Progress/Events  │
│  - Independently invocable for debugging/scripting (`tool plumbing ...`)│
└─────────────────────────────────────────────────────────────────────────┘
                                    │
              ┌─────────────────────┴──────────────────────┐
              ▼                                            ▼
┌────────────────────────────────────┐   ┌────────────────────────────────┐
│ LAYER 4A: stdout Data Presenter    │   │ LAYER 4B: stderr Diagnostics   │
│ - TTY bounded table (e.g. 20 rows) │   │ - Spinners/progress (TTY only) │
│ - --json / --ndjson / --plain      │   │ - Warnings, --verbose/--debug  │
│ - -o file (atomic write, 0 ANSI)   │   │ - Actionable errors + prompts  │
└────────────────────────────────────┘   └────────────────────────────────┘
```

---

## 3. Reference Routing Table (Progressive Disclosure)

Load **only** the reference files required for the current task (or all relevant ones during a full `/cli` audit):

| Reference File | Load When Working On... |
|---|---|
| `references/00-cli-contract-and-command-archetypes.md` | **Start here for new commands/CLIs:** Pre-Design Checklist, 6-Archetype Conditional Rules Matrix, System-Output Matrix, CLI Contract Template, 4-Priority Roadmap. |
| `references/01-principles-audiences-and-standards.md` | Starting a new CLI spec, defining Human/Script/CI/Agent contracts, resolving standard conflicts (`NO_COLOR`, POSIX, GNU, `clig.dev`). |
| `references/02-command-architecture-and-extensibility.md` | Designing command trees, Git 3-tier `plumbing`/`porcelain`, Command Pattern, registries, aliases, plugins, and hook recursion/isolation. |
| `references/03-parsing-arguments-and-flags.md` | Flag grammar, `--flag`/`--no-flag` symmetry, short-flag budgets, `allow_abbrev=False`, `--`, `-`, negative numbers, global option conflicts. |
| `references/04-help-discoverability-and-completions.md` | Writing `--help`, `stdout` vs `stderr` help routing, examples, "Did you mean?", doc-drift tests, and registry-generated shell completions. |
| `references/05-streams-output-volume-and-terminal-ui.md` | `stdout`/`stderr` isolation, bounded output (20-row rule), built-in `-o` export, `--json`/`--ndjson`/`--plain`, `NO_COLOR`/`FORCE_COLOR`, `SIGPIPE`, pagers, terminal cleanup. |
| `references/06-interactivity-prompts-and-tty-contracts.md` | TTY detection, AI-agent PTY traps, `--no-input`/`--yes`, controlling terminal (`/dev/tty` / `CONIN$`) with piped stdin, secret echo suppression. |
| `references/07-errors-exceptions-and-exit-codes.md` | Actionable 3-part errors, JSON error envelopes, canonical exit codes, partial failures, child-process exit propagation, secret redaction. |
| `references/08-reliability-signals-concurrency-and-recovery.md` | Formal signal & batch transaction state machines, `Ctrl+C` double-tap, process groups/Job Objects, `--dry-run`, retries/timeouts, stale-lock recovery, pipe deadlocks. |
| `references/09-filesystem-paths-and-security.md` | Atomic writes (in `target.parent`), TOCTOU-safe confinement (`O_NOFOLLOW`/`dir_fd`/`os.Root`), Zip-Slip, `shell=False`, ban on `argv` secrets, env allowlists. |
| `references/10-configuration-diagnostics-and-state.md` | Config precedence stack, XDG v0.8 + macOS/Windows paths, schema migrations, `config show --effective`, `doctor`, artifact & background-job inspection. |
| `references/11-portability-performance-and-distribution.md` | Linux/macOS/Windows quoting/paths/CRLF/UTF-8, startup budgets (`--help` < 100 ms), lazy imports, package-manager-aware updates, signing, deprecations. |
| `references/12-stack-playbooks.md` | Concrete implementation patterns for **Python**, **TypeScript/Node/Bun**, **Go**, **Rust**, and **C#/.NET**. |
| `references/13-pitfalls-catalog.md` | Lookup table of all **325 classified CLI failure modes (`CLI-001`–`CLI-325`)** mapped to Policy Tiers, triggers, and fixes. |
| `references/14-audit-gates-and-verification.md` | Running a `/cli` audit, grep heuristics, 7-field finding format, **9 CI Quality Gates**, **15-row Test Matrix**, **5 Hostile Suites**, and **Scenarios A–F**. |

---

## 3B. Before & After Examples Routing Table (`examples/`)

Load the matching contrast-pair file **before** implementing or refactoring any subsystem. Each file pairs realistic `❌ BEFORE` anti-patterns with concrete failure traces, drop-in `✅ AFTER` implementations, runtime `stdout`/`stderr`/exit-code proofs, and automated test assertions. Snippets are **illustrative, not stack mandates** — Python is the worked example in most pairs; the same contracts in TypeScript, Go, Rust and C# live in `references/12-stack-playbooks.md` and `examples/07-polyglot-same-contract.md`:

| Example File | Load When Implementing or Fixing... |
|---|---|
| `examples/01-parsing-flags-and-commands.md` | Strict `allow_abbrev=False` parsing, `--flag`/`--no-flag` symmetry, `--clear-*` lists, `--`, Plumbing/Porcelain Command Pattern, `--help` & typo recovery. |
| `examples/02-streams-volume-and-export.md` | The "100 Files" problem (bounded 20-row TTY view + atomic `-o` export + pure `--json`), `NO_COLOR`/`FORCE_COLOR`/ASCII fallback, clean `SIGPIPE`. |
| `examples/03-interactivity-errors-and-agents.md` | Piped `stdin` + `/dev/tty`/`CONIN$` destructive confirmation, typed `CliError` + 3-part/JSON errors + redaction, AI-agent PTY defense. |
| `examples/04-reliability-signals-and-safe-fixes.md` | Multi-file atomic batch commit + `--resume` + zero-mutation `--dry-run`, `--check`/`--fix`/`--unsafe-fixes`, `Ctrl+C` PGID teardown + pipe deadlock fix, `flock` locks. |
| `examples/05-filesystem-security-and-config.md` | Atomic writes in `target.parent`, Go `os.Root`/TOCTOU confinement, `--token-stdin` + `shell=False` + `--` + minimal env, XDG v0.8 absolute check + logging. |
| `examples/06-testing-and-audit-outputs.md` | Real entry-point subprocess test harness (isolated `HOME`, stream/exit assertions) and a **golden 7-field `/cli` audit finding** contrast pair. |
| `examples/07-polyglot-same-contract.md` | The same strict-parse and clean-exit contracts shown side-by-side in Python, TypeScript, Go, Rust and C# — load when the target stack is not Python or when comparing idioms. |

### Anchor Contrast (Why Dual-Channel + Bounded Export Matters)

```python
# ❌ BEFORE: Progress & JSON collide on stdout; 100+ items flood TTY; piping `> out.txt` drags spinner into file.
console = Console()  # writes to stdout!
console.print("Scanning...")
console.print_json(json.dumps(all_100_matches))  # Corrupts JSON + forces pipe workarounds!

# ✅ AFTER: Pure stdout data, stderr diagnostics, bounded 20-row TTY default, built-in atomic `-o` export.
err_console = Console(stderr=True)               # Diagnostics/progress strictly on stderr
if output_path:
    atomic_write_text(output_path, serialize(all_matches, fmt=fmt))  # 0 ANSI, atomic swap
    err_console.print(f"Wrote {len(all_matches)} matches to {output_path}")
elif fmt == "json":
    sys.stdout.write(json.dumps({"schema_version": "1", "count": len(shown), "total": total, "truncated": truncated, "results": shown}) + "\n")
```

---

## 4. Operating Modes

### Mode A: Architecting or Building a New CLI
1. Load `00`, `01`, `02`, `03`, `12` (target stack), and the relevant `examples/01`–`05` contrast pairs.
2. Establish the **CLI Contract Table** (Tier 3 choices locked explicitly: command grammar, `-v` meaning, global flags, output formats, exit code map, supported OS/shells).
3. Design **Plumbing primitives first** with pure input/output DTOs, then layer Porcelain ergonomics and dual-channel Presenters on top.
4. Wire the **9 CI Quality Gates** and **15-Row Test Matrix** (`14-audit-gates-and-verification.md`) before shipping v1.0.

### Mode B: Running a `/cli` Codebase Audit
1. Inspect the actual repository (entry points, parser definitions, subprocess calls, file I/O, logging/console setup, packaging config, tests). NEVER give generic advice ungrounded in code.
2. Load `references/14-audit-gates-and-verification.md`, `references/13-pitfalls-catalog.md`, and `examples/06-testing-and-audit-outputs.md` (golden finding format).
3. Run the **18-Area Checklist** and **Stack-Specific Grep Heuristics**.
4. Report every finding using the **Mandatory 7-Field Finding Format**, tagged with Priority (`P0`/`P1`/`P2`), Policy Tier (`T1`/`T2`/`T3`), and Epistemic Status (`Confirmed Defect` | `Architectural Risk` | `Unverified Recommendation`).
5. Split the remediation plan cleanly into **Phase 1: Mandatory Safety & Reliability Fixes (`P0`/`P1`)** and **Phase 2: Usability & Maintainability Polish (`P2`)**.

### Mode C: Targeted Sub-System Hardening
Load only the relevant 1–2 `references/` files PLUS the matching `examples/` contrast-pair file (e.g., `references/05` + `examples/02` for output volume & `-o` export), apply the formal contract, and verify against the matching Hostile Test Suite in `14`.

---

## 5. Twelve Non-Negotiable Red-Line Rules (`T1` Blockers)

Any CLI violating these fails review immediately:

1. **Zero Data/Diagnostic Mixing:** Progress bars, spinners, warnings, and logs MUST NEVER touch `stdout` when data or structured output is emitted.
2. **Zero Silent Failures or Lying Exit Codes:** Every failure returns a documented non-zero exit code; empty `catch`/`except` blocks are banned.
3. **Zero Secrets in `argv`, Logs, or Crash Reports:** Never accept passwords/tokens as ordinary CLI flags; centrally redact secrets across all diagnostic sinks.
4. **Zero Shell-String Injection:** Never pass user input through `shell=True` or shell concatenation; use argument arrays (`shell=False`) and reject `eval`.
5. **Zero Unattended Hangs:** Never block waiting for interactive input when `stdin` is non-TTY, `--no-input` is set, or `CI=true`; fail fast with the exact required flag.
6. **Zero Half-Written Files:** Important writes use temp-file-in-same-directory + `fsync` + atomic `os.replace`/`rename` with guaranteed cleanup.
7. **Zero String-Only Path Confinement:** Defend against symlink escapes and TOCTOU races (`O_NOFOLLOW`/`dir_fd`/`os.Root`), plus Zip-Slip on archives.
8. **Zero Mutating Dry-Runs:** `--dry-run` MUST guarantee zero filesystem, database, or remote mutations.
9. **Zero Terminal Corruption on Crash/Interrupt:** Always restore cursor visibility, exit alternate screen, reset terminal modes, and bound `Ctrl+C` cleanup.
10. **Zero Orphan Subprocesses or Pipe Deadlocks:** Drain child pipes concurrently and isolate child process groups / Job Objects so cancellation terminates descendants.
11. **Zero Unbounded Terminal Floods Without Escape Hatches:** Large collections default to bounded output with explicit total count and `--limit`/`--all`/`-o` flags.
12. **Zero Entry-Point Blindness in Tests:** Test the actual installed executable via subprocess/PTY asserting `stdout`, `stderr`, exit code, and filesystem side effects separately.
