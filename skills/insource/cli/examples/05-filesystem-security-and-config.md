# Examples 05 — Filesystem Confinement, Secrets, Subprocess Safety & Config

Before-and-after contrast pairs for `references/09-filesystem-paths-and-security.md` and `references/10-configuration-diagnostics-and-state.md`. *Stack note: snippets are illustrative — Python is the worked example; the same contracts in TypeScript, Go, Rust and C# live in `references/12-stack-playbooks.md` and `examples/07-polyglot-same-contract.md`.*

---

## Example 5.1 — Vulnerable String-Prefix Path Check vs. TOCTOU-Safe Confinement & Atomic Writes
**Rules:** `CLI-118`, `CLI-121`, `CLI-122`, `CLI-125`, `CLI-129`, `CLI-141`, `CLI-297`, `CLI-298` (`T1`)

### ❌ BEFORE (Avoid — Symlink TOCTOU Race, `/tmp` `EXDEV` Crash, Unclosed Windows Rename)
```python
import os, tempfile
from pathlib import Path

def read_workspace_file(root: Path, rel: str) -> str:
    # BUG 1 (CLI-121/122): Symlink inside root can be swapped between resolve() and open()!
    # BUG 2 (CLI-297): Doesn't reject Windows reserved device names (CON, NUL, COM1)!
    target = (root / rel).resolve()
    if not str(target).startswith(str(root.resolve())):
        raise ValueError("Outside root")
    return target.read_text()  # BUG 3 (CLI-191): Relies on machine locale encoding!

def bad_atomic_write(target: Path, data: str):
    # BUG 4 (CLI-129): Temp file created in /tmp -> os.replace() crashes with EXDEV across mount points!
    # BUG 5 (CLI-298): Renaming while file handle is still open crashes on Windows!
    with tempfile.NamedTemporaryFile("w", delete=False) as tf:
        tf.write(data)
        os.replace(tf.name, target)
```

### ✅ AFTER (Preferred — Descriptor-Pinned Confinement + Go `os.Root` + Cross-Platform Atomic Write)
```go
// Go 1.24+: Kernel-enforced TOCTOU-safe confinement (blocks ../, escaping symlinks, & Windows NUL/COM1)
func ReadConfined(projectDir, untrustedRel string) ([]byte, error) {
    root, err := os.OpenRoot(projectDir)
    if err != nil {
        return nil, err
    }
    defer root.Close()
    return root.ReadFile(untrustedRel)
}
```

```python
# Python: Atomic write in target.parent + preserve mode + fsync + close BEFORE replace + cleanup
import os, stat, tempfile
from pathlib import Path

WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}

def validate_rel_segments(rel_path: str) -> list[str]:
    if "\x00" in rel_path or Path(rel_path).is_absolute():
        raise PermissionCliError("Absolute or NUL-containing paths are forbidden.")
    parts = [p for p in Path(rel_path).parts if p not in ("", ".")]
    for p in parts:
        if p == ".." or p.split(".")[0].upper() in WINDOWS_RESERVED:
            raise PermissionCliError(f"Unsafe path segment rejected: '{p}'.")
    return parts

def atomic_write_text(target: Path, content: str, *, private: bool = False) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    existing_mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else None
    tmp_path: Path | None = None
    try:
        # Created inside target.parent -> same filesystem (never EXDEV!)
        fd, raw = tempfile.mkstemp(dir=target.parent, prefix=".tmp-")
        tmp_path = Path(raw)
        if os.name == "posix":
            os.fchmod(fd, 0o600 if private else (existing_mode if existing_mode is not None else 0o644))
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        # File handle is CLOSED here before os.replace -> safe on Windows AND POSIX!
        os.replace(tmp_path, target)
        tmp_path = None
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
```

---

## Example 5.2 — `argv` Secrets & `shell=True` vs. `--token-stdin`, `shell=False` + `--` & Minimal Env
**Rules:** `CLI-131`, `CLI-134`, `CLI-137`, `CLI-138`, `CLI-139`, `CLI-300`, `CLI-308` (`T1`)

### ❌ BEFORE (Avoid — Secret in `ps aux`/History, Shell Injection, Argument Injection, Env Leak)
```python
import os, subprocess

# BUG 1 (CLI-131): '--token' in argv is visible to every user via `ps aux` & saved in ~/.zsh_history!
# BUG 2 (CLI-138/139): shell=True + f-string -> arbitrary command injection if ref is "; rm -rf ~"!
# BUG 3 (CLI-137): Inherits full os.environ (AWS_SECRET_ACCESS_KEY, GITHUB_TOKEN) into untrusted plugin!
def run_git_diff(user_ref: str, api_token: str):
    Path("~/.mycli_token").expanduser().write_text(api_token)  # BUG 4 (CLI-300): World-readable!
    subprocess.run(f"git diff {user_ref}", shell=True, check=True)
```

### ✅ AFTER (Preferred — `--token-stdin`, `0o600` Creation, `shell=False` + `--` & Allowlisted Env)
```python
import os, subprocess, sys
from pathlib import Path

def save_token_from_stdin(cred_path: Path) -> None:
    token = sys.stdin.read().strip()
    if not token:
        raise UsageCliError("Empty token received on stdin.")
    # CLI-300: Atomic 0o600 creation (zero world-readable window!)
    atomic_write_text(cred_path, token + "\n", private=True)

def run_git_diff_safe(user_ref: str, *, cwd: Path) -> str:
    # CLI-137: Pass ONLY explicit allowlisted env vars to child processes
    safe_env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "SYSTEMROOT") if k in os.environ}
    # CLI-139 + CLI-308: Argument array + shell=False + '--' stops user_ref='-output=...' flag injection!
    proc = subprocess.run(
        ["git", "diff", "--", user_ref],
        cwd=cwd,
        env=safe_env,
        shell=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )
    if proc.returncode != 0:
        raise SubprocessCliError("git diff", proc.returncode, proc.stderr.strip())
    return proc.stdout
```

---

## Example 5.3 — Scattered Ad-Hoc Config & Noisy Logs vs. Provenance Config & Centralized Logging
**Rules:** `CLI-150`–`CLI-154`, `CLI-164`, `CLI-231`, `CLI-293`, `CLI-315` (`T1`/`T2`)

### ❌ BEFORE (Avoid — Unknown Source, Unvalidated Relative XDG, Chatty 3rd-Party Logs)
```python
import logging, os
# BUG 1 (CLI-293): Accepts relative XDG_CONFIG_HOME="bad/rel" violating XDG v0.8 spec!
cfg_dir = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser()
# BUG 2 (CLI-315): root logger DEBUG floods terminal with urllib3/httpx connection-pool noise!
logging.basicConfig(level=logging.DEBUG)
```

### ✅ AFTER (Preferred — XDG Absolute Check, Provenance Tracking & Silenced 3rd-Party Loggers)
```python
import logging, os
from pathlib import Path

def resolve_xdg_dir(env_key: str, default_rel: str) -> Path:
    raw = os.environ.get(env_key, "")
    # XDG v0.8 spec (CLI-293): MUST be absolute; ignore relative values!
    if raw and Path(raw).is_absolute():
        return Path(raw)
    return Path.home() / default_rel

def configure_logging(verbosity: int, *, quiet: bool, debug: bool) -> None:
    level = logging.ERROR if quiet else (logging.DEBUG if (debug or verbosity >= 2) else (logging.INFO if verbosity == 1 else logging.WARNING))
    handler = logging.StreamHandler(sys.stderr)  # ALWAYS stderr!
    handler.addFilter(SecretRedactingFilter())   # Mandatory redaction on every log line!
    logging.basicConfig(level=level, handlers=[handler], force=True)

    # CLI-315: Silence noisy third-party libraries at -v; unlock only at -vvv / --debug
    dep_level = logging.DEBUG if (debug or verbosity >= 3) else logging.WARNING
    for noisy in ("urllib3", "httpx", "httpcore", "asyncio"):
        logging.getLogger(noisy).setLevel(dep_level)
```
