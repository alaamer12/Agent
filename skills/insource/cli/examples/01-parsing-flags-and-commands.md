# Examples 01 — Parsing, Flag Symmetry, Command Architecture & Help UX

Before-and-after contrast pairs for `references/02-command-architecture-and-extensibility.md`, `references/03-parsing-arguments-and-flags.md`, and `references/04-help-discoverability-and-completions.md`. *Stack note: snippets are illustrative — Python is the worked example; the same contracts in TypeScript, Go, Rust and C# live in `references/12-stack-playbooks.md` and `examples/07-polyglot-same-contract.md`.*

---

## Example 1.1 — Strict Parsing, `--flag`/`--no-flag` Symmetry, Conflicts & `--`
**Rules:** `CLI-013`, `CLI-015`, `CLI-017`, `CLI-018`, `CLI-022`, `CLI-025`, `CLI-313` (`T1`/`T2`)
**Scenario:** A CLI parses flags for `docs search`, where config may enable caching or default excludes, users may pass filenames starting with `-`, and scripts depend on strict parsing.

### ❌ BEFORE (Avoid — Permissive, Asymmetric, Abbreviation-Prone)
```python
import argparse

def build_parser() -> argparse.ArgumentParser:
    # BUG 1 (CLI-015): allow_abbrev defaults to True -> '--verb' silently matches '--verbose'!
    parser = argparse.ArgumentParser(prog="mycli")
    parser.add_argument("query")
    # BUG 2 (CLI-018): No '--no-cache' opposite -> impossible to disable config-enabled cache for 1 run!
    parser.add_argument("--cache", action="store_true", default=True)
    # BUG 3 (CLI-017): '--quiet' and '--verbose' accepted together with undefined precedence!
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("-q", "--quiet", action="store_true")
    # BUG 4 (CLI-025): Negative or zero limit silently accepted!
    parser.add_argument("--limit", type=int, default=20)
    # BUG 5 (CLI-013): parse_known_args swallows typos like '--formta json' silently!
    return parser

args, _unknown = build_parser().parse_known_args()
```

**Why It Breaks:**
- Running `mycli --verb hello` works today by accident, then breaks every script the day you add `--verify`.
- Running `mycli --limt 50 hello` silently ignores the typo and returns 20 items instead of failing with exit `2`.
- Running `mycli --limit -10 hello` produces broken negative slicing.
- A user whose `.mycli/config.toml` sets `cache = true` has zero way to bypass cache on a single run.

### ✅ AFTER (Preferred — Strict Parser, Symmetric Toggles, Bounds & Resettable Lists)
```python
import argparse
from dataclasses import dataclass

def positive_int(raw: str) -> int:
    try:
        val = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected integer >= 1, got '{raw}'.") from exc
    if val < 1:
        raise argparse.ArgumentTypeError(f"Value must be >= 1, got {val}.")
    return val

def non_empty_str(raw: str) -> str:
    if not raw.strip():
        raise argparse.ArgumentTypeError("Value cannot be empty or whitespace-only.")
    return raw

def build_search_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mycli docs search",
        allow_abbrev=False,  # CLI-015: Ban accidental prefix abbreviations!
    )
    parser.add_argument("query", type=non_empty_str, help="Search query (use '--' before queries starting with '-')")

    # CLI-018: Symmetric --cache / --no-cache (default=None so ConfigLoader knows CLI didn't override!)
    parser.add_argument("--cache", action=argparse.BooleanOptionalAction, default=None,
                        help="Enable/disable local index cache [default: true] [env: MYCLI_CACHE]")

    # CLI-313: Config-populated list + explicit single-run reset switch
    parser.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                        help="Exclude matching paths (repeatable)")
    parser.add_argument("--clear-exclude", action="store_true",
                        help="Ignore exclude patterns inherited from config files")

    # CLI-017: Hard mutual exclusion between conflicting verbosity flags
    verb_group = parser.add_mutually_exclusive_group()
    verb_group.add_argument("-v", "--verbose", action="count", default=0, help="Increase diagnostics (-vv for debug)")
    verb_group.add_argument("-q", "--quiet", action="store_true", help="Suppress non-error status messages")

    # CLI-025: Validated positive integer bound + mutual exclusion with --all
    vol_group = parser.add_mutually_exclusive_group()
    vol_group.add_argument("--limit", type=positive_int, default=20, help="Max items shown on TTY [default: 20]")
    vol_group.add_argument("-a", "--all", action="store_true", help="Return all matches without pagination cap")
    return parser

# Strict parse: rejects unknown flags & extra positionals with exit code 2
args = build_search_parser().parse_args()
```

**Runtime Proof:**
```text
$ mycli docs search --verb "auth"
stderr: error: unrecognized arguments: --verb (Did you mean: --verbose?)
exit:   2

$ mycli docs search --quiet --verbose "auth"
stderr: error: argument -v/--verbose: not allowed with argument -q/--quiet
exit:   2

$ mycli docs search -- -leading-dash-pattern
stdout: <searches literally for '-leading-dash-pattern'>
exit:   0
```

**Verification Assertion:**
```python
def test_parser_strictness(run_cli):
    res = run_cli(["docs", "search", "--verb", "auth"])
    assert res.returncode == 2
    assert res.stdout == ""
    assert "--verb" in res.stderr

    res_dash = run_cli(["docs", "search", "--", "-flag-like-query", "--json"])
    assert res_dash.returncode == 0
```

---

## Example 1.2 — Monolithic Self-Shell-Out vs. Git-Style Plumbing & Porcelain
**Rules:** `CLI-006`, `CLI-227`, `CLI-239`, `CLI-291` (`T2`)
**Scenario:** A high-level `mycli ship` workflow needs to validate docs, refresh indexes, and run lint checks while staying independently debuggable, cancellable, and unit-testable.

### ❌ BEFORE (Avoid — Coupled Monolith Shelling Out to Its Own Binary)
```python
import subprocess, sys

def cmd_ship(args):
    # BUG 1 (CLI-291): Shells out to its own CLI binary -> breaks debugging, dry-run, & Ctrl+C!
    subprocess.run(["mycli", "docs", "validate"], check=True)
    subprocess.run(["mycli", "docs", "refresh"], check=True)
    # BUG 2 (CLI-227): Parsing, business logic, and stdout printing tangled in one function!
    res = subprocess.run(["mycli", "lint", "check"], capture_output=True, text=True)
    print("Lint output:", res.stdout)
    if res.returncode != 0:
        sys.exit(1)  # BUG 3 (CLI-088): Destroys original domain exit code (4)!
```

**Why It Breaks:**
- You cannot set a breakpoint or unit-test `ship` without spawning 3 real Python interpreter subprocesses.
- Passing `--dry-run`, `--json`, or `--cwd /other/repo` to `ship` fails to propagate cleanly.
- Pressing `Ctrl+C` leaves child subprocesses racing against parent cleanup.

### ✅ AFTER (Preferred — Pure Tier 1/2 Plumbing Services + Thin Tier 3 Porcelain)
```python
# application/workflows/ship.py — Pure Tier 2 UseCase (ZERO argparse/Click/Rich imports!)
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class ShipInput:
    project_root: Path
    dry_run: bool = False
    fix_safe: bool = False

@dataclass(frozen=True)
class ShipReport:
    docs_valid: bool
    refreshed_count: int
    lint_errors: int

def run_ship_workflow(inp: ShipInput, ctx, *, docs_svc, lint_svc) -> ShipReport:
    # Composes Tier 1 Plumbing primitives in-process with shared OperationContext!
    validation = docs_svc.validate(inp.project_root, ctx)
    if not validation.ok:
        raise ValidationCliError(validation.issues)

    ctx.check_cancelled()
    refresh = docs_svc.refresh(inp.project_root, dry_run=inp.dry_run, ctx=ctx)

    ctx.check_cancelled()
    lint = lint_svc.check(inp.project_root, fix_safe=inp.fix_safe, dry_run=inp.dry_run, ctx=ctx)
    return ShipReport(docs_valid=True, refreshed_count=refresh.updated, lint_errors=lint.error_count)

# cli/commands/ship.py — Thin Tier 3 Porcelain Adapter (parses -> calls UseCase -> renders)
def handle_ship(parsed, ctx, presenter) -> int:
    report = run_ship_workflow(
        ShipInput(project_root=ctx.project_root, dry_run=parsed.dry_run, fix_safe=parsed.fix),
        ctx,
        docs_svc=ctx.services.docs,
        lint_svc=ctx.services.lint,
    )
    presenter.render_ship_report(report)  # Routes pure JSON/table to stdout, status to stderr
    return 4 if report.lint_errors > 0 else 0
```

**Verification Assertion:**
```python
def test_ship_plumbing_without_cli(tmp_path):
    # Pure unit test: runs in <2 ms with zero subprocesses or TTY setup
    report = run_ship_workflow(
        ShipInput(project_root=tmp_path, dry_run=True),
        ctx=FakeContext(),
        docs_svc=FakeDocsService(updated=3),
        lint_svc=FakeLintService(error_count=0),
    )
    assert report == ShipReport(docs_valid=True, refreshed_count=3, lint_errors=0)
```

---

## Example 1.3 — Cryptic Error Dump vs. Scannable `--help` & Typo Recovery
**Rules:** `CLI-010`, `CLI-035`, `CLI-039`, `CLI-044`, `CLI-294`, `CLI-305` (`T2`)

### ❌ BEFORE (Avoid — Wall of Raw Usage on `stderr`, Missing Examples & Typo Help)
```text
$ mycli docs refrsh
stderr: usage: mycli docs [-h] {refresh,validate,search} ...
        mycli docs: error: argument command: invalid choice: 'refrsh'
exit:   2

$ mycli docs refresh --help > help.txt
# BUG: Prints nothing to help.txt because help went to stderr, OR leaks ANSI '\x1b[1;36m' into help.txt!
```

### ✅ AFTER (Preferred — Clean `stdout` Help Under 50 Lines + Helpful `stderr` Recovery)
```text
$ mycli docs refrsh
stderr: Error [E_USAGE]: Unknown subcommand 'refrsh' under 'mycli docs'.
        Did you mean: mycli docs refresh

        Examples:
          mycli docs refresh --dry-run
          mycli docs refresh docs/api --json

        Run 'mycli docs --help' to list all subcommands.
exit:   2

$ mycli docs refresh --help > help.txt
stdout (help.txt): <clean <50-line help with 0 ANSI escapes, EXAMPLES first, defaults, env vars, exit codes>
stderr:            <empty>
exit:              0
```
