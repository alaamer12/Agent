# 03 — Argument & Flag Parsing Grammar, Symmetry & Global Options

> **Worked Before/After Examples:** See `examples/01-parsing-flags-and-commands.md` for concrete avoid-vs-prefer implementations, runtime proofs, and test assertions.

Covers **`CLI-013`–`CLI-033`** and the **Global Options Contract**.

Weak argument parsing creates silent corruption: an unvalidated typo gets swallowed, a future flag retroactively breaks scripts that relied on accidental abbreviations, or a filename starting with `-` is executed as an option.

---

## 1. Strict Parsing Invariants (`CLI-013`–`CLI-033`)

| Rule / Failure Mode | Mandatory Contract | Common Pitfall / Trap |
|---|---|---|
| **Unknown Flags & Extra Positionals (`CLI-013`, `CLI-014`)** | Reject any unrecognized flag or unexpected positional argument immediately with exit code **`2`**, naming the offending token and suggesting the closest valid flag. | Enabling `parse_known_args()` by default without forwarding pass-through args after `--`. |
| **No Accidental Abbreviations (`CLI-015`, `CLI-033`)** | Require **exact** flag and command names unless an explicit alias is registered in the command registry. | **Python Trap:** `argparse.ArgumentParser()` enables `allow_abbrev=True` by default, so `--verb` silently matches `--verbose` until a future `--verify` breaks user scripts! **ALWAYS set `allow_abbrev=False`.** |
| **Option Placement (`CLI-020`)** | Support global flags both before AND after the subcommand where the parser permits (`tool --json docs list` and `tool docs list --json`), OR document a single strict rule consistently across every command. | Supporting `--verbose` only before the subcommand so `tool docs refresh --verbose` fails mysteriously. |
| **End-of-Options `--` (`CLI-022`, `CLI-116`)** | Everything after `--` MUST be treated strictly as positional arguments, never flags (e.g., `tool delete -- -weird-file.txt`). | Custom hand-rolled `argv` loops that scan `arg.startswith("-")` without stopping at `--`. |
| **Standard Stream `-` (`CLI-023`)** | For file-accepting inputs/outputs where streaming makes sense, treat `-` as `stdin` (input) or `stdout` (output), while `-- -` refers to a literal file named `-`. | Rejecting `-` with `"File not found: -"` on text/JSON processing commands. |
| **Negative Numbers (`CLI-030`)** | Numeric flags (`--offset -5`, `--delta=-10`) must parse negative values cleanly without mistaking `-5` for `-5` short flag. | Naive parsers rejecting `--offset -5` unless written `--offset=-5`. |
| **Repeated Flags (`CLI-016`, `CLI-031`)** | Explicitly declare per-flag policy: **(a) Accumulate** (`-I dir1 -I dir2`, `--tag a --tag b`), **(b) Count** (`-vvv`), **(c) Last-wins** (explicitly documented, e.g., `--color=never --color=always`), or **(d) Error** (single-value flags like `--output a --output b` reject duplicates!). Never leave undefined. | Silently overwriting `--output a.txt --output b.txt` or splitting CSV blindly on commas when values can contain commas. |
| **Mutually Exclusive Flags (`CLI-017`)** | Declare hard conflicts in the parser (`--quiet` vs `--verbose`, `--json` vs `--plain`, `--all` vs `--limit` if ambiguous) and emit a clear conflict error (exit `2`). | Silently ignoring `--quiet` when `--verbose` is also passed. |
| **Value Validation (`CLI-025`, `CLI-026`, `CLI-027`)** | Validate numeric min/max bounds (`--limit >= 1`, `--timeout > 0`), closed enum sets (`--format table\|plain\|json\|ndjson`), and reject empty/whitespace-only strings where non-empty input is required. Never silently truncate or mutate user input unless documented. | Accepting `--limit -5`, `--timeout 0`, or `--name "   "`. |
| **Positional Limit (`CLI-021`)** | Use at most **1–2** obvious positional arguments (e.g., `<source> <dest>` or `<query>`). Convert 3+ inputs into named `--flags` so invocations stay self-documenting. | `tool deploy prod us-east true false 30` — impossible to read or audit. |
| **Visible Defaults (`CLI-032`)** | Every option with a default MUST document it in `--help` and reflect effective values in `config show --effective`. | Hidden defaults buried deep inside service code. |

---

## 2. Boolean Flag Symmetry: When to Add `--no-*` (and When NOT To) (`CLI-018`, `CLI-019`)

Users and scripts frequently need to override a **default-on behavior** OR override a **config file / environment variable** on a single invocation without editing config files.

### The Symmetry Decision Rule (`[Architecture Rec]`)

| Flag Category | Needs `--no-*` Opposite? | Examples | Rationale |
|---|---|---|---|
| **Boolean backed by Config / Env / Default-True** | **YES (Mandatory)** | `--color` / `--no-color`, `--pager` / `--no-pager`, `--cache` / `--no-cache`, `--verify-ssl` / `--no-verify-ssl`, `--hooks` / `--no-hooks`, `--input` / `--no-input` | If user's config sets `cache = true` (or `color = true`), the user MUST have `--no-cache` to disable it for one run (and vice versa, `--cache` to re-enable if config disabled it). |
| **One-Shot Action / Safety Override Modifiers** | **NO (Do NOT invent fake opposites)** | `--dry-run`, `--force`, `--yes`, `--version`, `--help` | `--no-force` or `--no-version` adds noise without value. Safety overrides should never be permanently set in config files anyway! |
| **Tri-State / Mode Flags** | **Use explicit enum, not ambiguous bare optional values** | `--color=auto\|always\|never`, `--pager=auto\|always\|never` (with `--no-color` as ergonomic alias for `--color=never`) | Bare optional-value flags (`--color` sometimes taking a next token as value!) create ambiguous parsing when followed by a positional arg (`CLI-019`). |

**Boolean String Parsing (for Config/Env):** Accept canonical explicit values (`true`/`false`, `1`/`0`, `yes`/`no` case-insensitive) and **reject** unrecognized strings (`"maybe"`, `"ture"`) with a validation error instead of silently treating non-empty strings as `True`!

---

## 3. Short Flag Budget & Sacred Reservations (`CLI-024`, `CLI-028`, `CLI-029`)

Short flags (`-x`) are a **scarce 52-letter namespace** (26 lowercase + 26 uppercase). Spend them intentionally:

1. **Long Form First:** Every flag MUST have a clear `kebab-case` long form (`--dry-run`, `--output`, `--max-depth`). Short forms are strictly optional ergonomics for high-frequency flags.
2. **Never Assign Short Flags to Destructive or Rare Options:** Destructive overrides like `--delete-all`, `--purge`, or `--skip-verification` MUST require the explicit long form to prevent fat-finger disasters.
3. **Consistency Across Entire Tree (`CLI-028`, `CLI-029`):** A short or long flag MUST keep the exact same meaning across every subcommand. Never use `-f` for `--force` in one subcommand and `--file` in another unless explicitly separated and documented (better: reserve `-f` globally for ONE meaning!).
4. **Standardized Short-Flag Reservations (`[Pattern]` — `clig.dev` / GNU / POSIX):**

| Short | Canonical Long Form | Notes & Conflict Warning |
|---|---|---|
| `-h` | `--help` | **Sacred.** Never reuse for `--host` or `--human`. |
| `-V` / `-v` | `--version` / `--verbose` | **Pick ONE policy CLI-wide (`T3`)!** Recommended: `-V` = `--version`, `-v` = `--verbose` (repeatable `-vv`, `-vvv`). NEVER use `-v` for version on root and verbose on subcommands! |
| `-q` | `--quiet` | Suppress non-essential diagnostic output. |
| `-o` | `--output` | Write primary output to file path (atomic write). |
| `-f` | `--force` (or `--file` / `--format`) | Lock ONE meaning across the entire CLI. Avoid ambiguity by using `--format` without `-f` if `-f` means `--force`. |
| `-n` | `--dry-run` (or `--limit`) | Classic Unix (`make -n`, `rsync -n`). Lock one meaning. |
| `-y` | `--yes` | Non-interactive confirmation bypass. |
| `-c` | `--config` | Explicit config file path. |
| `-a` | `--all` | Include hidden items or disable default pagination limit. |
| `-d` | `--debug` (or `--dir`) | Lock one meaning globally. |

---

## 4. Canonical Global Options Contract

Define global options in **one shared module** (`cli/global_options`) and inherit them cleanly across commands (`CLI-229`). Document their exact conflict rules:

| Option | Env Equivalent | Scope | Conflict / Precedence Rules |
|---|---|---|---|
| `-h, --help` | — | Global | Short-circuits execution; prints to `stdout`; exits `0`. |
| `-V, --version` | — | Root (or global) | Short-circuits; prints `<app> <semver>` (plus `--json` metadata if requested); exits `0`. |
| `-v, --verbose` | `<APP>_VERBOSE` | Global | Repeatable (`-v` info, `-vv` debug, `-vvv` trace). **Conflicts with `-q/--quiet`** (exit `2`). |
| `-q, --quiet` | `<APP>_QUIET` | Global | Suppresses progress/info on `stderr` (errors still print!). **Conflicts with `-v/--verbose`**. |
| `--debug` | `<APP>_DEBUG` | Global | Enables structured diagnostic trace + full stack traces on `stderr` (secrets STILL redacted!). |
| `--json` / `--format <fmt>` | `<APP>_FORMAT` | Global / Data cmds | Valid values: `table\|plain\|json\|ndjson`. Forces pure machine output on `stdout`, disables banners/pagers. |
| `-o, --output <path>` | — | Data cmds | Atomically writes primary output to `<path>` (no ANSI codes); `-` means `stdout`. |
| `--color <mode>` / `--no-color` | `NO_COLOR`, `FORCE_COLOR` | Global | `auto\|always\|never`. CLI flag overrides env vars. |
| `--input` / `--no-input` | `CI`, `<APP>_NO_INPUT` | Global | `--no-input` forbids all prompts; fails fast with remediation flag if input missing. |
| `-c, --config <path>` | `<APP>_CONFIG` | Global | Overrides discovered project/user config; fails fast if explicit file does not exist! |
| `--cwd <dir>` / `-C <dir>` | — | Global (project CLIs) | Runs as if invoked from `<dir>` (like `git -C`), decoupling from launch directory (`CLI-112`, `CLI-283`). |
| `--dry-run` | — | Mutating cmds | Previews planned changes with zero mutations. |
| `-y, --yes` / `--force` | — | Mutating cmds | `--yes`: answer yes to confirmations (safe for scripts). `--force`: bypass explicit safety guard (narrowly scoped, documented per command — `CLI-099`). |

---

## 5. List-Flag Overrides & `stdin` (`-`) Edge Cases (`CLI-023`, `CLI-313`, `CLI-317`)

1. **Overriding Config-Populated Lists (`CLI-313`):** When a config file defines `exclude = ["vendor", "dist"]` and the CLI supports `--exclude <glob>`, decide and document whether CLI `--exclude` **appends** or **replaces** the config list — and ALWAYS provide a reset switch (`--clear-exclude` or `--no-default-excludes`) so users can override config lists on a single invocation.
2. **Never Read `stdin` (`-`) Twice (`CLI-317`):** If a command accepts multiple file inputs (`tool diff - -`), reject passing `-` more than once with a clear exit `2` usage error (a stream cannot be rewound without explicit buffering).
3. **Distinguish Empty `stdin` vs. Interactive Wait:** When a filter command expects piped input and `stdin.isTTY` is `True` with no file argument, do NOT silently hang waiting for `Ctrl+D`! Print a helpful hint on `stderr` (`"Reading from stdin... (pass a file path or pipe input; Ctrl+D to finish)"`) or fail fast with usage example depending on command archetype.
4. **Binary vs. Text `stdin`/`stdout`:** Open binary streams in raw byte mode (`sys.stdin.buffer` / `sys.stdout.buffer`) so UTF-8 decoding or Windows `CRLF` text translation never corrupts binary payloads.
