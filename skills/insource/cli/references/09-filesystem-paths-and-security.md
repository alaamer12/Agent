# 09 — Filesystem Safety, TOCTOU Confinement & CLI Security

> **Worked Before/After Examples:** See `examples/05-filesystem-security-and-config.md` for concrete avoid-vs-prefer implementations, runtime proofs, and test assertions.

Covers **`CLI-111`–`CLI-149`**.

A local CLI typically runs with full user filesystem permissions, SSH keys, cloud tokens, and shell access. A single path-traversal bug, `shell=True` call, or leaked `--api-key` flag has far higher blast radius than a sandboxed web page.

---

## 1. Path Resolution, Weird Filenames & Cross-FS Safety (`CLI-111`–`CLI-130`)

| Concern | Mandatory Engineering Rule |
|---|---|
| **Base Directory Semantics (`CLI-111`, `CLI-112`)** | Explicitly define and document how relative paths resolve: **CLI user path args** resolve relative to `CWD` (or `--cwd`/`-C`); **paths inside a config file** resolve relative to that config file's directory (or discovered project root). Never assume the user launched the CLI from the project root — walk upward looking for a project marker (`.git`, `pyproject.toml`, `.viber/config.toml`) stopping at filesystem root or mount boundary. |
| **Hostile Filenames (`CLI-113`, `CLI-114`, `CLI-116`, `CLI-130`)** | Support spaces, Unicode (Arabic/CJK/emoji), quotes, tabs, newlines, and leading hyphens (`-- -file.txt`). Never split file lists on whitespace or newlines when passing between internal functions — use structured arrays (or NUL-delimited `\0` with `-0` / `--print0` for Unix interop). |
| **Case Sensitivity (`CLI-128`, `CLI-187`)** | Linux `ext4` is case-sensitive; macOS APFS (default) and Windows NTFS are case-insensitive/case-preserving. Never generate sibling files differing only by case (`Index.md` and `index.md`), and normalize case checks carefully. |
| **Overwrite Policy (`CLI-117`)** | Never silently clobber an existing user-authored output file without explicit contract (either require `--force`, prompt on TTY, or clearly designate generated directories). |
| **Permissions Preservation & Sensitive Modes (`CLI-125`, `CLI-126`)** | Preserve existing file mode bits when atomically replacing an existing file (`st_mode`). Create credential/token/state files with restrictive permissions **at creation time** (`0o600` on POSIX via `os.open(..., 0o600)`, never `write` then `chmod` which leaves a world-readable race window!; restrict user ACL on Windows). |
| **Cross-Filesystem Moves (`CLI-129`)** | `os.replace()` / `rename(2)` fails with `EXDEV` across filesystems/mount points (e.g., `/tmp` on `tmpfs` to `/home` on `ext4`). **Always create temp files in `target.parent`**, or implement explicit copy-to-dest-temp + fsync + replace + unlink fallback on `EXDEV`. |

---

## 2. Production Atomic Write Protocol (`CLI-118`–`CLI-120`, `CLI-125`, `CLI-127`, `CLI-129`)

Never write directly to a target file (`open(target, "w")`) for configs, registries, lock metadata, or generated artifacts — a crash or disk-full leaves a 0-byte or half-written file:

1. Create temp file **inside `target.parent`** using a secure random-name API (`NamedTemporaryFile(dir=target.parent, prefix=".tmp-", delete=False)` — never predictable `/tmp/app.tmp`!).
2. Apply restrictive mode (`0o600` for sensitive files, or copy existing `target.stat().st_mode` if replacing an existing file).
3. Write full bytes, call `file.flush()`, and call `os.fsync(file.fileno())`.
4. Close the file handle **BEFORE** renaming (mandatory on Windows!).
5. Atomically swap via `os.replace(temp_path, target)`.
6. On POSIX, `fsync()` the parent directory FD for durability of the directory entry.
7. In `finally:`, unconditionally `unlink(temp_path, missing_ok=True)` so failed/interrupted runs leave zero temp-file litter.

---

## 3. TOCTOU-Safe Confinement, Symlinks & Archive Extraction (`CLI-121`–`CLI-124`, `CLI-141`, `CLI-142`, `CLI-144`)

### Why String-Prefix Path Checks Fail (`[Official Standard]` — OWASP / Go `os.Root`)
```python
# VULNERABLE! Do NOT rely on this alone for untrusted paths:
resolved = (project_root / user_path).resolve()
if not resolved.is_relative_to(project_root): raise SecurityError(...)
with open(resolved) as f: ...  # <-- TOCTOU race: symlink swapped between resolve() and open()!
```
**Real Defense:**
- **Go 1.24+:** Use **`os.Root` / `os.OpenInRoot(baseDir, untrustedName)`** (uses `openat` family on Unix and pinned directory handles + reserved device-name blocking `NUL`/`COM1` on Windows).
- **Rust:** Use **`cap-std::fs::Dir`** (capability-based `openat` confinement).
- **Python / C / POSIX:** Open a pinned directory file descriptor (`root_fd = os.open(root, O_RDONLY | O_DIRECTORY)`) and traverse path components with `os.open(part, flags | O_NOFOLLOW, dir_fd=parent_fd)`, rejecting `..`, absolute paths, NUL bytes, and Windows reserved device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9`).
- **Recursive Traversal Policy (`CLI-123`, `CLI-124`):** Default to **`follow_symlinks=False`** on recursive scans/deletes (prevents infinite symlink loops and accidental deletion outside the workspace!). Explicitly exclude VCS/vendor directories (`.git`, `node_modules`, `.venv`) unless overridden.
- **Zip-Slip / Tar-Slip Defense (`CLI-142`):** When extracting `.zip`/`.tar` archives, validate EVERY entry BEFORE extraction: reject absolute paths, `..` traversal segments, symlinks/hardlinks pointing outside destination root, and decompression bombs (track cumulative extracted bytes against a max budget!).
- **Deletion Blast-Radius Guard (`CLI-144`):** Before any recursive delete (`rmtree`), validate that the resolved target is NEVER `/`, `$HOME`, a drive root (`C:\`), or outside the expected project/cache boundary.

---

## 4. Secrets, Process Inheritance & Command Injection (`CLI-131`–`CLI-149`)

| Threat | Strict Prohibition (`T1`) | Required Safe Pattern |
|---|---|---|
| **Secrets in `argv` (`CLI-131`)** | **NEVER** accept passwords, API keys, or tokens via ordinary CLI flags (`--password`, `--token`). `argv` is globally visible via `ps aux`, `/proc/<pid>/cmdline`, shell history (`~/.zsh_history`), CI logs, and AI-agent transcripts! | Accept secrets ONLY via: **(1)** `--token-stdin` (piped), **(2)** `--token-file <path>` (verifying `0600` mode on POSIX), **(3)** OS Keychain / Credential Helper (`git-credential`, macOS Keychain, Windows DPAPI, Linux Secret Service), or **(4)** hidden-echo interactive TTY prompt. |
| **Env-Var Leakage (`CLI-133`, `CLI-136`, `CLI-137`)** | Do NOT assume env vars are magically safe — child processes inherit the entire parent environment by default, and crash/debug dumps often print `env`. | When spawning subprocesses or plugins, construct an **explicit minimal allowlisted `env` dict** (`PATH`, `HOME`, `LANG`, `TMPDIR`, plus explicitly required vars). Always redact env vars in `--debug` and `doctor` output. |
| **Command Injection (`CLI-138`, `CLI-139`, `CLI-140`)** | **NEVER** pass user input into `shell=True`, `os.system()`, `eval()`, `exec()`, or backtick/shell string interpolation. | Always invoke subprocesses with an **argument array (`["git", "status", "--", user_path]`) and `shell=False`**, inserting `--` before untrusted positional arguments so values starting with `-` cannot inject flags into the child binary! |
| **Log & Crash Report Leaks (`CLI-132`, `CLI-135`, `CLI-149`)** | Never log raw HTTP `Authorization` headers, cookies, connection strings, or local secrets into stderr, debug logs, or temp files. | Route all logs, exceptions, and crash reports through one `SecretRedactor` middleware; restrict debug log files to `0600` with retention/rotation policy. |
| **Supply Chain & Updates (`CLI-145`, `CLI-146`)** | Never silently `curl \| sh` or execute unverified remote code/scripts. | Verify SHA-256 checksums + cryptographic signatures (cosign/GPG/SLSA) for downloaded artifacts/updates; enforce explicit trust boundaries on repo-local config (`CLI-148`: never auto-execute arbitrary shell commands declared inside an untrusted git repo's config without explicit user trust/approval!). |
| **Least Privilege & Telemetry (`CLI-143`, `CLI-147`)** | Never require `sudo`/Administrator unnecessarily; never collect hidden telemetry. | Drop/avoid elevated privileges; document any telemetry clearly, default to opt-in (or clear `DO_NOT_TRACK=1` / `<APP>_NO_TELEMETRY=1` opt-out), and never transmit file contents or paths. |
