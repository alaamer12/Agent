# 00 — CLI Contract Template, Command Archetypes & Pre-Design Checklist

Not every CLI rule applies equally to every command. Applying destructive-confirmation rules to a read-only search command creates friction; omitting atomic writes and locks from a batch file-mutator causes data corruption. Use this document to **(1)** run the pre-design checklist before creating any command/flag, **(2)** route rules conditionally by command archetype, **(3)** lock your project's CLI Contract, and **(4)** phase adoption in 4 priorities.

---

## 1. Per-Command Pre-Design Checklist (Ask BEFORE Writing Any Command or Flag)

Before adding a new command or flag, answer these 9 design questions explicitly:

| # | Design Question | Decision / Required Output |
|---|---|---|
| **1. Command Archetype** | Which archetype is this command (Query, Batch Mutator, Destructive, Network, Subprocess Wrapper, Meta)? | Determines exact mandatory flags, safety gates, and exit codes (Section 2). |
| **2. Toggle & Symmetry** | Is this flag boolean and backed by a default-true value, env var, or config file? | If YES -> ship **`--<flag>` / `--no-<flag>`** pair. If it's a config-backed list -> ship **`--clear-<flag>` / `--no-<flag>`** so a single invocation can reset config defaults. If it's a one-shot override (`--force`, `--dry-run`) -> do NOT invent `--no-force`. |
| **3. Shortcuts (Command & Flag)** | Does this command or flag have high enough daily frequency to earn a shortcut? | **Commands:** add documented alias (`ls` -> `list`) ONLY for top-frequency commands; never alias destructive ops (`purge`). **Flags:** long `kebab-case` first; spend scarce `-x` short flags only on frequent, non-destructive, CLI-wide consistent options. |
| **4. System Output & Volume** | What does the system produce, in what shape, and what happens when it returns 100 or 10,000 items? | Define default bounded TTY display (e.g., 20 rows), remaining-count hint on `stderr`, pagination (`--limit`/`--offset`/`--all`), narrow projection (`--fields`), and built-in atomic export (`-o/--output <path>`). |
| **5. Verbosity vs. Volume** | Are we cleanly separating *detail depth* from *item count*? | **NEVER** put "show all 100 items" behind `--verbose`! `-q`/`-v`/`-vv`/`--debug` controls diagnostic depth on `stderr`; `--limit`/`--all`/`-o` controls data volume on `stdout`/file. |
| **6. Safe vs. Unsafe Mutation** | Does this command modify files or code? Can fixes alter semantics? | Split read-only check (`--check`), preview (`--dry-run` / `--diff`), safe auto-fix (`--fix`), and semantics-changing opt-in (`--unsafe-fixes`). |
| **7. Independent Debuggability** | Can the core work be invoked/tested without bootstrapping the CLI or shelling out to another subcommand? | Implement logic as a pure Tier 1/Tier 2 Plumbing service taking an immutable DTO + `OperationContext`; Porcelain only wires parsing + presentation. |
| **8. Non-Interactive & Agent Path** | What happens if `stdin` is piped, `CI=true`, `--no-input` is set, or an AI agent runs it inside a PTY? | Guarantee flag parity for every prompt, `--json` pure `stdout`, structured JSON error on `stderr`, and zero `\r` spinner spam. |
| **9. Help & Next-Step UX** | Can a first-time user run it correctly from `--help` alone? | Lead `--help` with 2–3 copyable examples, show defaults/env vars/enums/destructive tags, stay under ~50 lines, and emit helpful next-step hints on TTY `stderr`. |

---

## 2. Conditional Rules by Command Archetype (`[Architecture Rec]`)

Apply rules **conditionally** based on command type (`M` = Mandatory, `R` = Recommended, `—` = Not Applicable):

| Capability / Rule | 1. Query / Search / List | 2. Local Batch Mutator | 3. Destructive / Purge | 4. Network / Remote API | 5. Subprocess / Hook Wrapper | 6. Meta (`--help`, `doctor`, `config`) |
|---|---|---|---|---|---|---|
| **Strict parsing + `--help` + Exit `2`** | `M` | `M` | `M` | `M` | `M` | `M` |
| **Strict `stdout` / `stderr` separation** | `M` | `M` | `M` | `M` | `M` | `M` |
| **Bounded default volume (`--limit`/`--all`)** | `M` | `R` (summary) | `R` (blast list) | `M` | `R` | `—` |
| **Built-in atomic `-o/--output` export** | `M` | `R` (report) | `—` | `M` | `R` | `R` (`doctor`) |
| **`--json` / `--ndjson` / `--plain`** | `M` | `M` (`--json`) | `M` (`--json`) | `M` | `M` (`--json`) | `M` (`--json`) |
| **`SIGPIPE` clean exit** | `M` | `R` | `—` | `R` | `R` | `M` (`--help`) |
| **`--dry-run` (guaranteed 0 mutations)** | `—` | `M` | `M` | `M` (if writes) | `R` | `—` |
| **Safe vs. Unsafe tiers (`--check`/`--fix`/`--unsafe-fixes`)** | `—` | `M` (linters/formatters) | `—` | `—` | `—` | `—` |
| **TTY + `/dev/tty` confirm & `--yes` guard** | `—` | `R` (overwrites) | `M` | `R` (remote writes) | `R` | `—` |
| **Atomic writes + TOCTOU confinement** | `M` (if `-o`) | `M` | `M` (boundary guard) | `M` (downloads) | `R` | `—` |
| **Workspace lock + stale-lock recovery** | `—` | `M` | `M` | `R` | `R` | `—` (must inspect locks!) |
| **Checkpoint / `--resume` + Exit `5` partial** | `—` | `M` | `R` | `M` | `R` | `—` |
| **Connect + read timeouts & backoff retry** | `—` | `—` | `—` | `M` | `M` (hook timeout) | `—` (offline!) |
| **`shell=False` + `--` + PGID/Job Object kill** | `—` | `R` | `—` | `—` | `M` | `—` |
| **`< 100 ms` startup & zero DB/plugin crash** | `R` | `—` | `—` | `—` | `—` | `M` |

---

## 3. System-Output Modeling Matrix (Keeping Users Engaged Without Breaking Pipes)

Think explicitly about **what the system produces**, **how it produces it**, and **how the user stays engaged**:

| Output Archetype | Example | Default TTY Presentation | Long-Run User Engagement (`stderr`) | Escape Hatches & Export |
|---|---|---|---|---|
| **Bounded Collection** | `docs search` (100 matches) | Top 20 rows in width-adapted table + footer `"Showing 20 of 100 — use --all or -o out.txt"` | Determinate scan counter if >200 ms | `--limit N`, `--offset K`, `--all`, `--fields`, `-o file.txt`, `--json`, `--ndjson`, `--plain` |
| **Single Resource Detail** | `mistakes show CLI-049` | Clean key-value header + wrapped prose sections | Instant (no spinner) | `--json`, `--plain`, `-o item.json` |
| **Diff / Plan Preview** | `docs refresh --dry-run` | Grouped `+create / ~update / -delete` counts + unified diff (color + `+`/`-` prefixes) | `"Planning 20 targets..."` | `--json` (machine plan manifest), `-o plan.diff` |
| **Batch Execution Summary** | `lint fix` / `docs refresh` | Compact progress bar during run -> final summary table (`succeeded/skipped/failed`) + artifact paths | `[14/20] Updating api.md (1.8s)` + heartbeat on slow steps | `--verbose` (per-file detail), `--json`, `-o report.json`, `--resume` |
| **Live Event Stream** | `sessions watch` / `logs tail` | Line-buffered color-coded events (auto-flushed!) | Connection/reconnect state notices | `--format ndjson`, `-o stream.ndjson`, clean `Ctrl+C` flush |
| **Binary / File Artifact** | `export bundle` | Never dump raw binary bytes to a TTY! Refuse unless `-o <path>` or `stdout` is piped | Byte/percentage progress bar | `-o archive.zip` (atomic write) or `> archive.zip` |

---

## 4. Reusable Project CLI Contract Template (Lock Once Per CLI)

Copy this table into your repository's `docs/cli-contract.md` and lock every **`T3`** preference explicitly before v1.0:

```markdown
# <APP> CLI Contract (v1)

| Concern | Locked Project Policy |
|---|---|
| Command Grammar (`T3`) | `<app> <noun> <verb>` (max depth 2); top-level aliases documented & SemVer-stable |
| Short `-v` Meaning (`T3`) | `-v`/`-vv`/`-vvv` = `--verbose`; `-V` = `--version` |
| Boolean Symmetry (`T2`) | Every default-true or config-backed bool has `--no-<flag>`; config lists have `--clear-<flag>` |
| Parser Strictness (`T1/T2`) | Exact match (`allow_abbrev=False`), strict unknown-flag/positional rejection (exit `2`), `--` & `-` supported |
| Help Contract (`T2`) | Every command has `<50`-line `--help` on `stdout` (exit `0`) with examples, defaults, envs, and exit codes |
| Stream Purity (`T1`) | `stdout` = primary data ONLY; `stderr` = progress, warnings, logs, prompts, errors |
| Output Volume (`T2/T3`) | Default TTY limit = `20`; always report total + `--limit`/`--offset`/`--all` + built-in atomic `-o/--output` |
| Machine Formats (`T2`) | `--format table\|plain\|json\|ndjson` (`--json` alias); versioned `schema_version`; ISO-8601 UTC & raw units |
| Color Policy (`T2`) | `--no-color`/`--color` > `NO_COLOR` (non-empty) > `FORCE_COLOR` > `TERM=dumb` > per-stream `isTTY` |
| Interactivity (`T1`) | Flag parity for all prompts; `--no-input` & `CI=true` fail fast (exit `2`); `/dev/tty` or `CONIN$` when stdin piped |
| Error & Exit Map (`T1/T2`) | 3-part human errors / JSON error envelope on `stderr`; exit codes `0..10` documented (never `126..165`) |
| Logging (`T2`) | Single centralized logger on `stderr` / `--log-file` (JSONL) with mandatory `SecretRedactor` |
| Safety & Recovery (`T1`) | `--dry-run` (0 mutations), `--check`/`--fix`/`--unsafe-fixes`, atomic writes in `target.parent`, `flock`, PGID kill |
| Security (`T1`) | Zero `argv` secrets, `shell=False` + `--`, TOCTOU confinement, `0600` secret files, minimal subprocess env |
| Config Precedence (`T2`) | CLI Flags > Env Vars > Project Config > User XDG Config > System > Defaults (`config show --effective`) |
| Support Matrix (`T3`) | Linux (Bash/Zsh), macOS (Zsh), Windows (PowerShell/CMD); tested via installed binary in CI |
```

---

## 5. Four-Priority Adoption Roadmap (For New CLIs or Legacy Hardening)

Do NOT attempt all 325 items simultaneously on an existing codebase. Execute in strict risk order:

1. **Priority 1 — Protect Correctness, Security & User Data (`T1` Blockers):**
   Strict argument validation, typed errors + accurate exit codes (zero empty catch blocks), atomic writes in `target.parent` + TOCTOU confinement, `shell=False` + `--` injection defense, secret ban in `argv` + central redaction, `--dry-run` + destructive confirmations, bounded `Ctrl+C` + process-group teardown, and concurrency locks.
2. **Priority 2 — Make the CLI Dependable Across Environments (`Core T2`):**
   Consistent command hierarchy + verb taxonomy, complete subcommand `--help` with examples, strict `stdout`/`stderr` separation, TTY/non-interactive/AI-agent PTY contracts, centralized config precedence + validation, network connect/read timeouts + transient-only retries, cross-platform compatibility, and subprocess/PTY E2E tests.
3. **Priority 3 — Elevate Ergonomics & Discoverability (`UX T2/T3`):**
   Bounded output volume (20-row rule) + built-in `-o` export + `--fields`, adaptive width & `NO_COLOR`/ASCII-fallback formatting, typo suggestions ("Did you mean?"), registry-generated shell completions + dynamic `__complete`, determinate progress + heartbeats, `doctor` + `config show --effective`, and package-manager-aware install/upgrade docs.
4. **Priority 4 — Sustain Long-Term Architecture & Velocity (`Maintainability`):**
   4-layer separation (`Adapter -> Porcelain -> Plumbing -> Presenter`), centralized `CommandRegistry` & shared global options, centralized logging architecture, isolated plugins & recursion-safe hooks, registry-generated reference docs + executable doc tests, SemVer deprecation policy, and the 9 CI Quality Gates.
