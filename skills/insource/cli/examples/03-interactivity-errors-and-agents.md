# Examples 03 — Interactivity, Controlling Terminals, Errors & AI-Agent PTYs

Before-and-after contrast pairs for `references/06-interactivity-prompts-and-tty-contracts.md` and `references/07-errors-exceptions-and-exit-codes.md`. *Stack note: snippets are illustrative — Python is the worked example; the same contracts in TypeScript, Go, Rust and C# live in `references/12-stack-playbooks.md` and `examples/07-polyglot-same-contract.md`.*

---

## Example 3.1 — Piped `stdin` + Destructive Confirmation + Headless CI Guard
**Rules:** `CLI-067`, `CLI-068`, `CLI-070`, `CLI-072`, `CLI-074`, `CLI-292` (`T1`)
**Scenario:** `cat targets.json | mycli sessions purge` pipes target IDs on `stdin` and requires confirmation because purging is irreversible.

### ❌ BEFORE (Avoid — Corrupts Piped `stdin` or Hangs CI Forever)
```python
import json, sys

def cmd_purge():
    targets = json.load(sys.stdin)
    # BUG 1 (CLI-067/292): input() reads from stdin (which is ALREADY EOF/piped!) -> EOFError crash!
    # BUG 2 (CLI-068/070): No --yes or --no-input flag -> hangs or breaks in CI!
    # BUG 3 (CLI-074): Vague prompt doesn't explain blast radius!
    ans = input("Are you sure? [y/n]: ")
    if ans.lower() == "y":
        delete_sessions(targets)
```

### ✅ AFTER (Preferred — Controlling Terminal `/dev/tty` / `CONIN$` + Non-Interactive Fail-Fast)
```python
import os, sys

def confirm_destructive(
    message: str,
    *,
    yes_flag: bool,
    no_input: bool,
    operation: str,
) -> bool:
    if yes_flag:
        return True  # CLI-075: Explicit flag always bypasses prompt

    is_ci = bool(os.environ.get("CI"))
    is_dumb = os.environ.get("TERM") == "dumb"
    if no_input or is_ci or is_dumb:
        # CLI-070 / CLI-072: Never hang and never silently default destructive ops to Yes!
        raise UsageCliError(
            code="E_CONFIRM_REQUIRED",
            message=f"Refusing destructive operation '{operation}' without confirmation.",
            reason="Execution environment is non-interactive (--no-input, CI, or non-TTY).",
            remediation=f"Re-run with '--yes' (or '--dry-run' first to inspect blast radius).",
        )

    # CLI-292: If stdin was piped, read confirmation from controlling terminal, NEVER stdin!
    tty_path = "CONIN$" if os.name == "nt" else "/dev/tty"
    try:
        tty_in = sys.stdin if sys.stdin.isatty() else open(tty_path, "r", encoding="utf-8")
    except OSError as exc:
        raise UsageCliError(
            code="E_NO_TTY",
            message=f"Cannot prompt for confirmation during '{operation}'.",
            reason="No controlling terminal is attached.",
            remediation="Re-run with '--yes' to confirm non-interactively.",
        ) from exc

    should_close = tty_in is not sys.stdin
    try:
        sys.stderr.write(f"{message} [y/N]: ")  # Prompt text goes to stderr, default = No!
        sys.stderr.flush()
        reply = tty_in.readline()
        return reply.strip().lower() in {"y", "yes"}
    finally:
        if should_close:
            tty_in.close()
```

**Runtime Proof:**
```text
# In CI (no TTY, no --yes):
$ echo '["s1","s2"]' | CI=true mycli sessions purge
stderr: Error [E_CONFIRM_REQUIRED]: Refusing destructive operation 'mycli sessions purge' without confirmation.
        Reason: Execution environment is non-interactive (--no-input, CI, or non-TTY).
        Suggested action: Re-run with '--yes' (or '--dry-run' first to inspect blast radius).
exit:   2

# In CI with explicit --yes:
$ echo '["s1","s2"]' | CI=true mycli sessions purge --yes --json
stdout: {"schema_version":"1","purged":2,"ids":["s1","s2"]}
exit:   0
```

---

## Example 3.2 — Empty `except` & Raw Tracebacks vs. Typed Errors, Redaction & Exit Codes
**Rules:** `CLI-078`–`CLI-088`, `CLI-090`, `CLI-132`, `CLI-290` (`T1`/`T2`)

### ❌ BEFORE (Avoid — Swallowed Errors, Lying Exit `0`, Leaked Token, Raw Traceback)
```python
def sync_remote(url: str, token: str):
    try:
        resp = http_get(f"{url}?api_key={token}")
        Path(".mycli/registry.json").write_text(resp.text)
    except PermissionError:
        pass  # BUG 1 (CLI-085): Silent failure -> exits 0!
    except Exception as e:
        # BUG 2 (CLI-082): Prints raw URL containing api_key token!
        # BUG 3 (CLI-080/086): Raw traceback or arbitrary exit(1) with zero remediation!
        print(f"Error fetching {url}?api_key={token}: {e}")
        raise
```

### ✅ AFTER (Preferred — Typed `CliError`, Redactor, 3-Part Human / JSON Error Envelope)
```python
import json, re, sys
from dataclasses import dataclass

SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|token|password|secret)=([^&\s\"']+)"),
    re.compile(r"(?i)(Bearer\s+)([A-Za-z0-9._\-]+)"),
]

def redact_secrets(text: str) -> str:
    for pat in SECRET_PATTERNS:
        text = pat.sub(r"\1=[REDACTED]", text)
    return text

@dataclass
class CliError(Exception):
    code: str
    category: str
    message: str
    reason: str
    remediation: str
    exit_code: int
    retryable: bool = False

def render_error(err: CliError, *, command: str, as_json: bool) -> int:
    msg = redact_secrets(err.message)
    reason = redact_secrets(err.reason)
    remediation = redact_secrets(err.remediation)

    if as_json:
        # CLI-290: Structured JSON error on stderr so scripts & AI agents never regex-parse prose!
        payload = {
            "error": {
                "code": err.code,
                "category": err.category,
                "command": command,
                "message": msg,
                "detail": reason,
                "remediation": remediation,
                "retryable": err.retryable,
                "exit_code": err.exit_code,
            }
        }
        sys.stderr.write(json.dumps(payload) + "\n")
    else:
        sys.stderr.write(
            f"Error [{err.code}]: {msg}\n\n"
            f"Reason:\n  {reason}\n\n"
            f"Suggested action:\n  {remediation}\n"
        )
    return err.exit_code
```

**Runtime Proof (`PermissionError` on `.mycli/registry.json`):**
```text
# Human mode:
stderr: Error [E_PERMISSION]: Cannot write '.mycli/registry.json' during 'mycli docs sync'.
        Reason:
          Operating system denied write permission (EACCES) on '.mycli/'.
        Suggested action:
          Run 'chmod u+w .mycli' or specify an alternate path with '--output <path>'.
exit:   6

# --json mode:
stdout: <empty>
stderr: {"error":{"code":"E_PERMISSION","category":"permission","command":"mycli docs sync",...,"retryable":false,"exit_code":6}}
exit:   6
```

---

## Example 3.3 — Defeating the AI Coding Agent PTY Trap
**Rules:** `CLI-287`, `CLI-288`, `CLI-289`, `CLI-290`, `CLI-318` (`T1`/`T2`)
**Scenario:** An AI coding agent invokes `mycli mistakes list` inside a real pseudo-terminal (`isatty() == true`).

### ❌ BEFORE (Avoid — Trusts `isatty()` Blindly, Launches Blocking TUI & `\r` Spam)
```python
if sys.stdout.isatty():
    # BUG 1 (CLI-287/318): Launches interactive arrow-key TUI -> agent hangs waiting for keypress!
    launch_fullscreen_tui(load_all_325_mistakes())
```

### ✅ AFTER (Preferred — Explicit Non-TUI/Agent Detection + Bounded Structured Response)
```python
def should_launch_tui(args, env) -> bool:
    if args.no_tui or args.no_input or args.format in {"json", "ndjson", "plain"}:
        return False
    if env.get("CI") or env.get("TERM") == "dumb" or env.get("MYCLI_AGENT_MODE"):
        return False
    return sys.stdin.isatty() and sys.stdout.isatty()

# Non-TUI path emits bounded JSON (20 items) with explicit pagination metadata and 0 '\r' redraws:
# {"schema_version":"1","count":20,"total":325,"truncated":true,"next_cursor":"CLI-021","items":[...]}
```
