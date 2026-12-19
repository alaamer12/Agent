# 11 — Cross-Platform Portability, Performance & Release Distribution

Covers **`CLI-181`–`CLI-199`** and **`CLI-211`–`CLI-225`**.

A CLI written on a developer's macOS laptop often breaks on its first encounter with Windows PowerShell, spaces in `C:\Program Files\`, 500 ms import latency on `--help`, or an auto-updater overwriting a Homebrew-managed binary.

---

## 1. Cross-Platform & Shell Compatibility Matrix (`CLI-181`–`CLI-195`)

Explicitly declare your supported OS/shell matrix (e.g., Linux `bash`/`zsh`, macOS `zsh`, Windows `PowerShell`/`CMD`) and enforce these contracts:

| Portability Seam | POSIX (Linux / macOS) | Windows (PowerShell / CMD) | Required Cross-Platform Contract |
|---|---|---|---|
| **Paths & Separators (`CLI-182`, `CLI-194`)** | `/` separator; case-sensitive (Linux) / insensitive (macOS default). | `\` separator (most Win32 APIs accept `/`, CMD builtins do not); drive letters `C:\`; UNC `\\server\share`; `MAX_PATH` 260-char legacy limit; spaces in `C:\Program Files\`. | Use `pathlib.Path` / `filepath` / `std::path::PathBuf` exclusively; NEVER concatenate with `"/"` strings; test installed CLI inside a path containing spaces! |
| **Permissions (`CLI-183`)** | POSIX mode bits (`0o600`, `0o755`, `+x` execute bit). | Windows NTFS ACLs (`icacls`); POSIX `chmod` is mostly a no-op! | Encapsulate `set_private_permissions(path)` in `infrastructure/filesystem` using `0o600` on POSIX and owner-only ACL / DPAPI on Windows. |
| **Quoting & Globbing (`CLI-184`, `CLI-185`)** | Shell expands globs (`*.md`) BEFORE passing `argv` to your CLI. | **CMD does NOT expand `*` globs**; PowerShell has distinct quoting rules (`--%`, `$` interpolation). | Never rely on shell expansion inside application logic; handle explicit glob arguments cleanly when passed literally on Windows; test both PowerShell and CMD invocations. |
| **Line Endings & Encoding (`CLI-188`, `CLI-191`, `CLI-177`)** | `LF` (`\n`); usually UTF-8 locale. | `CRLF` (`\r\n`); legacy console codepage may be `CP1252` or `CP437`. | Specify `encoding="utf-8"` explicitly on ALL file I/O (never depend on machine locale!). Normalize `CRLF`/`LF` on text reads; emit ASCII-safe fallback glyphs when terminal encoding isn't UTF-8. |
| **Signals (`CLI-189`)** | `SIGINT`, `SIGTERM`, `SIGPIPE`, `SIGHUP`, `SIGPGID`. | `CTRL_C_EVENT`, `CTRL_BREAK_EVENT`, Job Objects (NO POSIX `SIGPIPE` or `SIGTERM`!). | Encapsulate cancellation & child-process teardown in `infrastructure/signals` and test `Ctrl+C` on Windows too. |
| **Executables & Entry Points (`CLI-186`, `CLI-192`, `CLI-193`)** | Shebang (`#!/usr/bin/env python3`) + `+x` bit. | `.exe` / `.cmd` / `.ps1` shims (`PATHEXT`). | Resolve external binaries with `shutil.which` / `exec.LookPath` (never hardcode `/usr/bin/git`); ALWAYS test the installed entry point/wheel/binary, not just `python main.py`! |

---

## 2. Performance, Startup Budgets & Streaming (`CLI-196`–`CLI-199`, `CLI-210`)

Users run CLIs inside shell loops, git hooks, and AI-agent turns. Slow startup feels immediately broken.

### Starting Performance Budgets (`[Architecture Rec]`)

| Operation | Compiled CLI (Go / Rust / NativeAOT) | Interpreted / Runtime CLI (Python / Node / Bun) | Enforcement Rule |
|---|---|---|---|
| **`--help` / `--version`** | `< 15 ms` | `< 80–120 ms` (Python `< 100 ms` with lazy imports) | **ZERO** DB init, **ZERO** network/update checks, **ZERO** heavy SDK imports (`CLI-197`). |
| **Shell completion (`__complete`)** | `< 20 ms` | `< 60 ms` | Pure local metadata / fast cache only; never block Tab on network. |
| **First visible feedback on slow task** | `< 150 ms` | `< 200 ms` | Print immediate status/progress to `stderr` if work exceeds ~200 ms (`CLI-056`). |
| **Large file / collection RAM** | `O(1)` streaming | `O(1)` streaming (`< 50 MB` working set on 1 GB file) | Stream line-by-line / chunk-by-chunk; never `read_text()` entire multi-hundred-MB files (`CLI-198`). |

### Concrete Performance Techniques
1. **Lazy Subcommand & Dependency Imports (`CLI-196`):** Only import the selected subcommand's implementation module and heavy libraries (HTTP clients, YAML/Markdown parsers, Rich tables, SQLite) *after* argument parsing succeeds and the command is dispatched.
2. **Incremental Caching (`CLI-210`):** Cache expensive local parses/indexes in `$XDG_CACHE_HOME/<app>` keyed by `(file_mtime_ns, file_size, content_sha256, tool_version)` with `--no-cache` escape hatch.

---

## 3. Installation, Upgrades, Packaging & Deprecation Lifecycle (`CLI-211`–`CLI-225`)

A CLI's UX starts before the first command runs and ends when it is uninstalled cleanly:

1. **Install & Clean Uninstall Documentation (`CLI-211`–`CLI-214`):** Document prerequisites, recommended install channel per OS (`uv tool install`/`pipx`, `brew`, `winget`/`scoop`, `cargo`, standalone binary), verification (`tool --version && tool doctor`), conflict warnings when multiple install methods overlap in `PATH`, and **exact uninstall steps** (including how to remove XDG config/cache/state dirs cleanly).
2. **Version Pinning & Reporting (`CLI-215`, `CLI-219`):** Support installing pinned SemVer versions. Make `tool --version` print `<name> <semver>` cleanly (and include git SHA / runtime / install method in `tool --version --verbose` or `tool doctor`).
3. **Package-Manager-Aware Upgrades (`CLI-216`, `CLI-217`):**
   - **NEVER** overwrite a binary installed by Homebrew, `apt`, `dnf`, `winget`, `scoop`, `pipx`, or `uv` via a built-in `self-update`! Detect installation origin (e.g., path under `/opt/homebrew`, `/usr/bin`, or build-time `INSTALL_METHOD` marker) and print the exact package-manager command (`Run: brew upgrade viber`).
   - For standalone self-updating binaries, download to a temp file, **verify SHA-256 + signature (`CLI-223`)**, and swap atomically (on Windows, rename running `.exe` to `.exe.old` before moving new `.exe` in place so active runs aren't corrupted!).
4. **Packaged Asset Verification (`CLI-221`, `CLI-222`):** Test built distribution artifacts (wheel/sdist/tarball/zip/binary) in a clean container/VM outside the git checkout so missing templates, schemas, or shell completion files fail release CI immediately.
5. **Formal Deprecation Policy (`CLI-046`, `CLI-224`, `CLI-225`):**
   - Never silently remove or change a command, alias, flag, JSON field, or exit code.
   - Follow a 3-stage cycle: **(1) Announce** (emit clear one-line deprecation warning on `stderr` naming the exact replacement + target removal version; mark `[DEPRECATED]` in `--help`), **(2) Grace period** (at least one minor release / documented window), **(3) Remove** in a major SemVer release with migration notes.
   - Run automated CI check comparing generated reference docs against live `CommandRegistry` (`CLI-225`).
