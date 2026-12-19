# 14 — Operational CLI Audit, 9 CI Quality Gates, Test Matrix & Self-Tests

> **Worked Before/After Examples:** See `examples/06-testing-and-audit-outputs.md` for concrete avoid-vs-prefer implementations, runtime proofs, and test assertions.

Covers **`CLI-241`–`CLI-266`** plus the complete `/cli` audit methodology, grep heuristics, 9 enforceable quality gates, 15-row reusable test matrix, 5 hostile test suites, and 6 worked acceptance self-tests.

A `/cli` audit is an **evidence-based inspection of actual source code, parser definitions, subprocess calls, filesystem writes, packaging manifests, and live CLI execution** — NEVER generic advice.

---

## 1. Operational 18-Area `/cli` Codebase Audit Checklist

Inspect the actual repository across all 18 areas before reporting findings:

1. **Command Architecture & Naming:** Consistent verb taxonomy, no catch-all commands, collision checks, stable aliases, Git-style Plumbing/Porcelain separation (`CLI-001`–`CLI-012`, `CLI-226`–`CLI-240`).
2. **Argument & Flag Parsing:** Strict unknown-flag/positional rejection, `allow_abbrev=False`, `--flag`/`--no-flag` symmetry, `--` & `-`, negative numbers, mutually exclusive conflicts, value bounds (`CLI-013`–`CLI-033`).
3. **Help & Documentation:** Subcommand help, examples first, defaults/env vars/destructive labels, `stdout` for `--help` vs `stderr` for errors, zero ANSI when piped, doc-drift checks (`CLI-034`–`CLI-048`).
4. **Streams & Output Volume:** Strict `stdout` vs `stderr`, pure `--json`/`--ndjson`/`--plain`, bounded default display (20 rows) + `--all`/`--limit`/`-o` atomic export, `SIGPIPE` silence (`CLI-049`–`CLI-066`).
5. **Interactivity & TTY:** `stdin.isTTY` + `CI` + AI-agent PTY defense, `--no-input` / `--yes`, `/dev/tty`/`CONIN$` for piped stdin + confirm, echo-off secrets (`CLI-067`–`CLI-077`).
6. **Errors & Exit Codes:** Typed errors, zero empty catch blocks, actionable 3-part errors + JSON error envelope, stable exit-code map, partial failure exit `5`, child exit propagation (`CLI-078`–`CLI-092`).
7. **Reliability & Recovery:** Timeouts, smart transient-only retries, true zero-mutation `--dry-run`, atomic batch checkpoints/resume, bounded `Ctrl+C` cleanup, process-group kill, stale-lock recovery (`CLI-093`–`CLI-110`).
8. **Filesystem & Paths:** Explicit path bases, project-root discovery, spaces/Unicode/`-` filenames, atomic writes in `target.parent`, TOCTOU confinement (`O_NOFOLLOW`/`os.Root`), Zip-Slip guard, symlink policy (`CLI-111`–`CLI-130`).
9. **Security & Secrets:** Zero `argv` secrets, central secret redaction, minimal subprocess env allowlist, `shell=False`, no `eval`, deletion blast-radius check, verified updates (`CLI-131`–`CLI-149`).
10. **Configuration & State:** Centralized precedence stack, XDG v0.8 (absolute env validation) + OS dirs, schema version + validation before work, `config show --effective`, secret redaction (`CLI-150`–`CLI-165`).
11. **Terminal UI & Accessibility:** `NO_COLOR`/`FORCE_COLOR`/`TERM=dumb`, narrow-width wrapping, ASCII fallback for non-UTF-8, color-independent symbols, pager TTY guard, guaranteed cursor/termios restore (`CLI-166`–`CLI-180`).
12. **OS & Shell Portability:** Path APIs, Windows ACLs/quoting/CRLF/UTF-8, signal abstraction, `which`/`LookPath`, spaces in install dir, installed binary tests (`CLI-181`–`CLI-195`).
13. **Performance & Long-Running Ops:** Lazy imports (`--help` < 100 ms), streaming large files, accurate progress + heartbeat, bounded concurrency, zero pipe deadlocks (`CLI-196`–`CLI-210`).
14. **Installation & Distribution:** Install/uninstall docs, version pinning, package-manager-aware updates, packaged asset checks, checksum/signature verification, deprecation policy (`CLI-211`–`CLI-225`).
15. **Extensibility, Plugins & Hooks:** Modular layout, shared global options, plugin collision/isolation/least-privilege, hook ordering, recursion guard, hook timeouts (`CLI-226`–`CLI-240`).
16. **Testing & QA:** Actual entry-point subprocess & PTY tests, isolated `HOME`, stdout/stderr/exit assertions, hostile edge cases, executable doc examples (`CLI-241`–`CLI-266`).
17. **Advanced Diagnostics & Completions:** Registry-generated shell completions + dynamic `<50 ms` completion, `doctor` command, missing vs invalid project distinction, external tool version checks, artifact manifest (`CLI-267`–`CLI-286`).
18. **AI Coding Agent Readiness:** PTY-safe non-interactive detection, bounded context output + `truncated` metadata, `<50`-line `--help`, machine-readable JSON errors with `retryable` + input echo (`CLI-287`–`CLI-325`).

---

## 2. Stack-by-Stack Codebase Grep / Static-Inspection Red Flags

Hunt systematically for these exact high-signal patterns during a `/cli` audit:

### A. Python Repo Red Flags
- `ArgumentParser(` **without** `allow_abbrev=False` (accidental prefix matching!).
- `shell=True`, `os.system(`, `eval(`, `exec(` (command/code injection).
- `except:` or `except Exception:\s*pass` (swallowed failures!).
- `Console()` used for warnings/progress/errors instead of `Console(stderr=True)`, or `print(...)` inside `--json` paths.
- `open(..., "w")` without `encoding="utf-8"` or writing directly to config/registry paths without atomic temp+`os.replace`.
- `tempfile.NamedTemporaryFile` using default `/tmp` before `os.replace(tmp, project_path)` (cross-FS `EXDEV` crash!).
- `Popen(... stdout=PIPE).wait()` without `communicate()` (64 KiB pipe deadlock!).
- `--password`, `--token`, `--api-key`, `--secret` accepted as ordinary CLI flags.
- `input(` or `click.confirm(` called without checking non-interactive / `--no-input` / `CI`.
- Heavy top-level imports (`requests`, `httpx`, `pandas`, `rich.table`, `sqlalchemy`) executed before `--help`.
- Missing `BrokenPipeError` handler at entry point.

### B. TypeScript / Node.js / Bun Repo Red Flags
- `child_process.exec(` or `spawn(..., { shell: true })` with interpolated user strings.
- `console.log(` used for spinners, progress, or error messages (mixes into `stdout`!).
- Missing `process.stdout.on("error", ...)` handler for `EPIPE`.
- `process.env` passed wholesale to untrusted child hooks/plugins.
- `fs.writeFileSync(target, ...)` for state/config without temp-file atomic rename.
- Interactive `inquirer`/`prompts` invoked without checking `process.stdin.isTTY && !process.env.CI && !opts.noInput`.

### C. Go Repo Red Flags
- `fmt.Println` / `log.Println` writing diagnostics to `os.Stdout` or ignoring `cmd.OutOrStdout()` / `cmd.ErrOrStderr()`.
- `os.Open(filepath.Join(base, untrusted))` instead of Go 1.24+ `os.OpenInRoot` / `os.Root`.
- `exec.Command("sh", "-c", ...)` with interpolated arguments.
- `http.Get(...)` / `http.DefaultClient` (infinite timeout!).
- Unchecked `defer f.Close()` on writable files (misses write/flush errors!).

### D. Rust Repo Red Flags
- Bare `println!` in streaming commands (panics on `SIGPIPE` when piped to `head`!).
- `std::fs::write` on critical state files instead of `NamedTempFile::new_in(parent)` + `persist`.
- `Command::new("sh").arg("-c")` with formatted user strings.
- Unchecked `.unwrap()` / `.expect()` on user paths, UTF-8, or network calls.

### E. C# / .NET Repo Red Flags
- `ProcessStartInfo` using `Arguments = $"... {userInput}"` instead of `ArgumentList.Add(...)`, or `UseShellExecute = true`.
- `AnsiConsole.Write` (defaults to `stdout`) used for progress bars during `--json` output.
- Missing `CancellationToken` propagation into async I/O / subprocess waits.

---

## 3. Mandatory 7-Field Audit Finding Format

Every finding emitted during a `/cli` audit MUST use this exact schema:

```markdown
### [P0/P1/P2] [Tier T1/T2/T3] [Confirmed Defect | Architectural Risk | Unverified Recommendation] Short Title (`CLI-XXX`)
1. **Location & Affected Command(s):** `path/to/file:line` — `<command / subsystem>`
2. **What Currently Happens:** Exact observed code, flag, or runtime behavior.
3. **Why It Is Wrong:** Which CLI contract, safety invariant, or caller context (Human / Pipe / CI / Agent) breaks.
4. **Expected Behavior (POSIX & Windows):** Exact contract across TTY, redirected streams, non-interactive CI, and supported OSes.
5. **Proposed Implementation:** Concrete stack-native fix grounded in the repo's dependencies.
6. **Classification:** `P0`/`P1`/`P2` · `T1`/`T2`/`T3` · `Confirmed Defect` / `Architectural Risk` / `Unverified Recommendation`
7. **Verification Steps:** Exact CLI invocation, pytest/test assertion, and pass criteria.
```

Always split remediation into **Phase 1: Mandatory Safety & Dependability Fixes (`P0` + `P1` / `T1` + core `T2`)** and **Phase 2: Usability & Maintainability Polish (`P2` / `T2` + `T3`)**.

---

## 4. The Nine Enforceable CLI Quality Gates (CI Blockers)

Wire these 9 automated gates into CI so regressions fail merges rather than generating ignored warnings:

| Gate # | Gate Name | What It Automatically Asserts |
|---|---|---|
| **Gate 1** | **Command Registration Gate** | Zero duplicate command/subcommand/alias names; consistent verb naming; no unintended catch-all; global options uniformly attached (`CLI-001`–`012`, `CLI-229`). |
| **Gate 2** | **Parser Strictness Gate** | Unknown flags, extra positionals, unintended prefix abbreviations (`--verb`), invalid ranges/enums, empty strings, and conflicting flag pairs all fail with exit `2`; `--` and `-` work (`CLI-013`–`033`). |
| **Gate 3** | **Help & Doc-Drift Gate** | Every command/subcommand `--help` exits `0` on `stdout`, strips ANSI when redirected, includes description/defaults/examples, stays concise, and generated reference docs match live registry (`CLI-034`–`048`, `CLI-225`, `CLI-266`). |
| **Gate 4** | **Stream Purity & Volume Gate** | `--json` output parses strictly with `json.loads` (`stdout` only); spinners/warnings go strictly to `stderr`; `NO_COLOR` emits 0 ANSI bytes; large collections paginate by default and export cleanly via `-o` (`CLI-049`–`066`, `CLI-173`). |
| **Gate 5** | **Error & Exit-Code Gate** | Expected errors emit zero raw tracebacks (without `--debug`), include remediation text, redact secrets, return exact documented non-zero exit codes, and propagate child failures (`CLI-078`–`092`). |
| **Gate 6** | **Filesystem & Security Gate** | Rejects `../` & symlink escapes, handles spaces/Unicode/`-` filenames, preserves atomic writes, bans `shell=True`/`eval`/argv secrets, enforces `0600` on secret files (`CLI-111`–`149`). |
| **Gate 7** | **Automation & Non-TTY Gate** | Running with closed/piped `stdin`, `--no-input`, or `CI=true` NEVER hangs; destructive ops require explicit `--yes`/`--force`; `--dry-run` produces zero filesystem mutations (`CLI-067`–`077`, `CLI-096`–`097`). |
| **Gate 8** | **Reliability, Signal & Concurrency Gate** | `Ctrl+C` exits `130` within bounded cleanup window restoring cursor/termios; `\| head -n 1` produces zero traceback; parallel runs respect locks without corruption; HTTP/subprocess calls enforce timeouts (`CLI-093`–`110`, `CLI-250`–`257`). |
| **Gate 9** | **Distribution & Packaging Gate** | Builds real package/binary, installs into clean isolated env (including a path with spaces!), verifies bundled templates/assets, `--help` startup budget, completions, and cross-platform CI matrix (`CLI-181`–`197`, `CLI-211`–`225`, `CLI-260`–`261`). |

---

## 5. The 15-Row Reusable CLI Test Matrix (`CLI-241`–`CLI-266`)

Run every applicable command through a shared parametrized harness covering all 15 execution conditions using an **isolated temporary `HOME` / `XDG_*` / project dir** (`CLI-262`, `CLI-263`):

| # | Test Condition | Expected Contract |
|---|---|---|
| **1** | Normal interactive PTY | Readable formatted output, bounded list view, color allowed |
| **2** | `stdout` redirected (`> file`) | Zero ANSI escapes, zero spinners/progress in `stdout`, valid plain/JSON |
| **3** | `stderr` redirected (`2> err.log`) | Diagnostics/errors isolated to `stderr`; `stdout` untouched |
| **4** | `stdin` piped / non-TTY | Never prompts on `stdin`; consumes piped input cleanly |
| **5** | `--no-input` / `CI=true` | Zero prompts; fails fast (exit `2`) with required flag if input missing |
| **6** | `NO_COLOR=1` (even in PTY) | Zero ANSI color sequences in `stdout` and `stderr` |
| **7** | Narrow terminal (`COLUMNS=40`) | No crash, no unreadable wrap explosion; degrades cleanly |
| **8** | `Ctrl+C` (`SIGINT`) mid-op | Bounded cleanup, cursor restored, lock released, no corrupt files, exit `130` |
| **9** | Downstream pipe closes (`\| head -n 1`) | Zero `BrokenPipeError` traceback |
| **10** | Invalid args / unknown flag / typo | Exit `2`, actionable error + example / "Did you mean?" on `stderr` |
| **11** | Read-only dir / `chmod 000` file | Exit `6`, clear OS permission explanation + remediation |
| **12** | Missing or invalid config file | Exit `4`, names exact file + invalid key/line (secrets redacted) |
| **13** | Large result set (5,000+ items / 100 MB) | Bounded TTY view (20 items), O(1) streaming `--ndjson`, clean `-o` export |
| **14** | Concurrent execution (2+ instances) | Lock prevents state corruption; second process reports lock owner cleanly |
| **15** | Network timeout / failing child process | Respects `--timeout`, exits `8` (or child status), reports partial state |

---

## 6. Five Hostile Verification Suites

1. **Pipe, Volume & Encoding Torture:** Run search/list with 2,000 items (including Arabic, CJK, spaces, newlines, and `-leading-dash.md` filenames) into `| head -n 1`, `--json > out.json`, `-o out.txt`, `NO_COLOR=1`, `TERM=dumb`, and simulated `CP1252` console encoding.
2. **Signal, Subprocess & Cleanup Torture:** Spawn a slow command with grandchild subprocesses inside a PTY; send 1st `SIGINT` (verify graceful cleanup + zero orphan grandchildren + cursor restore `\x1b[?25h` + lock removed); repeat with double `SIGINT` (verify immediate force-exit `< 200 ms`).
3. **Filesystem, Symlink & Concurrency Torture:** Attempt `../etc/passwd`, symlink inside project pointing outside, archive with Zip-Slip entry, read-only directory, cross-FS target, and 5 parallel mutating invocations + simulated crashed stale lockfile.
4. **Cross-Platform & Packaged Binary Torture:** Install built wheel/binary into a path with spaces (`C:\Test Dir\app` / `/tmp/test dir/app`), run from a subdirectory outside project root (`--cwd`), test Linux Bash/Zsh, macOS Zsh, and Windows PowerShell/CMD.
5. **AI Coding Agent PTY Torture:** Allocate a real PTY (`pty.openpty()`), set `CI=true` (and separately unset `CI` while passing `--no-input --json`), send invalid enum values and large queries; verify `< 50`-line `--help`, bounded JSON response with `truncated: true`, structured JSON error on `stderr` with `retryable`, and zero `\r` spinner spam.

---

## 7. Worked Acceptance Self-Tests (Scenarios A–F)

### Scenario A: Search Returning 100 Files — Human TTY vs. Built-In `-o` Export vs. Pipe
- **References:** `05-streams-output-volume-and-terminal-ui.md`, `03-parsing-arguments-and-flags.md`, `09-filesystem-paths-and-security.md`.
- **Execution:** `mycli docs search "auth"` matches 100 files. On interactive TTY, renders a clean width-adapted 20-row table to `stdout` and prints `"Showing 20 of 100 matches — pass --all, --limit N, or -o results.txt"` to `stderr`. Running `mycli docs search "auth" -o results.txt` writes all 100 matches atomically to `results.txt` (temp file in `results.txt`'s parent, zero ANSI codes, zero progress-bar bytes!) while showing a clean progress bar on `stderr`. Running `mycli docs search "auth" --all --plain | head -n 5` prints 5 clean paths with zero `BrokenPipeError` traceback.

### Scenario B: Multi-File `docs refresh` Failing at File 14 of 20 + Safe Resume
- **References:** `08-reliability-signals-concurrency-and-recovery.md`, `07-errors-exceptions-and-exit-codes.md`, `09-filesystem-paths-and-security.md`.
- **Execution:** `mycli docs refresh --dry-run` plans all 20 updates, validates paths/permissions, prints planned diff, and mutates 0 files. Live run acquires workspace lock, stages each file atomically in its parent dir, commits files 1–13, and hits a permission error on file 14. File 14's temp file is unlinked (original untouched), journal records `1–13 completed, 14 failed, 15–20 pending`, lock releases, command exits **`5`** (partial failure) with actionable remediation (`chmod` + `mycli docs refresh --resume`). After fixing permissions, `--resume` finishes 14–20 idempotently with zero duplicated entries and exits `0`.

### Scenario C: Piped `stdin` + Destructive Confirmation + Non-Interactive CI
- **References:** `06-interactivity-prompts-and-tty-contracts.md`, `07-errors-exceptions-and-exit-codes.md`.
- **Execution:** User runs `cat targets.json | mycli sessions purge`. The command reads `targets.json` fully from `stdin` (FD 0). Because `purge` is destructive and `--yes` was omitted: on an interactive terminal it opens `/dev/tty` (`CONIN$` on Windows) to ask `"Purge 12 sessions (irreversible)? [y/N]"` without corrupting piped stdin. In CI (`CI=true` or `--no-input` with no controlling TTY), it refuses to hang and exits **`2`** immediately with `"Re-run with '--yes' (or '--dry-run' to preview)"`.

### Scenario D: Secrets, Config Precedence & `config show --effective` / `doctor`
- **References:** `09-filesystem-paths-and-security.md`, `10-configuration-diagnostics-and-state.md`.
- **Execution:** User runs `cat token.txt | mycli auth login --token-stdin` (never `--token` in `argv`!). Token is stored in OS Keychain (or `0o600` credential file). Running `MYCLI_LIMIT=50 mycli --no-color config show --effective` prints every resolved value alongside its exact source (`cli`, `env`, `project`, `user`, `default`) with `auth.token = [REDACTED]`. Running `mycli doctor` checks runtime versions, required vs optional tools, writable XDG paths, and cleanly distinguishes a missing project from an invalid `.mycli/config.toml`.

### Scenario E: AI Coding Agent Running Inside a PTY
- **References:** `01-principles-audiences-and-standards.md`, `04-help-discoverability-and-completions.md`, `05-streams-output-volume-and-terminal-ui.md`, `07-errors-exceptions-and-exit-codes.md`.
- **Execution:** An AI agent spawns `mycli hooks list --help` inside a PTY: receives a concise `<50`-line help on `stdout` (exit `0`) showing examples, enum domains, and `--json`. Agent runs `mycli hooks run --format yaml --no-input --json`: rejects invalid enum `yaml`, prints a single valid JSON error object on `stderr` (`code: "E_USAGE"`, echoing `"yaml"`, listing valid values `table|plain|json|ndjson`, `retryable: false`), exits **`2`**. Agent retries with `--format json --limit 20`: receives pure JSON on `stdout` (`truncated: false`), zero `\r` spinner spam, exits `0`.

### Scenario F: Concurrent Execution, Stale Lock Recovery & `Ctrl+C` Cleanup
- **References:** `08-reliability-signals-concurrency-and-recovery.md`, `05-streams-output-volume-and-terminal-ui.md`.
- **Execution:** Terminal 1 runs `mycli lint fix` acquiring an atomic lockfile containing `{pid, hostname, started_at, cmd}`. Terminal 2 runs `mycli lint fix` simultaneously: immediately reports `"Locked by PID <N> (mycli lint fix, started 4s ago)"` and exits **`9`** without corrupting files. If Terminal 1 is killed via `SIGKILL`, the OS releases the `flock`/handle (or PID+start-time verification detects the stale lock cleanly). Pressing `Ctrl+C` once during a slow hook triggers bounded 3s graceful shutdown, kills the hook's process group (zero orphan grandchildren), restores terminal cursor (`\x1b[?25h`), removes lockfile, and exits **`130`**.
