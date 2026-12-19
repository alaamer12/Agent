# 12 — Polyglot Stack Playbooks (Python, TypeScript/Bun, Go, Rust, C#)

Different ecosystems have vastly different startup latencies, binary distribution models, and parser footguns. Always inspect the existing repository (`pyproject.toml`, `package.json`, `go.mod`, `Cargo.toml`, `*.csproj`) BEFORE recommending or adding any dependency — prefer built-ins or already-installed libraries when they satisfy the contract.

---

## 1. Honest Cross-Stack Capability & Trade-Off Matrix

| Capability | Python (`argparse`/`click`/`typer`) | TypeScript (`Node.js` / `Bun`) | Go (`cobra`/`kong`) | Rust (`clap`) | C# / .NET (`System.CommandLine`) |
|---|---|---|---|---|---|
| **Cold `--help` Latency** | 40–150 ms (lazy imports required!) | Node: 60–150 ms; Bun: 15–35 ms | **5–15 ms** | **2–10 ms** | JIT: 60–120 ms; NativeAOT: **10–25 ms** |
| **Single-Binary Distribution** | Hard (needs `uv`/`pipx`/PyInstaller) | Good with `bun build --compile` | **Best-in-class** (zero runtime deps) | **Best-in-class** (zero runtime deps) | Strong with NativeAOT |
| **TOCTOU Path Confinement** | `os.open(..., O_NOFOLLOW, dir_fd=...)` | Custom/native addon (Node lacks `openat`) | **Built-in `os.Root` (Go 1.24+)** | **`cap-std::fs::Dir`** | Safe handle / Win32 APIs |
| **Default `SIGPIPE` Handling** | **TRAP:** raises `BrokenPipeError` (exit `120`) | **TRAP:** `EPIPE` error on `stdout.write` | Clean quiet termination | **TRAP:** `println!` panics on `BrokenPipe` | Throws `IOException` on broken pipe |
| **Default Parser Footgun** | `argparse` has `allow_abbrev=True`! | `yargs`/custom flags may coerce numbers/bools silently | Cobra flags can shadow parent flags if unnamed | `clap` defaults are very strict & safe | Requires explicit exit-code & error wiring |

---

## 2. Playbook 1: Python (`argparse` / `click` / `typer` + `rich`)

### Core Rules
- **Parser Strictness:** With `argparse`, ALWAYS pass `allow_abbrev=False`. With `click`/`typer`, disable unintended extra args (`ignore_unknown_options=False`) and declare explicit `--flag/--no-flag` pairs (`is_flag=True`, `BooleanOptionalAction`).
- **Dual Rich Consoles (`CLI-051`, `CLI-171`):** NEVER print diagnostics to the default `Console()` (which writes to `stdout`!). Always instantiate:
  ```python
  from rich.console import Console
  out_console = Console(stderr=False)  # Data only (NEVER used for --json!)
  err_console = Console(stderr=True)   # Progress, warnings, errors, logs
  ```
  For `--json`, bypass Rich completely (`sys.stdout.write(json.dumps(payload) + "\n")`).
- **Atomic Write + Permissions + Cross-FS Safety:**
  ```python
  import os, stat, tempfile
  from pathlib import Path

  def atomic_write_text(path: Path, content: str, *, private: bool = False) -> None:
      path.parent.mkdir(parents=True, exist_ok=True)
      existing_mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else None
      temp_path: Path | None = None
      try:
          fd, raw_name = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
          temp_path = Path(raw_name)
          if private and os.name == "posix":
              os.fchmod(fd, 0o600)
          elif existing_mode is not None and os.name == "posix":
              os.fchmod(fd, existing_mode)
          with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
              fh.write(content)
              fh.flush()
              os.fsync(fh.fileno())
          os.replace(temp_path, path)
          temp_path = None
      finally:
          if temp_path is not None:
              temp_path.unlink(missing_ok=True)
  ```
- **Clean `BrokenPipeError` + Signal Boundary:**
  ```python
  import os, sys

  def entrypoint() -> int:
      try:
          return run_cli(sys.argv[1:])
      except BrokenPipeError:
          devnull = os.open(os.devnull, os.O_WRONLY)
          os.dup2(devnull, sys.stdout.fileno())
          os.close(devnull)
          return 0  # Or 141 if strict POSIX signal status is required
      except KeyboardInterrupt:
          sys.stderr.write("\x1b[?25h\x1b[0m\nCancelled.\n")
          return 130
  ```
- **Safe Subprocess Execution:** ALWAYS `subprocess.run(["tool", "--", arg], shell=False, capture_output=True, text=True, encoding="utf-8", timeout=30, env=minimal_env, start_new_session=(os.name == "posix"))`. Never `Popen.wait()` with `PIPE` without `communicate()`.
- **Lazy Imports:** Keep `cli/app.py` free of heavy imports (`httpx`, `pydantic`, `rich.table`, `sqlalchemy`); import command handlers inside dispatch functions so `--help` stays `< 80 ms`.

---

## 3. Playbook 2: TypeScript / Node.js / Bun

- **Strict Parsing:** Use Node's built-in `util.parseArgs({ strict: true, allowNegative: true })`, `commander` (with `.showSuggestionAfterError()`), or `citty`. Reject unknown flags and extra positionals explicitly.
- **EPIPE & Signal Guard:**
  ```ts
  process.stdout.on("error", (err: NodeJS.ErrnoException) => {
    if (err.code === "EPIPE") process.exit(0);
    throw err;
  });

  let cancelling = false;
  const ac = new AbortController();
  process.on("SIGINT", () => {
    if (cancelling) {
      process.stderr.write("\x1b[?25h\x1b[0m");
      process.exit(130);
    }
    cancelling = true;
    ac.abort(new Error("SIGINT"));
    process.stderr.write("\nCancelling... press Ctrl+C again to force exit.\n");
    setTimeout(() => { process.stderr.write("\x1b[?25h\x1b[0m"); process.exit(130); }, 4000).unref();
  });
  ```
- **Color Precedence Note:** Node.js natively lets `FORCE_COLOR` override `NO_COLOR` in some helpers; write your own 10-line `resolveColorMode()` helper so your CLI obeys its documented contract identically across platforms.
- **Safe Subprocess:** Use `execFile` / `spawn(cmd, args, { shell: false, env: minimalEnv, signal: ac.signal })`; NEVER `exec(templateString)`.

---

## 4. Playbook 3: Go (`cobra` / `kong` + Go 1.24+ `os.Root`)

- **Testable Stream Injection:** Inject `stdout, stderr io.Writer` and `stdin io.Reader` into every command struct (`cmd.OutOrStdout()`, `cmd.ErrOrStderr()`) so tests never mutate process globals.
- **TOCTOU-Safe Confinement (Go 1.24+):**
  ```go
  root, err := os.OpenRoot(projectDir)
  if err != nil { return err }
  defer root.Close()
  f, err := root.Open(untrustedRelPath) // Blocks ../ escapes, symlinks escaping root, & Windows NUL/COM1
  ```
- **Context-Driven Signal Teardown:**
  ```go
  ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
  defer stop()
  // Pass ctx into every HTTP request, DB query, and exec.CommandContext(ctx, ...)
  ```
- **Subprocess Safety:** Use `exec.CommandContext(ctx, bin, "--", arg)` (Go never invokes a shell unless you explicitly call `sh -c`). Configure `SysProcAttr{Setpgid: true}` on Unix and cancel via process group.

---

## 5. Playbook 4: Rust (`clap` + `cap-std` + `tempfile`)

- **Declarative Strict Grammar (`clap` derive):** `clap` enforces exact matching, `--` handling, value enums, conflict groups (`conflicts_with`), env var fallback (`#[arg(long, env = "APP_FORMAT")]`), and shell completion generation (`clap_complete`) from one source of truth.
- **Safe Broken-Pipe Printing:** Never use bare `println!` inside streaming commands (it panics on `BrokenPipe`!). Write to `io::stdout().lock()` and treat `ErrorKind::BrokenPipe` as clean exit `0`:
  ```rust
  use std::io::{self, Write};
  fn write_line(out: &mut impl Write, line: &str) -> io::Result<bool> {
      match writeln!(out, "{line}") {
          Ok(()) => Ok(true),
          Err(e) if e.kind() == io::ErrorKind::BrokenPipe => Ok(false),
          Err(e) => Err(e),
      }
  }
  ```
- **Atomic Writes & Confinement:** Use `tempfile::NamedTempFile::new_in(target_parent)` + `sync_all()` + `persist(target)` for atomic writes, and `cap_std::fs::Dir` for TOCTOU-free directory sandboxing.
- **Color Control:** Use `anstream` + `anstyle` (respects `NO_COLOR`, `CLICOLOR_FORCE`, `TERM=dumb`, and TTY automatically per stream).

---

## 6. Playbook 5: C# / .NET (`System.CommandLine` + `Spectre.Console`)

- **Dual Consoles:** Create separate `AnsiConsole.Create(new AnsiConsoleSettings { Out = new AnsiConsoleOutput(Console.Error) })` for diagnostics/progress, keeping `Console.Out` strictly clean for `--json` and data.
- **Cancellation & NativeAOT:** Wire `InvocationContext.GetCancellationToken()` through every async operation (`HttpClient`, `Process.WaitForExitAsync`) and publish with `<PublishAot>true</PublishAot>` when `< 25 ms` startup latency is required.
- **Subprocess Safety:** Set `ProcessStartInfo.UseShellExecute = false` and populate `ArgumentList.Add(...)` (NEVER concatenate `Arguments` string!).
