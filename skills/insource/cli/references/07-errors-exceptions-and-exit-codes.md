# 07 — Errors, Exception Boundaries & Canonical Exit Codes

> **Worked Before/After Examples:** See `examples/03-interactivity-errors-and-agents.md` for concrete avoid-vs-prefer implementations, runtime proofs, and test assertions.

Covers **`CLI-078`–`CLI-092`**.

An exit code is the first contract a script or AI agent inspects; an error message is the first contract a human reads. Swallowing exceptions (`except: pass`), returning exit `0` after a failure, or dumping raw 40-line stack traces for a missing file destroys trust in both.

---

## 1. Typed Error Taxonomy & Actionable 3-Part Rendering (`CLI-078`–`CLI-083`, `CLI-089`–`CLI-092`)

Never let raw runtime exceptions escape to ordinary users for expected failure classes. Map every internal failure to a typed `CliError` hierarchy caught at the top-level CLI entry point:

| Error Class | Expected User Error? | Show Traceback? | Default Exit Code | Retryable? |
|---|---|---|---|---|
| `UsageError` (bad flag, conflict, missing arg) | Yes | Never (unless `--debug`) | `2` | `false` |
| `ConfigError` (bad TOML/JSON, unknown key, invalid type) | Yes | Only `--debug` | `4` | `false` |
| `NotFoundError` (missing file, project, or resource) | Yes | Only `--debug` | `3` | `false` |
| `PermissionError` (EACCES/EPERM, read-only dir) | Yes | Only `--debug` | `6` | `false` |
| `AuthError` (missing/expired/invalid credentials) | Yes | Only `--debug` | `7` | `false` |
| `NetworkTimeoutError` / `TransientServiceError` | Yes | Only `--debug` | `8` | `true` |
| `PartialFailureError` (e.g., 14/20 files succeeded, 6 failed) | Yes | Only `--debug` | `5` | Depends |
| `ConflictError` / `LockContentionError` | Yes | Only `--debug` | `9` | `true` |
| `InternalBugError` (unexpected unhandled crash) | **No (Bug)** | Write crash log + hint `--debug` | `1` | `false` |

### Human Error Format (Always Written to `stderr`)
Every user-facing error follows a scannable **3-part structure** naming the operation/context without exposing secrets (`CLI-079`, `CLI-082`, `CLI-090`, `CLI-091`):

```text
Error [E_PERMISSION]: Cannot write registry file '.viber/registry.json' during 'docs refresh'.

Reason:
  Operating system denied write permission (EACCES) on directory '.viber/'.

Suggested action:
  Fix directory permissions (chmod u+w .viber) or choose another path with '--output <path>'.
  Run with '--debug' for full diagnostic trace.
```

### Machine-Readable Error Envelope (Non-TTY / `--json`, Written to `stderr`)
When `--json` (or `--error-format=json`) is active, emit structured JSON on `stderr` so scripts and AI agents never have to regex-parse prose:
```json
{
  "error": {
    "code": "E_CONFIG_INVALID",
    "category": "config",
    "command": "viber docs refresh",
    "message": "Invalid value for 'docs.max_concurrency' in '.viber/config.toml' (line 14).",
    "detail": "Expected integer >= 1, got -2.",
    "remediation": "Set 'docs.max_concurrency' to a positive integer and run 'viber config validate'.",
    "retryable": false,
    "exit_code": 4
  }
}
```

### Multi-Error Grouping & Redaction Rules (`CLI-082`, `CLI-083`)
- **Group Repeated Errors:** When validating 500 files produces 80 errors, group by error category/file, print the first 10–20 with counts (`"...and 60 more errors; pass --all or -o errors.json"`), and never flood the terminal with 5,000 lines.
- **Mandatory Redaction:** Pass every error message, exception chain, and debug log through a central `SecretRedactor` before emission (stripping Bearer tokens, API keys, `user:pass@host` URLs, and env values matching `*_TOKEN`, `*_KEY`, `*_SECRET`, `*_PASSWORD`).
- **Distinguish OS Errors (`CLI-090`):** Explicitly separate `FileNotFoundError` (ENOENT), `PermissionError` (EACCES/EPERM), `IsADirectoryError` (EISDIR), `ENOSPC` (disk full), and `EROFS` (read-only filesystem).

---

## 2. Canonical Exit Code Map (`CLI-084`–`CLI-088`)

Document the complete exit code table in `--help` and treat exit codes as a **versioned SemVer contract** (`[Official Standard]` / `[Pattern]`):

| Exit Code | Meaning | Contract Notes |
|---|---|---|
| **`0`** | Success | Operation completed with zero fatal failures. |
| **`1`** | General / Unhandled Runtime Error | Catch-all for unexpected bugs or unclassified failures. |
| **`2`** | CLI Usage / Argument / Flag Parse Error | Invalid flags, missing required args, mutually exclusive conflict, missing `--yes` in non-interactive mode. |
| **`3`** | Target / Resource Not Found | Missing input file, missing project root, unknown resource ID. |
| **`4`** | Configuration / Schema / Validation Error | Invalid config file, schema mismatch, lint/validation check failed. |
| **`5`** | Partial Success / Partial Failure (`CLI-087`) | Multi-item batch completed some items and failed others; exact breakdown reported in output summary. |
| **`6`** | Permission / Filesystem Boundary Error | EACCES, read-only target, symlink/path-traversal security rejection. |
| **`7`** | Authentication / Authorization Error | Missing/expired token, HTTP 401/403. |
| **`8`** | Network / Timeout / Transient External Failure | Connection timeout, DNS failure, HTTP 5xx (safe for caller backoff retry). |
| **`9`** | Concurrency / Lock / Conflict Error | Another instance holds the lock, optimistic concurrency version conflict. |
| **`10`** | *(Optional)* Dry-Run Pending Changes / Check Diff | Useful when CI distinguishes "no changes needed (`0`)" vs "changes would occur (`10`)"; document explicitly! |
| **`126`–`127`** | **DO NOT USE** (POSIX Shell Reserved) | `126` = command not executable; `127` = command not found. |
| **`128 + N`** | **POSIX Signal Termination** | `130` = `SIGINT` (`Ctrl+C`), `141` = `SIGPIPE`, `143` = `SIGTERM`. Never assign custom app errors in `126–165`! |

### Warnings, Partial Failures & Child Processes (`CLI-084`, `CLI-087`, `CLI-088`)
1. **Warnings vs. Failures (`CLI-084`):** By default, warnings print to `stderr` and do NOT fail the command (exit `0`). Offer `--strict` / `--warnings-as-errors` when CI needs warnings to fail with exit `4`.
2. **Never Lie on Partial Success (`CLI-087`):** If 18/20 documents succeeded and 2 failed, NEVER exit `0`! Return exit `5` (partial failure) and print an explicit summary (`succeeded: 18, failed: 2, skipped: 0`) with the exact failed items.
3. **Child Process Exit Propagation (`CLI-088`):** When running a child tool (linter, compiler, hook), NEVER discard `proc.returncode`. Either propagate the child's exit code directly (passthrough wrappers) or translate it into a documented domain error naming the child executable, its exit code, and relevant `stderr` tail.
4. **Zero Empty Exception Handlers:** Static lint + code review MUST ban `except Exception: pass` / empty `catch {}`. Every caught exception must either be recovered explicitly with logging or re-raised as a typed `CliError`.
