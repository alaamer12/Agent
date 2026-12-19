# Examples 04 — Reliability, Batch Recovery, Safe Fixes, Signals & Locks

Before-and-after contrast pairs for `references/08-reliability-signals-concurrency-and-recovery.md` and `references/11-portability-performance-and-distribution.md`. *Stack note: snippets are illustrative — Python is the worked example; the same contracts in TypeScript, Go, Rust and C# live in `references/12-stack-playbooks.md` and `examples/07-polyglot-same-contract.md`.*

---

## Example 4.1 — Multi-File Batch Mutation Failing at File 14/20 + True `--dry-run`
**Rules:** `CLI-087`, `CLI-094`, `CLI-096`, `CLI-097`, `CLI-100`, `CLI-101`, `CLI-109`, `CLI-286` (`T1`/`T2`)
**Scenario:** `mycli docs refresh` updates 20 documents and hits an error (or `Ctrl+C`) on file #14.

### ❌ BEFORE (Avoid — Half-Corrupted Files, Mutating Dry-Run, Lying Exit `0`)
```python
def refresh_all(files: list[Path], dry_run: bool) -> int:
    for f in files:
        content = render_doc(f)
        if dry_run:
            # BUG 1 (CLI-097): Still creates parent directories / touches lockfile during --dry-run!
            f.parent.mkdir(parents=True, exist_ok=True)
            print(f"Would update {f}")
            continue
        try:
            # BUG 2 (CLI-100): Direct write -> crash/disk-full leaves 0-byte corrupted file!
            f.write_text(content, encoding="utf-8")
        except OSError as e:
            print(f"Failed {f}: {e}")  # BUG 3 (CLI-087): Keeps going and exits 0!
    return 0
```

### ✅ AFTER (Preferred — Staged Atomic Commit, Resume Journal, Exit `5` & Zero-Mutation Dry-Run)
```python
import json
from pathlib import Path

def refresh_batch(
    targets: list[Path],
    *,
    dry_run: bool,
    journal_path: Path,
    completed_prior: set[str],
    ctx,
    atomic_write_text,
) -> tuple[dict, int]:
    # Phase 1: PLANNED + VALIDATED (zero mutations!)
    plan = []
    for target in targets:
        if str(target) in completed_prior:
            continue
        new_body = render_doc(target)
        old_body = target.read_text(encoding="utf-8") if target.exists() else None
        if old_body != new_body:
            plan.append((target, new_body))

    if dry_run:
        # CLI-097: Guaranteed ZERO filesystem mutations (no mkdir, no journal, no writes!)
        return {"mode": "dry-run", "planned": [str(p) for p, _ in plan], "updated": 0, "failed": []}, 0

    # Phase 2: COMMITTING (per-item cancellation boundary + atomic swap + checkpoint)
    done = set(completed_prior)
    failed: list[dict] = []
    for target, body in plan:
        if ctx.cancelled:
            break
        try:
            atomic_write_text(target, body)  # Temp in target.parent + fsync + close + os.replace
            done.add(str(target))
            atomic_write_text(journal_path, json.dumps({"completed": sorted(done)}))
        except OSError as exc:
            failed.append({"path": str(target), "error": exc.strerror or str(exc)})

    summary = {"updated": len(done) - len(completed_prior), "failed": failed, "cancelled": ctx.cancelled}
    if ctx.cancelled:
        return summary, 130
    if failed:
        return summary, 5  # CLI-087: Partial failure exit code (never 0!)
    journal_path.unlink(missing_ok=True)
    return summary, 0
```

**Verification Assertion:**
```python
def test_dry_run_mutates_zero_files(tmp_path, run_cli):
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    res = run_cli(["docs", "refresh", "--dry-run", "--cwd", str(tmp_path)])
    after = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert res.returncode == 0 and before == after
```

---

## Example 4.2 — Safe vs. Unsafe Auto-Fix (`--check` / `--fix` / `--unsafe-fixes`)
**Rules:** `CLI-311` (`T1`)

### ❌ BEFORE (Avoid — One Blunt `--fix` Silently Rewriting Runtime Semantics)
```text
$ mycli lint --fix
# Silently reformats whitespace AND deletes an unused variable that had a side effect!
```

### ✅ AFTER (Preferred — Explicit Safe/Unsafe Tiering + Preview Diff)
```text
$ mycli lint check                          # Read-only; writes 0 files; exits 4 if issues exist
$ mycli lint fix --diff                     # Computes safe fixes in memory, prints diff; writes 0 files
$ mycli lint fix                            # Applies ONLY semantics-preserving safe fixes
stderr: Applied 12 safe fixes. 2 unsafe fixes skipped (re-run with '--unsafe-fixes --diff' to inspect).
exit:   4

$ mycli lint fix --unsafe-fixes             # Explicit opt-in for semantics-changing rewrites
```

---

## Example 4.3 — Bounded `Ctrl+C` Teardown, Process-Group Kill & Pipe Deadlock Fix
**Rules:** `CLI-105`, `CLI-106`, `CLI-180`, `CLI-205`, `CLI-206`, `CLI-320` (`T1`)

### ❌ BEFORE (Avoid — Pipe Deadlock, Orphan Grandchildren, Broken Cursor, Wall-Clock Timeout)
```python
import subprocess, time

def run_hook(cmd: list[str], timeout_s: float):
    # BUG 1 (CLI-205): PIPE + wait() without draining deadlocks after 64 KiB of child output!
    # BUG 2 (CLI-105/206): No process group -> killing parent leaves grandchildren running!
    # BUG 3 (CLI-320): Wall-clock time.time() breaks on NTP/DST jumps!
    deadline = time.time() + timeout_s
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    proc.wait()  # Deadlocks!
```

### ✅ AFTER (Preferred — Process-Group Isolation, Concurrent Pipe Drain, Monotonic Clock & Cursor Restore)
```python
import os, signal, subprocess, sys, time

def run_hook_safe(cmd: list[str], *, timeout_s: float, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    started = time.monotonic()  # CLI-320: Monotonic clock ONLY!
    proc = subprocess.Popen(
        cmd,
        shell=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env=env,
        start_new_session=(os.name == "posix"),  # Isolate PGID so grandchildren die with parent
    )
    try:
        out, err = proc.communicate(timeout=timeout_s)  # Drains stdout & stderr concurrently -> 0 deadlock!
        return subprocess.CompletedProcess(cmd, proc.returncode, out, err)
    except (subprocess.TimeoutExpired, KeyboardInterrupt):
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.communicate(timeout=3.0)  # CLI-106: Bounded graceful cleanup
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.communicate()
        else:
            proc.terminate()
            proc.communicate(timeout=3.0)
        sys.stderr.write("\x1b[?25h\x1b[0m")  # CLI-180: Restore cursor & SGR attributes!
        raise
```

---

## Example 4.4 — TOCTOU Lockfile Race vs. OS Advisory Lock (`flock`) with Owner Metadata
**Rules:** `CLI-102`, `CLI-103`, `CLI-301`, `CLI-302` (`T1`)

### ❌ BEFORE (Avoid — Racy `exists()` Check & Blind Stale Deletion)
```python
# BUG 1 (CLI-301): Two simultaneous runs both see lock.exists() == False and corrupt workspace!
# BUG 2 (CLI-103): Crash leaves .lock forever, blocking every future run!
if lock_path.exists():
    raise RuntimeError("Locked!")
lock_path.write_text(str(os.getpid()))
```

### ✅ AFTER (Preferred — Kernel-Managed Advisory Lock + Owner Diagnostics)
```python
import contextlib, json, os, socket
from datetime import datetime, timezone
from pathlib import Path

@contextlib.contextmanager
def workspace_lock(lock_path: Path, command: str):
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        if os.name == "posix":
            import fcntl
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)  # Kernel releases automatically even on SIGKILL!
            except BlockingIOError as exc:
                owner = os.pread(fd, 4096, 0).decode("utf-8", errors="replace").strip()
                raise LockContentionCliError(
                    code="E_LOCKED",
                    message=f"Workspace lock held: {lock_path}",
                    reason=f"Another instance is active ({owner or 'unknown owner'}).",
                    remediation="Wait for the running process to finish or inspect it via 'mycli status'.",
                    exit_code=9,
                ) from exc
        meta = json.dumps({
            "pid": os.getpid(),
            "hostname": socket.gethostname(),
            "started_at": datetime.now(timezone.utc).isoformat(),
            "command": command,
        })
        os.ftruncate(fd, 0)
        os.pwrite(fd, meta.encode("utf-8"), 0)
        yield
    finally:
        os.close(fd)
```
