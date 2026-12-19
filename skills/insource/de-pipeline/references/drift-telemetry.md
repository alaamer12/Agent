# Isolated, Bounded Drift Telemetry

When an upstream source redesigns at `T+1`, tens of thousands of field parses can report `InferredDrift` or `Unrecoverable` in minutes. If drift logging writes synchronously inside parsers or shares the main operational log file, it will either stall ingestion or evict critical startup/crash diagnostics.

---

## Five Telemetry Non-Negotiables

1. **Dedicated Stream Isolated from Crash/App Logs:** Write drift telemetry to its own sink/path (e.g., `{logsRoot}/drift/{yyyy-MM-dd}/field-drift-001.jsonl`) — never interleave thousands of parse warnings into `app-crash.log` or `interaction.log`.
2. **Filter Before Enqueue (`Valid` & `Absent` Stay Quiet):** Only emit events where drift/fault telemetry adds value (`InferredDrift` and `Unrecoverable`). Healthy `Valid` and normal `Absent` parses carry zero logging overhead.
3. **Non-Blocking Bounded Queue (Backpressure-Safe):** Stream events through a bounded in-memory channel/ring buffer (`DropOldest` or `DropNewest` tracked via a monotonic `OverflowSuppressedCount` counter) so slow disk I/O never blocks worker pools or ingestion throughput.
4. **Per-File Size Rotation + Daily File Cap + Retention Purge:**
   - Example defaults (adjust to host constraints): `[5 MiB max per file]`, `[20 files/day cap]`, `[7-day directory retention purged safely without deleting active today's file]`.
   - When the daily cap is reached, stop writing additional files for that UTC day and increment an observable counter.
5. **Snippet Sanitization & Privacy:** Strip `\r`, `\n`, `\t`, and control characters, truncate to a safe bound (`[120 chars]`), and **never log auth cookies, bearer tokens, passwords, or full raw HTML bodies**.
