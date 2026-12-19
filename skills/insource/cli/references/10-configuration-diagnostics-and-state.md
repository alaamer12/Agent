# 10 — Configuration Architecture, XDG State & Diagnostics (`doctor`)

> **Worked Before/After Examples:** See `examples/05-filesystem-security-and-config.md` for concrete avoid-vs-prefer implementations, runtime proofs, and test assertions.

Covers **`CLI-150`–`CLI-165`**, **`CLI-270`–`CLI-275`**, **`CLI-277`–`CLI-279`**, and **`CLI-281`–`CLI-284`**.

When users cannot tell *where* a setting came from, *which* config file loaded, or *why* an external dependency failed, debugging turns into guesswork.

---

## 1. Canonical Configuration Precedence & Validation (`CLI-150`–`CLI-165`)

Implement **one centralized `ConfigLoader`** shared by every command (`CLI-150`, `CLI-230`) resolving values in strict, documented priority order from highest to lowest:

| Priority | Source | Scope | Examples |
|---|---|---|---|
| **1 (Highest)** | **CLI Flags** | Current invocation only | `--format json`, `--no-color`, `--config ./custom.toml` |
| **2** | **Environment Variables** | Current shell/process | `VIBER_FORMAT=json`, `NO_COLOR=1`, `HTTP_PROXY=...` |
| **3** | **Project Config File** | Active repository / workspace | `<project_root>/.viber/config.toml` or `viber.toml` |
| **4** | **User Config File** | Current OS user (XDG / AppData) | `~/.config/viber/config.toml` |
| **5** | **System Config File** *(optional)* | Machine-wide admin defaults | `/etc/xdg/viber/config.toml` or `%PROGRAMDATA%\viber` |
| **6 (Lowest)** | **Built-In Safe Defaults** | Compiled into binary | `limit = 20`, `timeout_sec = 30`, `color = "auto"` |

### Mandatory Configuration Contracts
- **Fail Fast on Startup (`CLI-154`, `CLI-161`, `CLI-162`):** Validate the entire loaded config against a typed schema **before** starting side-effecting operations. Reject unknown keys (or warn clearly with typo suggestion), validate types (booleans, enums, bounds, paths), and name the exact file + line/key on error (`CLI-089`).
- **Separate Project vs. User Config (`CLI-156`, `CLI-157`):** Project config stores team-shared, repo-relative rules (safe to commit to Git; NEVER secrets!). User config stores personal preferences (`color`, `editor`, `pager`). Never accidentally write config into random `CWD` (`CLI-156`).
- **Trust Boundary on Project Config (`CLI-148`):** Treat project config inside a cloned repository as **untrusted input** — never silently execute arbitrary shell hooks or override security/TLS settings from a repo config without explicit user trust approval.
- **Schema Versioning & Migrations (`CLI-158`, `CLI-159`, `CLI-218`):** Embed `schema_version = 1` in config files. New releases MUST either remain backward-compatible with v1 or provide an explicit atomic migration (`tool config migrate`) that backs up the original file first (`CLI-160`).
- **Respect Ecosystem Env Vars (`CLI-165`):** Reuse standard variables (`NO_COLOR`, `FORCE_COLOR`, `EDITOR`/`VISUAL`, `PAGER`, `HTTP_PROXY`/`HTTPS_PROXY`/`NO_PROXY`, `TMPDIR`, `CI`, `XDG_*`) instead of inventing proprietary replacements.

---

## 2. XDG Base Directory v0.8 & Cross-Platform State Mapping (`[Official Standard]`)

Separate configuration, durable data, regenerable state/logs, disposable caches, and runtime locks cleanly across OS conventions:

| Data Category | Examples | Linux (XDG v0.8) | macOS (CLI / Apple) | Windows (Known Folders) |
|---|---|---|---|---|
| **Config** | `config.toml` (user-edited) | `$XDG_CONFIG_HOME/<app>` (`~/.config/<app>`) | `$XDG_CONFIG_HOME/<app>` or `~/Library/Application Support/<app>` | `%APPDATA%\<app>` (Roaming) |
| **Data** | SQLite DB, installed plugins/models | `$XDG_DATA_HOME/<app>` (`~/.local/share/<app>`) | `~/.local/share/<app>` or `~/Library/Application Support/<app>` | `%LOCALAPPDATA%\<app>\Data` |
| **State** | Logs, history, undo/resume journals | `$XDG_STATE_HOME/<app>` (`~/.local/state/<app>`) | `~/.local/state/<app>` or `~/Library/Logs/<app>` | `%LOCALAPPDATA%\<app>\State` |
| **Cache** | HTTP cache, disposable build artifacts | `$XDG_CACHE_HOME/<app>` (`~/.cache/<app>`) | `~/.cache/<app>` or `~/Library/Caches/<app>` | `%LOCALAPPDATA%\<app>\Cache` |
| **Runtime** | Lockfiles, Unix sockets, PID files | `$XDG_RUNTIME_DIR/<app>` (`/run/user/$UID/<app>`) | `$TMPDIR/<app>-<uid>` (0700) | `%LOCALAPPDATA%\Temp\<app>` |

**Critical XDG v0.8 Spec Rule (`[Official Standard]`):** Every `$XDG_*` environment variable value **MUST be an absolute path**. If a user sets a relative path (e.g., `XDG_CONFIG_HOME=myconfig`), the spec mandates **ignoring it** and falling back to the default!

---

## 3. First-Class Introspection & Diagnostic Commands (`CLI-153`, `CLI-164`, `CLI-220`, `CLI-270`–`CLI-284`)

Every production CLI with config or external dependencies should ship these lightweight built-in commands:

### A. `tool config show --effective` (`CLI-153`, `CLI-164`, `CLI-271`)
Prints every effective setting alongside its **provenance source** (and redacts all secrets automatically!):
```text
SETTING                  VALUE                         SOURCE
docs.format              json                          cli (--json)
docs.limit               50                            env (VIBER_LIMIT)
docs.root                /repo/docs                    project (/repo/.viber/config.toml)
ui.color                 never                         env (NO_COLOR)
auth.api_token           [REDACTED]                    keychain (service: viber)
network.timeout_sec      30                            default
```
Also provide `tool config path` (prints resolved config/data/cache/state paths) and `tool config validate` (validates schema offline, exits `0` or `4`).

### B. `tool doctor` (`CLI-220`, `CLI-270`, `CLI-272`–`CLI-275`, `CLI-278`, `CLI-281`, `CLI-284`)
A read-only, fast diagnostic command (supporting `--json` for bug reports!) that checks:
1. **CLI & Runtime Versions (`CLI-219`, `CLI-272`):** CLI version, commit/build info, Python/Node/Go/OS/arch, terminal capabilities (`UTF-8`, `isTTY`, `TERM`, `NO_COLOR`).
2. **Project Detection (`CLI-283`, `CLI-284`):** Explicitly distinguishes **"No project found in ancestor directories"** (not inside a project) vs **"Project found at `/repo`, but `.viber/config.toml` is invalid"**! Supports `--project <path>` / `-C <dir>` when operating across multiple projects.
3. **Required vs. Optional External Tools (`CLI-273`, `CLI-274`, `CLI-275`):** Resolves each external binary via `PATH`, runs `--version`, checks minimum SemVer compatibility, and prints exact install instructions when missing — distinguishing **REQUIRED** (fail) vs **OPTIONAL** (graceful degradation warning).
4. **Filesystem & State Health:** Verifies config/cache/state directories exist and are writable, checks for stale lockfiles, and lists loaded vs failed plugins (`CLI-234`).
5. **Output & Artifact Transparency (`CLI-277`, `CLI-279`):** Commands producing multiple files report a clean manifest of generated paths and their relationships at completion.
