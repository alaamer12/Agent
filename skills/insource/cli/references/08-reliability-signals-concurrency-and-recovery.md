# 08 — Reliability, Signals, Batch Transactions, Concurrency & Recovery

> **Worked Before/After Examples:** See `examples/04-reliability-signals-and-safe-fixes.md` for concrete avoid-vs-prefer implementations, runtime proofs, and test assertions.

Covers **`CLI-093`–`CLI-110`**, **`CLI-200`–`CLI-210`**, **`CLI-276`**, and **`CLI-285`–`CLI-286`**.

A CLI that modifies files, spawns subprocesses, or calls remote APIs WILL be interrupted mid-flight by `Ctrl+C`, Wi-Fi drops, CI timeouts, or a second concurrent terminal running the exact same command. Reliability requires explicit state machines, not hopeful `try/except` wrappers.

---

## 1. Formal State Machine 1: Process & Signal Lifecycle (`CLI-105`, `CLI-106`, `CLI-180`, `CLI-189`)

Separate **Intent** (shutdown requested by user/OS) from **Actual Runtime State** (cleanup executing, child processes terminating, terminal restoring):

```text
                             start command
                                   │
                                   ▼
                              [ RUNNING ]
              (OperationContext.cancel_token = active)
              (Child processes spawned in isolated PGID / Job Object)
                                   │
                    1st SIGINT / SIGTERM / timeout
                    (set cancel_token, print "Cancelling... press Ctrl+C again to force")
                                   │
                                   ▼
                        [ GRACEFUL_SHUTDOWN ]
                 - Stop scheduling new batch items
                 - Wait up to CLEANUP_DEADLINE (e.g., 3–5s) for active atomic op
                 - Send SIGTERM to child process group (PGID) / Job Object
                 - Flush checkpoint journal & release lockfile
                 - Restore terminal state (\x1b[?25h, \x1b[0m, termios)
                     │                           │
        cleanup finishes < deadline     2nd SIGINT OR deadline expires
                     │                           │
                     ▼                           ▼
            [ CLEAN_CANCELLED ]           [ FORCE_ABORT ]
            - Release locks               - Send SIGKILL to child PGID
            - Exit 130 (SIGINT)           - Restore cursor/termios synchronously
              or 143 (SIGTERM)            - Exit 130 immediately (never hang!)
```

### Signal & Subprocess Cleanup Contracts
1. **Bounded Cleanup (`CLI-106`):** Cleanup after `Ctrl+C` MUST have a strict wall-clock ceiling (e.g., 3–5 seconds). A second `Ctrl+C` bypasses graceful wait and force-exits immediately so users are never trapped by a hung cleanup handler.
2. **Process-Group Isolation (`CLI-105`, `CLI-206`):** On POSIX, spawn subprocesses with `start_new_session=True` (or `setpgid`) and kill `-pgid` (`os.killpg`) on cancellation/timeout so grandchildren cannot survive as orphans. On Windows, attach children to a **Job Object** configured with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`.
3. **Zero Pipe Deadlocks (`CLI-205`):** NEVER call `proc.wait()` when `stdout=PIPE` or `stderr=PIPE` without concurrently draining both pipes! OS pipe buffers are tiny (~64 KiB on Linux, ~4 KiB on Windows); a verbose child fills the pipe and deadlocks permanently. Always use `communicate(timeout=...)` or dedicated async/thread stream readers.

---

## 2. Formal State Machine 2: Multi-File Batch & Resumable Recovery (`CLI-094`–`CLI-101`, `CLI-109`–`CLI-110`, `CLI-286`)

Consider `mycli docs refresh` updating 20 documents and failing on document 14:

```text
[ PLANNED ] ──(build manifest of 20 targets; emit --dry-run diff if requested)──>
[ VALIDATED ] ──(pre-check paths, permissions, schemas, & disk space BEFORE 1st write!)──>
[ STAGING ] ──(generate temp files in each target's parent dir; verify content)──>
[ COMMITTING ] ──(per-item cancellation boundary + atomic os.replace + update journal)──>
      ├── all 20 succeeded ──> [ COMPLETED ] (exit 0; remove/archive journal; print summary)
      └── failure / Ctrl+C on #14 ──> [ PARTIAL_RECOVERY ] (exit 5 or 130)
                                      - Items 1–13: atomically intact & recorded in journal
                                      - Item 14: temp file unlinked; original UNCORRUPTED!
                                      - Items 15–20: untouched & marked 'pending'
                                      - Next run: 'mycli docs refresh --resume' or safe idempotent retry
```

### Mandatory Mutating-Operation Guardrails
- **Strict `--dry-run` Invariant (`CLI-096`, `CLI-097`):** `--dry-run` MUST execute `PLANNED` and `VALIDATED` phases ONLY — zero file writes, zero directory creation, zero remote mutations, zero lockfiles left behind. Print the exact planned diff/manifest.
- **Scoped `--force` Policy (`CLI-099`):** Never make `--force` a sloppy "ignore all errors" switch. Document the exact single safety guard `--force` bypasses per command (e.g., overwriting locally modified generated files). `--force` MUST NEVER disable security boundaries like symlink confinement or checksum verification unless via an explicit scary flag (`--allow-unverified`).
- **Idempotency (`CLI-094`):** Re-running a failed command against the same inputs MUST converge cleanly to the desired state without duplicating entries, appending duplicate blocks, or double-charging remote actions (use deterministic content checks or `Idempotency-Key` headers).
- **Inspectable State & Summary (`CLI-101`, `CLI-110`, `CLI-276`, `CLI-279`):** Always print a final structured summary (`created`, `updated`, `unchanged`, `failed`, `output_paths`) and expose a `status` / `inspect` command for long-running or resumable operations.

---

## 3. Concurrency, Locks & Stale-Lock Recovery (`CLI-102`–`CLI-104`, `CLI-108`, `CLI-204`)

When two terminals or parallel CI jobs invoke the same mutating CLI simultaneously:

1. **Atomic Lock Acquisition (`CLI-102`):** NEVER write `if not lock.exists(): lock.write_text(...)` (classic TOCTOU race!). Use OS advisory/mandatory locks (`fcntl.flock` on POSIX, `msvcrt.locking`/`LockFileEx` on Windows) OR atomic exclusive file creation (`os.open(path, O_CREAT | O_EXCL | O_WRONLY, 0o600)`).
2. **Rich Lock Metadata & Stale-Lock Recovery (`CLI-103`):** Write JSON metadata inside the lockfile: `{ "pid": 4821, "hostname": "devbox", "started_at": "2026-12-18T16:30:00Z", "command": "mycli docs refresh" }`.
   - When lock contention occurs, report WHO holds the lock (`PID 4821 on devbox, started 12s ago`) and fail fast (or wait up to `--lock-timeout 30s`) with exit code `9`.
   - With `flock`/`LockFileEx`, the OS kernel automatically releases the lock even on `SIGKILL` crash! For PID-file locks (e.g., across network filesystems), validate `(same hostname AND PID dead/reused start-time)` before offering safe recovery or `tool unlock --stale` — NEVER blindly delete an active lock!
3. **Explicit Destination Conflict Policy (`CLI-104`):** When concurrent runs target the same output file, either lock the output workspace, use unique run IDs, or fail cleanly rather than interleaving writes.
4. **Bounded Concurrency & Serialized Output (`CLI-108`, `CLI-204`):** Cap worker pools (`--concurrency`, default `min(8, cpu_count)` or configurable) to avoid file-descriptor exhaustion (`EMFILE`) or API bans. Route all worker logs/progress through **one synchronized presenter thread/channel** so parallel tasks never emit garbled interleaved lines.

---

## 4. Network Resilience, Timeouts & Background Processes (`CLI-093`, `CLI-095`, `CLI-107`, `CLI-200`–`CLI-210`, `CLI-282`, `CLI-285`)

- **Mandatory Timeouts (`CLI-093`, `CLI-200`):** Every HTTP/socket/subprocess call MUST set explicit **connect timeout** (e.g., `5–10s`) AND **read/overall timeout** (e.g., `30–60s`), configurable via `--timeout`.
- **Smart Retry Policy (`CLI-107`, `CLI-207`):** Retry ONLY transient failures (connection reset, timeout, HTTP `429`, `502`, `503`, `504`) with **exponential backoff + jitter** (`1s, 2s, 4s` + random jitter, honoring `Retry-After` header) and a strict retry cap (`max_retries=3`). **NEVER retry permanent 4xx errors** (`400`, `401`, `403`, `404`, `422`)!
- **Explicit Network Transparency & Offline Mode (`CLI-208`, `CLI-282`):** Clearly separate local-only commands from network-calling commands. Never silently phone home (telemetry/update checks) without clear user control (`--offline` / opt-out).
- **Accurate Progress & Heartbeats (`CLI-201`–`CLI-203`):** Show real counts/stages (`[14/20] Writing api.md`). NEVER jump to `100%` before finalization/verification/`fsync` completes (`CLI-202`). During long opaque waits (>2s), display active stage text + elapsed timer so the tool never looks frozen.
- **Background Process Accountability (`CLI-285`):** If a CLI spawns detached daemons/workers, persist their PID/log path in XDG state dir and provide explicit `status`, `logs`, and `stop` subcommands.

---

## 5. Safe vs. Unsafe Fix Mutation Tiers & Monotonic Clocks (`CLI-311`, `CLI-320`)

### Safe vs. Unsafe Auto-Fix Contract (Linters, Formatters, Refactorers, Doc Fixers)
Never lump harmless formatting fixes together with semantics-altering rewrites under one blunt `--fix` switch (`CLI-311`):

| Mode / Flag | Behavior | Exit Code Contract |
|---|---|---|
| `--check` *(default for linters)* | Read-only inspection; writes **0** files. | `0` if clean; `4` (validation failure) if issues found. |
| `--fix --dry-run` / `--diff` | Computes fixes in memory and prints unified diff; writes **0** files. | `0` if no changes; `10` (or `4`, documented) if diff exists. |
| `--fix` | Applies **safe, semantics-preserving** fixes ONLY (e.g., whitespace, unused import with no side effect, deterministic index rebuild). Reports remaining unsafe fixes as actionable suggestions without applying them. | `0` if all issues resolved; `4` if unfixable/unsafe issues remain. |
| `--fix --unsafe-fixes` | Explicit opt-in to also apply fixes that may alter runtime semantics, strip comments, or change public behavior. Always paired with `--dry-run` preview recommendation in `--help`. | `0` if resolved; `5` on partial failure. |

### Monotonic Clock Rule (`CLI-320`)
Always measure elapsed durations, retry deadlines, lock waits, and cleanup ceilings using a **monotonic clock** (`time.monotonic()`, `Instant::now()`, `performance.now()`, `Stopwatch.GetTimestamp()`), NEVER wall-clock time (`time.time()`, `Date.now()`) which can jump forward or backward during NTP sync, laptop sleep, or DST transitions!
