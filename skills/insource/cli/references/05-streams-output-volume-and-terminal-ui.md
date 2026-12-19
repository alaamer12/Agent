# 05 — Streams, Output Volume Control, Built-In Export & Terminal UI

> **Worked Before/After Examples:** See `examples/02-streams-volume-and-export.md` for concrete avoid-vs-prefer implementations, runtime proofs, and test assertions.

Covers **`CLI-049`–`CLI-066`**, **`CLI-166`–`CLI-180`**, and the **Output Volume / Anti-Pipe-Workaround Contract**.

The #1 way CLIs sabotage both humans and scripts is mixing presentation noise with data, or dumping 1,000 raw records to a 30-row terminal with no built-in way to paginate or export cleanly.

---

## 1. The Strict Dual-Channel Law (`CLI-049`–`CLI-053`)

| Stream | Strictly Permitted Content | Strictly Forbidden Content |
|---|---|---|
| **`stdout` (FD 1)** | Primary requested data (records, tables, `--json`, `--ndjson`, `--plain`, generated file content when `-o -`, explicit `--help` and `--version`). | Spinners, progress bars, `"Searching..."`, warnings, debug logs, update nags, interactive prompts, tracebacks, or Rich boxes inside `--json`. |
| **`stderr` (FD 2)** | Progress bars & spinners (TTY only!), status summaries (`"Found 100 files (showing 20)"`), warnings, `--verbose`/`--debug` logs, actionable errors, interactive prompts. | Primary structured data requested by the caller. |

**Concrete Proof Test:**
```bash
# results.json MUST parse cleanly with jq/json.load — zero spinner bytes, zero ANSI codes!
viber docs search "typing" --json > results.json
```
- `stdout` receives ONLY: `{"schema_version": "1", "count": 20, "total": 100, "truncated": true, "results": [...]}`
- `stderr` receives: `Searching documentation...` / `Found 100 matches (showing 20; pass --all or -o results.json).`

---

## 2. Output Volume Control & Built-In Export (`CLI-059`, `CLI-065`, `CLI-199`)

### The "100 Files" Problem (User Perspective vs. System Perspective)
Suppose a search/list command matches **100 files** (or 10,000 rows).
- **Bad Pattern A:** Dumping all 100–10,000 rows unconditionally floods the human terminal and blows up an AI agent's context window.
- **Bad Pattern B:** Forcing the user to run `tool search foo > out.txt` as a workaround breaks whenever a progress bar or ANSI escape leaks into `stdout`, and leaves half-written files if interrupted.

### Mandatory Volume & Export Contract (`[Architecture Rec]`)

| Context | Default Behavior | User / Agent Controls |
|---|---|---|
| **Interactive Human TTY** | Display **first `N` items** (default `20` or `25`, configurable via `--limit`) sorted meaningfully, plus a clear summary footer on `stderr`: `"Showing 20 of 100 matches. Pass --all, --limit 50, --offset 20, or -o matches.txt."` | `--limit <N>`, `--offset <K>` / `--cursor <tok>`, `--all` (disable cap), `--fields a,b,c` (narrow columns), `-o <file>` (export ALL matches cleanly!). |
| **Explicit Export `-o/--output <path>`** | Exports the **complete matched result set** (or explicitly `--limit`ed set if user passed `--limit`) directly to `<path>` via **atomic write** with **zero ANSI escape sequences**, while rendering progress bar + final `"Wrote 100 records to matches.txt"` on `stderr`. | `-o matches.txt` (plain/table), `-o matches.json --json`, `-o -` (write to `stdout`). Respect overwrite policy (`CLI-117`) if file exists. |
| **Piped / Non-TTY (`!stdout.isTTY`)** | Disable decorative box borders, colors, spinners, and interactive pagers. Emit clean line-oriented `--plain` or explicit `--json`/`--ndjson`. When truncated, ALWAYS include `"total"` and `"truncated": true` in JSON (or default to `--all` on streaming `--ndjson`). | `--json`, `--ndjson` (streaming, O(1) memory for 100k+ items!), `--plain`, `--limit`, `--all`. |
| **Empty Result Set (`CLI-062`)** | Never print blank silence on TTY! Print `"No matching files found for query 'xyz'."` on `stderr` (TTY) and valid empty structure `{"results": [], "count": 0, "total": 0}` on `stdout` (`--json`), exiting **`0`** (unless command is a grep-like predicate whose contract specifies exit `1` for no match). | Clear distinction between `"0 matches"` (success) and `"search failed"` (error). |

---

## 3. Machine-Readable Formats as Versioned Contracts (`CLI-051`, `CLI-064`, `CLI-066`)

1. **JSON (`--json` / `--format json`):**
   - Strictly valid UTF-8 JSON on `stdout`, zero surrounding banners or Rich formatting.
   - Include `"schema_version"` for forward compatibility. Adding optional fields is non-breaking; renaming/removing fields requires a major version bump.
   - Use **ISO-8601 UTC timestamps** (`2026-12-18T16:30:00Z`), raw numeric units (`size_bytes: 4096`, NEVER `"4.0 KB"`), and consistent `null` vs `[]` semantics (`CLI-066`).
2. **NDJSON (`--format ndjson`):** One valid JSON object per newline (`\n`). Mandatory for streaming large datasets (>10,000 records) or real-time events without buffering everything in RAM (`CLI-198`).
3. **Plain (`--plain` / `--format plain`):** Tab-separated or newline-delimited raw values with zero box-drawing characters, zero padding spaces, and zero ANSI codes — ideal for `awk`, `cut`, `xargs`, and screen readers (`CLI-176`, `CLI-179`).

---

## 4. Color, Styling & Capability Precedence (`CLI-053`–`CLI-055`, `CLI-166`–`CLI-179`)

Evaluate color/styling decisions in **one centralized `TerminalCapabilities` resolver** per stream (`stdout` and `stderr` independently — `stdout` can be piped while `stderr` is still a TTY!):

| Priority (Highest -> Lowest) | Check | Result |
|---|---|---|
| **1** | Explicit CLI flag: `--no-color` / `--color=never` / `--plain` | **Disable color** (`--plain` also disables bold/underline/Unicode boxes) |
| **2** | Explicit CLI flag: `--color=always` | **Enable color** (even when piped, e.g., `tool --color=always \| less -R`) |
| **3** | `NO_COLOR` env var is present and **non-empty** (note: `NO_COLOR=""` counts as unset per `no-color.org`!) | **Disable color** |
| **4** | `FORCE_COLOR` (or legacy `CLICOLOR_FORCE`) is present and non-empty | **Enable color** |
| **5** | `TERM == "dumb"` (or unset on Unix) | **Disable color & animations** |
| **6** | Target stream `isatty()` is `true` | **Enable color**; otherwise **Disable color** |

*(Note: Document explicitly that `NO_COLOR` beats `FORCE_COLOR` per Python/Astral convention, OR vice versa if aligning with Node.js — never leave it accidental!)*

### Terminal UI, Accessibility & Encoding Hygiene (`CLI-166`–`CLI-180`)
- **Never Convey Meaning by Color Alone (`CLI-167`):** Always pair colors with text labels or ASCII-safe symbols (`[OK]`, `[WARN]`, `[ERR]` or `✓`/`!` with ASCII fallback) so color-blind users, `NO_COLOR` users, and screen readers get 100% of the signal.
- **Unicode & Encoding Fallbacks (`CLI-166`, `CLI-177`):** Detect stream encoding (`sys.stdout.encoding`). If not UTF-8 (e.g., legacy Windows CP1252), gracefully degrade box-drawing/icons (`✓ -> [OK]`, `─ -> -`, `… -> ...`) instead of crashing with `UnicodeEncodeError`!
- **Adaptive Width & Narrow Terminals (`CLI-060`, `CLI-168`–`CLI-170`):** Query real terminal columns (`shutil.get_terminal_size(fallback=(80, 24))` / `COLUMNS` env override). Never hardcode 120-column fixed tables; wrap descriptions, middle-truncate deep paths (`src/.../handler.py`), and fall back to stacked key-value cards below ~70 columns.
- **Selective Emphasis (`CLI-174`, `CLI-175`):** Use a single 4-level visual vocabulary across the whole CLI (Muted metadata, Default body, Accent/Highlight, Semantic Status: Info/Success/Warn/Error).
- **Pager Discipline (`CLI-061`):** Invoke `$PAGER` (default `less -FRX` on Unix) ONLY when `stdout.isTTY`, output exceeds terminal height, NOT in `CI`, NOT in `--json`/`--plain`, and user didn't pass `--no-pager`. Never open a pager in CI or redirected output!
- **Terminal State Restoration (`CLI-180`):** Any command that hides the cursor, switches to alternate screen, or enables raw mode MUST register guaranteed cleanup (`try/finally` + signal handler):
  - Show cursor: `\x1b[?25h`
  - Reset SGR attributes: `\x1b[0m`
  - Exit alternate screen (if entered): `\x1b[?1049l`
  - Restore saved `termios` attributes (POSIX) / Console Mode (Windows).

---

## 5. Broken Pipe (`SIGPIPE` / `EPIPE`) Handling (`CLI-063`)

When a user runs `tool list --all | head -n 5`, `head` closes the read end after 5 lines. Linux pipes buffer 64 KiB, so small outputs succeed while large outputs trigger `SIGPIPE` / `EPIPE`:
- **Python:** Python ignores `SIGPIPE` by default and raises `BrokenPipeError` (printing a noisy traceback and exiting `120`). Catch `BrokenPipeError` at the top-level CLI boundary, redirect `sys.stdout` to `os.devnull` (suppressing interpreter shutdown flush error!), and exit cleanly without printing anything. *(Do NOT globally set `signal.SIG_DFL` if your CLI also talks to network sockets!)*
- **Node.js / TypeScript:** Attach `process.stdout.on("error", (err) => { if (err.code === "EPIPE") process.exit(0); throw err; });`.
- **Go / Rust:** Go terminates quietly on `SIGPIPE` for `stdout`/`stderr`; in Rust, handle `io::ErrorKind::BrokenPipe` gracefully at print boundaries instead of panicking on `println!`.

---

## 6. Verbosity vs. Volume Separation, TUI Boundaries & Output Determinism (`CLI-312`, `CLI-318`, `CLI-319`, `CLI-321`)

1. **Never Conflate Verbosity with Volume (`CLI-312`):**
   - **Data Volume (`stdout` / `-o`):** Controlled strictly by `--limit`, `--offset`/`--cursor`, `--all`, `--fields`, and `-o/--output`.
   - **Diagnostic Detail (`stderr`):** Controlled strictly by `--quiet`, `-v`/`-vv`/`-vvv`, and `--debug`.
   - *Anti-pattern:* Making `--verbose` dump all 100 items instead of 20 (breaks scripts and conflates logs with data!).
2. **CLI vs. Full-Screen TUI Boundary (`CLI-318`):**
   - Only enter an alternate-screen TUI (`Bubble Tea`, `Textual`, `Ink`, `Ratatui`) when **all** are true: `stdin.isTTY`, `stdout.isTTY`, NOT `CI`, NOT `TERM=dumb`, and user did NOT pass `--no-tui`/`--no-input`/`--json`/`--plain`.
   - Every TUI-capable command MUST provide a non-TUI CLI mode (`--no-tui` / flags / `--json`) so scripts, CI, and AI agents can perform the exact same task.
3. **Deterministic Output & Locale/Timezone Safety (`CLI-319`, `CLI-321`):**
   - **Deterministic Ordering:** Always sort maps, keys, directory walks, and paginated rows with an explicit deterministic tie-breaker before rendering or exporting so diffs and snapshot tests never flake.
   - **Locale-Independent Formatting:** Never let system locale (`LC_NUMERIC`) turn JSON/CSV numbers into `1,5` instead of `1.5`. Emit ISO-8601 UTC (`Z`) in machine output and logs; reserve local timezone formatting strictly for human TTY presentation.
   - **Reproducible Generated Artifacts:** Honor `SOURCE_DATE_EPOCH` (or omit volatile timestamps) when generating deterministic build/doc artifacts.
