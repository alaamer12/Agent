# 01 — CLI Principles, Four Audiences, Policy Tiers & Authoritative Standards

A CLI fails in production not because its core algorithm is wrong, but because its author designed for one execution context (their own interactive terminal) while real callers arrive from pipes, cron jobs, Windows PowerShell, CI runners, and AI coding agents.

**Epistemic Labels Used Across This Skill:**
- **`[Official Standard]`:** Specified in POSIX Utility Conventions, GNU Coding Standards, XDG Base Directory v0.8, `NO_COLOR`, or official language/OS documentation.
- **`[Platform Contract]`:** Enforced by Linux, macOS, or Windows kernel/shell/terminal behavior.
- **`[Framework]`:** Provided by a specific CLI library (`argparse`, `click`, `typer`, `cobra`, `clap`, `rich`, `System.CommandLine`).
- **`[Pattern]`:** Proven cross-industry CLI engineering convention (`clig.dev`, `12-Factor CLI Apps`, Git, `gh`, `ripgrep`, `uv`).
- **`[Architecture Rec]`:** Structural contract established by this playbook.

---

## 1. The Four Simultaneous Audiences

Every command must behave predictably across four distinct callers without forcing callers to wrap it in brittle workarounds:

| Dimension | 1. Interactive Human (TTY) | 2. Unix Script / Pipeline | 3. Headless CI / Cron | 4. AI Coding Agent (2025–2026+) |
|---|---|---|---|---|
| **Primary Need** | Fast comprehension, ergonomics, undo/dry-run safety, bounded scannable display. | Clean `stdout` bytes, predictable parsing, silent `SIGPIPE` exit, zero prompts. | Deterministic exit codes, non-interactive fail-fast, bounded timeouts, atomic writes. | High signal-to-token ratio, stable JSON schema, explicit pagination/truncation metadata, actionable retryable errors. |
| **How They Detect Failure** | Human-readable 3-part error + remediation on `stderr`. | Exit code (`$?`) + `pipefail`. | Non-zero exit code + structured CI logs. | Exit code first, then structured JSON error on `stderr` with `retryable` + exact next command. |
| **Hidden Trap** | Flooding 500 lines scrolls error off screen; raw tracebacks overwhelm. | Progress bars or ANSI colors on `stdout` corrupt `jq`/`awk`/redirected files. | Prompts hang until 6-hour CI job timeout; `PATH` differs from local dev shell. | **The PTY Trap:** Agent harnesses frequently allocate a pseudo-terminal (`isatty() == true`), tricking CLIs into launching interactive menus, pagers, or 10,000-line dumps that overflow context windows! |
| **Required Contract** | Bounded default view (e.g., 20 rows), subtle color on TTY, rich `--help` examples, interactive confirm on destructive ops. | Pure `stdout`, plain/JSON output, disable animations & pagers when `!stdout.isTTY`, support `-` and `--`. | Honor `CI=true`, `--no-input`, `--yes`, strict timeouts, lockfiles, and clean signal teardown. | Support `--json`, `--ndjson`, `--fields`, `--limit`, explicit `"truncated": true`, concise `<50`-line `--help`, schema introspection, and env detection (`CI`, `NO_COLOR`, `TERM=dumb`, agent env markers). |

---

## 2. Operationalizing the Eight Dimensions of Production CLIs

| Dimension | What Failure Looks Like | Concrete Engineering Contract | Verification Gate |
|---|---|---|---|
| **1. Predictable Grammar** | `update` vs `upgrade`, `--verb` accidentally matching `--verbose`, inconsistent `-v`. | Single verb taxonomy, strict parsing (`allow_abbrev=False`), explicit `--flag`/`--no-flag` symmetry, documented short-flag budget. | Parser test suite rejects unknown flags, extra positionals, and ambiguous abbreviations with exit `2`. |
| **2. Stream Purity** | `tool search --json > out.json` produces invalid JSON because a spinner wrote to `stdout`. | `stdout` = primary data ONLY; `stderr` = progress, warnings, logs, prompts, errors. | Automated test asserts `json.loads(proc.stdout)` succeeds while `stderr` carries diagnostics. |
| **3. Output Volume & Export Control** | Listing 100 matches floods terminal; user pipes `> file.txt` and drags progress bar into file. | Default bounded TTY output (e.g., 20 items) + clear remainder notice + `--limit`/`--all` + built-in atomic `-o/--output <file>`. | Large-collection test verifies bounded TTY view, full `--all`, and clean atomic `-o` file. |
| **4. Safe & Recoverable Execution** | Batch command fails at item 14/20 leaving corrupted files; `Ctrl+C` leaves stale lock & hidden cursor. | Atomic writes in `target.parent`, `--dry-run` (zero mutations), transactional summary/resume, stale-lock recovery, bounded signal teardown. | Interrupted batch test verifies 0 corrupted files, restored cursor, and clean retry/resume. |
| **5. Security by Default** | `--password secret` leaks in `ps aux` & history; `shell=True` enables injection; symlink escapes project dir. | Ban secrets in `argv`, central secret redaction, `shell=False` everywhere, TOCTOU-safe confinement (`O_NOFOLLOW`/`dir_fd`/`os.Root`). | Security test suite runs path-traversal, symlink-race, injection, and secret-redaction checks. |
| **6. Honest Diagnostics & Exit Codes** | Empty `except: pass`, exit `0` on failure, raw traceback for missing file, hidden config source. | Typed errors with 3-part format, stable exit code table, `config show --effective`, `doctor` environment checker. | Every failure mode test asserts exact exit code, zero raw traceback (without `--debug`), and non-empty remediation. |
| **7. True Portability** | Works on Linux Bash, breaks on Windows PowerShell/CMD, spaces in paths, CRLF, or non-UTF-8 console. | Platform-neutral path APIs, explicit UTF-8 + ASCII fallback, Windows ACL/signal/quoting handling, tested installed binary. | Cross-platform CI matrix runs installed executable on Linux, macOS, and Windows. |
| **8. Modularity & Extensibility** | 3,000-line `main.py` mixing parsing, file I/O, and printing; broken plugin kills `--help`. | 4-layer architecture (`Adapter -> Porcelain -> Plumbing -> Presenter`), centralized registry, isolated plugins, recursion-safe hooks. | Unit tests exercise Plumbing with zero CLI/TTY setup; broken plugin test verifies core commands survive. |

---

## 3. Authoritative Standards Baseline & Where Standards Disagree

Real-world CLI standards agree on fundamentals and disagree on several edge cases. Never leave disagreements implicit — surface them and lock a single project policy:

| Topic | Authoritative Standard(s) | Known Disagreement in Ecosystem | Recommended Project Resolution (`[Architecture Rec]`) |
|---|---|---|---|
| **Option Syntax** | POSIX (`-a`, `-abc`, `--`) + GNU (`--long`, `--key=val`) `[Official Standard]` | POSIX originally forbade options *after* positional arguments; GNU permits interleaving. | Permit option interleaving before and after positionals up to `--`; strictly respect `--` as end-of-options. |
| **Color Precedence (`NO_COLOR` vs `FORCE_COLOR`)** | `no-color.org` (2017–2026) & `force-color.org` `[Pattern]` | Python (`NO_COLOR` wins over `FORCE_COLOR`) vs Node.js (`FORCE_COLOR` wins over `NO_COLOR`). Also `NO_COLOR` disables *color* only, not bold/underline. | **Deterministic Order:** Explicit CLI flag (`--color=always\|never` / `--no-color`) > `NO_COLOR` (non-empty) > `FORCE_COLOR` (non-empty) > `TERM=dumb` > `isTTY`. Provide `--plain` to strip *all* styling (bold/underline/box drawing). |
| **Help Stream (`--help`)** | GNU / `clig.dev` `[Pattern]` | Some legacy parsers print `--help` to `stderr` alongside usage errors. | Explicit `--help` / `-h` / `help` writes to **`stdout`** and exits **`0`** (so `tool --help \| less` works). Invalid usage writes concise error + example to **`stderr`** and exits **`2`**. |
| **Exit Code Taxonomy** | POSIX (`0`, `1`, `2`, `126`, `127`, `128+sig`) vs BSD `sysexits.h` (`64–78`) `[Official Standard]` | `sysexits.h` is BSD-derived (not POSIX) and overly mail-centric; raw `0/1` is too coarse for scripts/agents. | Use `0` (success), `1` (general error), `2` (usage/parse error), small documented domain codes `3–10` (auth, config, not-found, network, partial, conflict, dry-run), and never allocate `126–165` (shell/signal reserved). |
| **macOS Config Paths** | XDG Base Dir v0.8 vs Apple `~/Library/Application Support` `[Platform Contract]` | GUI macOS apps use `~/Library`; developer CLI tools (`git`, `gh`, `ripgrep`, `uv`) widely honor `XDG_CONFIG_HOME` (`~/.config`) on macOS too. | Honor `$XDG_*` env vars on **all** Unix platforms when explicitly set (and absolute!). Default macOS CLI tools to `~/.config/<app>` (developer CLIs) OR `platformdirs` (`~/Library`) — pick one and expose `config path`. |
| **`SIGPIPE` Exit Behavior** | POSIX `SIGPIPE` (`141`) vs clean `0`/`1` `[Platform Contract]` | In `bash -o pipefail`, exiting `141` or `1` when piping to `head` fails the pipeline; Python throws noisy `BrokenPipeError` (exit `120`). | Catch `BrokenPipeError`/`EPIPE` at CLI boundary, suppress traceback, flush/redirect `stdout` to `devnull`, and exit cleanly (documented policy: `0` for quiet pipe consumer truncation or POSIX `141` when strict signal propagation is required — NEVER unhandled traceback `120`). |
| **Default Piped Format** | `clig.dev` vs AI-Agent CLI Guides `[Pattern]` | `clig.dev` favors plain line-oriented text when piped; some agent guides auto-switch to JSON when `!isTTY`. | **Do NOT silently switch `stdout` schema between TTY and pipe unless documented!** Prefer plain/line-oriented or explicit `--json` / `--format`, because scripts expecting text break if JSON suddenly appears. If auto-JSON on non-TTY is chosen, document it loudly as a v1 contract. |

---

## 4. Authoritative Primary Sources

- Command Line Interface Guidelines (`clig.dev`): https://clig.dev/
- POSIX Utility Conventions (IEEE Std 1003.1): https://pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap12.html
- GNU Coding Standards (Command-Line Interfaces): https://www.gnu.org/prep/standards/html_node/Command_002dLine-Interfaces.html
- XDG Base Directory Specification v0.8: https://specifications.freedesktop.org/basedir-spec/latest/
- `NO_COLOR` Convention: https://no-color.org/
- 12-Factor CLI Apps: https://medium.com/@jdxcode/12-factor-cli-apps-dd3c227a0e46
- OWASP Cheat Sheet Series (OS Command Injection, Path Traversal, Secrets): https://cheatsheetseries.owasp.org/
