# 04 — Help Systems, Discoverability & Registry-Driven Completions

> **Worked Before/After Examples:** See `examples/01-parsing-flags-and-commands.md` for concrete avoid-vs-prefer implementations, runtime proofs, and test assertions.

Covers **`CLI-034`–`CLI-048`**, **`CLI-267`–`CLI-269`**, and **`CLI-280`**.

For both humans and AI agents, `--help` is the primary API documentation. Outdated, bloated, or unsearchable help forces users to guess flags — and causes AI agents to hallucinate nonexistent options.

---

## 1. The Help Contract (`CLI-034`–`CLI-045`)

### Stream & Exit-Code Routing Rule (`[Official Standard]` / `[Pattern]`)
- **Explicit help request** (`tool --help`, `tool -h`, `tool help <subcmd>`, `tool <subcmd> --help`):
  - Write to **`stdout`** (NEVER `stderr`, so `tool --help | less` and `tool --help | grep` work!).
  - Exit **`0`**.
  - Strip ANSI escape sequences automatically when `stdout` is redirected or `NO_COLOR` is set (`CLI-044`).
- **Missing required args or invalid invocation (`CLI-035`):**
  - Write concise error + **1–2 realistic copyable example commands** + `"Run 'tool <cmd> --help' for all options."` to **`stderr`** (do NOT dump a 200-line help wall!).
  - Exit **`2`**.

### Ideal Scannable Layout (`CLI-036`–`CLI-043`)
Keep default per-command `--help` concise (**target <= 50 lines** for optimal human scanning and AI-agent accuracy). Put exhaustive details behind `--help --all` or generated reference docs (`CLI-042`, `CLI-048`).

```text
viber docs refresh — Rebuild derived documentation indexes for the active project

USAGE
  viber docs refresh [PATH] [OPTIONS]

EXAMPLES
  viber docs refresh                          # Refresh all docs in current project
  viber docs refresh docs/api --dry-run       # Preview changes without writing files
  viber docs refresh --json -o report.json    # Write machine-readable summary to file

ARGUMENTS
  [PATH]              Optional subdirectory to refresh (default: project root)

OPTIONS
  -n, --dry-run       Preview planned updates without modifying any files
      --format <FMT>  Output format: table | plain | json | ndjson  [default: table] [env: VIBER_FORMAT]
  -o, --output <PATH> Write primary output to file atomically ('-' for stdout)
      --limit <N>     Max items shown in terminal view (>= 1)       [default: 20]
  -a, --all           Show all results without pagination limit
  -f, --force         Overwrite locally modified generated files (DESTRUCTIVE)
  -v, --verbose       Increase diagnostic verbosity (-vv for debug)
  -q, --quiet         Suppress non-error status messages
  -h, --help          Show this help message and exit

EXIT CODES
  0  Success   2  Invalid arguments   4  Validation/config error   5  Partial failure

SEE ALSO
  viber docs validate, viber docs search, viber doctor
```

### Mandatory Elements Checklist
- [ ] Every subcommand (not just root) has its own `--help` (`CLI-034`).
- [ ] Clearly distinguishes `<REQUIRED>` vs `[OPTIONAL]` arguments (`CLI-036`).
- [ ] Displays meaningful `[default: ...]` values (`CLI-037`).
- [ ] Lists supported `[env: ...]` overrides (`CLI-038`).
- [ ] Leads with 2–3 realistic, copy-pasteable examples (`CLI-039`).
- [ ] Explicitly marks destructive or state-mutating commands/flags (`(DESTRUCTIVE)`, `CLI-041`).
- [ ] Shows closed value domains for enums (`table | plain | json | ndjson`).
- [ ] Identifies deprecated flags/commands with `[DEPRECATED: use --new-flag instead]` (`CLI-046`).

---

## 2. Zero-Drift Documentation & Discoverability (`CLI-010`, `CLI-040`, `CLI-045`, `CLI-047`, `CLI-048`)

1. **Single Source of Truth (`CLI-045`):** Generate Markdown reference docs, man pages, and `--help-json` / `schema` output directly from the live `CommandRegistry` metadata — NEVER maintain parallel hand-written flag tables that drift over time.
2. **Executable Example Tests (`CLI-040`, `CLI-259`):** Extract every command under `EXAMPLES` in `--help` and Markdown docs during CI and execute them (in an isolated temp fixture or with `--dry-run`) so outdated examples fail the build.
3. **Typo Recovery ("Did you mean?") (`CLI-010`):** Compute Damerau-Levenshtein distance (threshold <= 2) against registered subcommands and flags when parsing fails:
   ```text
   Error: Unknown subcommand 'refrsh' under 'viber docs'.
   Did you mean: viber docs refresh
   ```
4. **Next-Step Affordances (`CLI-047`):** After onboarding, `init`, dry-runs, or partial failures, print 1–2 concrete suggested follow-up commands on `stderr` (only when human/interactive or in structured `next_steps` field).
5. **Full Command Index & Search (`CLI-010`, `CLI-048`):** For CLIs with >12 commands, provide `tool help --tree` or `tool commands` listing the full command hierarchy with one-line descriptions.

---

## 3. Registry-Generated Shell Completions (`CLI-222`, `CLI-267`–`CLI-269`, `CLI-280`)

Hand-written completion scripts go stale on the first release. Follow these four rules:

1. **Generate from the Live Registry (`CLI-267`, `CLI-268`):** Expose a built-in command (`tool completions bash|zsh|fish|powershell`) that emits completion scripts directly from the live `CommandRegistry` (including subcommands, flags, aliases, and static enum values).
2. **Dynamic Value Completion (`CLI-280`):** Support a hidden fast callback (`tool __complete <args...>`) that queries local state (project names, hook IDs, session IDs, config keys) in **< 50 ms** with zero network calls (or short local cache). Never hang the user's Tab key on an HTTP request!
3. **Upgrade Synchronization (`CLI-269`, `CLI-222`):** Package static completion files into Homebrew/deb/rpm/winget releases AND emit a note or auto-refresh mechanism when upgrading.
4. **Test Completions in CI:** Assert that invoking `tool __complete docs ` returns valid subcommands and never leaks stderr logs into completion candidates.
