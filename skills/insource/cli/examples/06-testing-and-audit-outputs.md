# Examples 06 — Entry-Point Testing Matrix & Golden `/cli` Audit Report

Before-and-after contrast pairs for `references/14-audit-gates-and-verification.md`. *Stack note: snippets are illustrative — Python is the worked example; the same contracts in TypeScript, Go, Rust and C# live in `references/12-stack-playbooks.md` and `examples/07-polyglot-same-contract.md`.*

---

## Example 6.1 — Internal-Function-Only Test vs. Real Entry-Point & Hostile Matrix Tests
**Rules:** `CLI-241`, `CLI-244`, `CLI-245`, `CLI-248`, `CLI-260`, `CLI-262`, `CLI-264` (`T1`/`T2`)

### ❌ BEFORE (Avoid — Calls Internal Python Function, Touches Real `$HOME`, Ignores Exit/Streams)
```python
# BUG 1 (CLI-241/260): Tests Python function directly -> misses broken console_script entry point,
#                      argparse allow_abbrev bug, Rich stdout pollution, and BrokenPipeError!
# BUG 2 (CLI-262): Reads developer's real ~/.config/mycli/config.toml!
def test_search():
    results = search_docs("auth")
    assert len(results) > 0
```

### ✅ AFTER (Preferred — Subprocess Entry-Point Harness with Isolated `HOME` & Stream Assertions)
```python
import json, os, subprocess
from pathlib import Path
import pytest

@pytest.fixture
def run_mycli(tmp_path: Path):
    def _run(args: list[str], *, env_extra: dict[str, str] | None = None, stdin_text: str | None = None):
        # CLI-262: Complete isolation from developer's real HOME & XDG directories!
        env = {
            "PATH": os.environ["PATH"],
            "HOME": str(tmp_path / "home"),
            "XDG_CONFIG_HOME": str(tmp_path / "xdg_config"),
            "XDG_CACHE_HOME": str(tmp_path / "xdg_cache"),
            "XDG_STATE_HOME": str(tmp_path / "xdg_state"),
        }
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            ["mycli", *args],  # Invokes the ACTUAL installed executable!
            input=stdin_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=15,
            check=False,
        )
    return _run

def test_json_stream_purity_and_no_color(run_mycli, sample_project):
    res = run_mycli(
        ["docs", "search", "auth", "--json", "--cwd", str(sample_project)],
        env_extra={"NO_COLOR": "1"},
    )
    assert res.returncode == 0
    assert "\x1b[" not in res.stdout and "\x1b[" not in res.stderr
    # CLI-245: Assert stdout parses strictly as JSON, independent of stderr diagnostics!
    payload = json.loads(res.stdout)
    assert payload["schema_version"] == "1"
    assert isinstance(payload["results"], list)

def test_non_interactive_destructive_fails_fast(run_mycli, sample_project):
    res = run_mycli(
        ["sessions", "purge", "--no-input", "--cwd", str(sample_project)],
        stdin_text='["s1"]',
    )
    assert res.returncode == 2
    assert res.stdout == ""
    assert "--yes" in res.stderr
```

---

## Example 6.2 — Generic Code Review vs. Golden `/cli` Audit Finding (Output Calibration)
**Rules:** Mandatory 7-Field Audit Finding Format (`references/14-audit-gates-and-verification.md`)

### ❌ BEFORE (Avoid — Vague, Ungrounded, Unactionable Review)
> "Your CLI looks pretty good overall! You might want to add better error handling, improve your logging, make sure `--json` works cleanly, and consider adding more tests for edge cases."

### ✅ AFTER (Preferred — Evidence-Backed 7-Field `/cli` Audit Output)
```markdown
### [P0] [Tier T1] [Confirmed Defect] Progress Spinner & Rich Formatting Pollute `--json` on `stdout` (`CLI-050`, `CLI-051`)
1. **Location & Affected Command(s):** `mycli/cli/commands/docs.py:42-61` — `mycli docs search`
2. **What Currently Happens:** `cmd_search()` uses the default `Console()` (`stderr=False`) to render `"Scanning..."` and `rich.progress.track(...)` before calling `console.print_json(...)`.
3. **Why It Is Wrong:** Violates the Strict Dual-Channel Law (`T1`). Piping `mycli docs search "auth" --json > results.json` or invoking it from an AI agent writes spinner lines and ANSI codes into `stdout`, causing `json.loads()` / `jq` to fail immediately.
4. **Expected Behavior (POSIX & Windows):** `stdout` emits ONLY pure valid UTF-8 JSON (`{"schema_version":"1","count":...,"total":...,"truncated":...,"results":[...]}`); progress and status summaries write exclusively to `stderr` (with animations disabled when `!stderr.isTTY` or `CI=true`).
5. **Proposed Implementation:** Instantiate `err_console = Console(stderr=True)` for progress/status, bypass Rich completely on `--json` via `sys.stdout.write(json.dumps(envelope) + "\n")`, and add `-o/--output <path>` atomic export.
6. **Classification:** `P0` · `T1` · `Confirmed Defect`
7. **Verification Steps:** Run `mycli docs search "auth" --json` via `subprocess.run(..., capture_output=True)`; assert `returncode == 0`, `"\x1b[" not in stdout`, and `json.loads(stdout)["total"] >= 0`.
```
