# 13 — Complete CLI Pitfalls & Failure Modes Catalog (`CLI-001`–`CLI-325`)

This catalog consolidates **325 concrete CLI failure modes** across 18 engineering areas — covering every common human, scripting, CI/CD, filesystem, security, portability, extensibility, testing, and AI-agent pitfall.

**Policy Tier Key (Do NOT treat all 325 items as blind automatic rules!):**
- **`T1` (Mandatory Safety & Correctness Invariant):** Always enforce (`P0`/`P1`). Violations corrupt data, leak secrets, hang automation, or break security boundaries.
- **`T2` (Quality, Automation & UX Contract):** Enforce for production CLIs (`P1`/`P2`). Waive only with an explicit project decision.
- **`T3` (Configurable Project Preference):** Decide once per CLI, document in your CLI Contract, and enforce internal consistency.

## 1. Command Architecture & Naming
*Governing Specification:* `references/02-command-architecture-and-extensibility.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-001` | `T2` | Commands have inconsistent naming styles. | Establish and enforce one naming convention across every command. |
| `CLI-002` | `T2` | Similar commands have confusing names (e.g. update vs upgrade). | Use distinct verbs with unambiguous semantics; reserve upgrade for versions/schemas. |
| `CLI-003` | `T2` | Same operation uses different verbs across command groups. | Standardize canonical verbs (create, list, show, edit, delete, validate, check, fix). |
| `CLI-004` | `T3` | Command hierarchy is too flat as command count grows. | Group related commands into 2-level subcommand groups when complexity justifies it. |
| `CLI-005` | `T3` | Command hierarchy is unnecessarily deep (4+ levels). | Avoid forcing users through deep nesting for everyday operations. |
| `CLI-006` | `T2` | One command owns too many unrelated responsibilities. | Split into focused, single-responsibility commands. |
| `CLI-007` | `T3` | CLI lacks predictable noun/verb or verb/noun structure. | Lock one tree grammar (e.g. `tool <noun> <verb>`) and enforce it globally. |
| `CLI-008` | `T1` | Catch-all/default command treats unknown commands as another operation. | Reject unknown commands explicitly (exit 2) so future subcommands never break users. |
| `CLI-009` | `T1` | Same command or alias is registered more than once. | Detect name/alias collisions at startup and fail CI registration gate. |
| `CLI-010` | `T2` | Commands are hard to discover. | Provide grouped help, examples, edit-distance suggestions, and command index. |
| `CLI-011` | `T2` | Command aliases change or disappear without migration. | Treat aliases as stable SemVer public API with deprecation warnings. |
| `CLI-012` | `T2` | Root command and subcommands follow inconsistent conventions. | Share global policies and parser conventions across the full command tree. |

## 2. Argument & Flag Parsing
*Governing Specification:* `references/03-parsing-arguments-and-flags.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-013` | `T1` | Unknown flags are silently ignored. | Reject unknown flags immediately (exit 2) with closest-match suggestion. |
| `CLI-014` | `T1` | Extra/unknown positional arguments are silently ignored. | Strictly validate positional argument arity and semantics. |
| `CLI-015` | `T2` | Long flags accept unintended prefix abbreviations (e.g. Python argparse default). | Require exact option matching (`allow_abbrev=False` in Python argparse). |
| `CLI-016` | `T2` | Repeated flags have undefined behavior. | Explicitly define per-flag policy: accumulate, count, last-wins, or error. |
| `CLI-017` | `T1` | Conflicting flags are accepted together silently. | Declare mutually exclusive flag groups and reject conflicts with exit 2. |
| `CLI-018` | `T2` | Boolean flags have ambiguous values or lack `--no-*` opposites when overridable. | Provide `--flag`/`--no-flag` for default-on or config-backed booleans; validate string bools strictly. |
| `CLI-019` | `T2` | Optional flag values create positional parsing ambiguity. | Use explicit values (`--color=auto\|always\|never`) or documented sentinel values (`none`). |
| `CLI-020` | `T2` | Global flags work only before (or only after) subcommands. | Allow consistent option placement across the command tree. |
| `CLI-021` | `T3` | Positional arguments are overused (3+ opaque args). | Limit positionals to 1–2 obvious inputs; use named `--flags` for the rest. |
| `CLI-022` | `T1` | Arguments starting with `-` are misinterpreted as flags. | Strictly honor `--` end-of-options separator. |
| `CLI-023` | `T2` | Special `-` filename is unsupported for streaming I/O. | Treat `-` as `stdin`/`stdout` on suitable file commands (and `-- -` as literal file). |
| `CLI-024` | `T2` | Short aliases are assigned inconsistently across commands. | Reserve standard short flags (`-h`, `-q`, `-o`, `-v`/`-V`) and keep meanings identical globally. |
| `CLI-025` | `T1` | Numeric flags accept out-of-range values (negative limits, 0 timeouts). | Validate min/max bounds and closed enum domains during parsing. |
| `CLI-026` | `T1` | String arguments accept empty or whitespace-only values unintentionally. | Trim/validate non-empty content constraints explicitly. |
| `CLI-027` | `T2` | Flags silently truncate or mutate user input. | Preserve raw input unless normalization is an explicit documented contract. |
| `CLI-028` | `T2` | Same word means different things across flags (`--force`, `--all`, `--quiet`). | Standardize shared option vocabulary across the entire CLI. |
| `CLI-029` | `T2` | A flag changes behavior/meaning between subcommands. | Maintain identical semantics for every shared flag name. |
| `CLI-030` | `T2` | Negative numbers (`-5`) are rejected as unknown short flags. | Configure parser/boundaries so signed numeric option values parse cleanly. |
| `CLI-031` | `T2` | CSV vs repeated flags vs multi-positional input rules are undocumented. | Choose, document, and test one clear multi-value input syntax. |
| `CLI-032` | `T2` | Default option values are hidden in code. | Display defaults in `--help` and inspectable effective config. |
| `CLI-033` | `T2` | Abbreviations/aliases produce ambiguous matches. | Ban implicit prefix matching; register explicit unambiguous aliases only. |

## 3. Help System & Documentation
*Governing Specification:* `references/04-help-discoverability-and-completions.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-034` | `T2` | Only root command has `--help`. | Every subcommand and group MUST provide dedicated `--help`. |
| `CLI-035` | `T2` | Missing required arguments produce cryptic parser errors. | Print concise error + 1–2 copyable usage examples on `stderr` (exit 2). |
| `CLI-036` | `T2` | Help fails to distinguish required vs optional arguments. | Mark `<REQUIRED>` and `[OPTIONAL]` unambiguously. |
| `CLI-037` | `T2` | Help omits default values. | Show `[default: ...]` for every option with a meaningful default. |
| `CLI-038` | `T2` | Help omits environment-variable alternatives. | Document `[env: VAR_NAME]` beside every env-backed flag. |
| `CLI-039` | `T2` | Help contains no invocation examples. | Lead every command's help with 2–3 realistic, copy-pasteable examples. |
| `CLI-040` | `T2` | Examples in help/docs are outdated or broken. | Run automated executable documentation tests in CI. |
| `CLI-041` | `T1` | Help does not flag destructive or mutating effects. | Explicitly mark destructive commands/flags in help text. |
| `CLI-042` | `T2` | Default help output is an overwhelming 200-line wall. | Keep default help concise (<50 lines) with `--help --all` or manpages for deep detail. |
| `CLI-043` | `T2` | Help layout is hard to scan. | Use consistent sections: Synopsis, Examples, Arguments, Options, Exit Codes, See Also. |
| `CLI-044` | `T2` | Help emits ANSI escape sequences when redirected. | Route explicit `--help` to `stdout` (exit 0) and strip ANSI when non-TTY / `NO_COLOR`. |
| `CLI-045` | `T2` | External documentation drifts from live parser definitions. | Generate reference docs and schema from the live `CommandRegistry`. |
| `CLI-046` | `T2` | Deprecated flags/commands carry no warning. | Mark `[DEPRECATED]` in help and emit `stderr` warning naming exact replacement. |
| `CLI-047` | `T3` | Users do not know what command to run next. | Suggest 1–2 contextual next commands on `stderr` after init/dry-run/errors. |
| `CLI-048` | `T2` | No discoverable index of the entire command tree exists. | Provide `help --tree` / command index and generated full reference. |

## 4. Standard Streams, Output Volume & Formatting
*Governing Specification:* `references/05-streams-output-volume-and-terminal-ui.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-049` | `T1` | Normal data output and error messages are mixed on `stdout`. | Strictly route primary data to `stdout` and diagnostics/errors to `stderr`. |
| `CLI-050` | `T1` | Progress bars/status print to `stdout` alongside machine output. | Send all spinners, progress bars, and status text exclusively to `stderr`. |
| `CLI-051` | `T1` | JSON output is wrapped or polluted by Rich/ANSI formatting. | Bypass Rich completely for `--json`; emit pure valid UTF-8 JSON to `stdout`. |
| `CLI-052` | `T1` | Terminal animations/spinners run when output is redirected or in CI. | Disable animations automatically when `!stderr.isTTY`, `CI=true`, or `TERM=dumb`. |
| `CLI-053` | `T2` | ANSI color codes leak into redirected files/pipes. | Evaluate color per stream via `isatty()` + color precedence resolver. |
| `CLI-054` | `T2` | CLI provides no way to disable color. | Honor `NO_COLOR` (non-empty) and explicit `--no-color` / `--color=never`. |
| `CLI-055` | `T3` | CLI cannot force color when TTY detection is wrong (e.g. `less -R`). | Support explicit `--color=always` and `FORCE_COLOR`. |
| `CLI-056` | `T2` | Long-running operations stay completely silent. | Emit progress or status heartbeat on `stderr` within ~200 ms. |
| `CLI-057` | `T2` | Default output is noisy with debug/trace chatter. | Keep default concise; gate details behind `-v/--verbose` and `--debug`. |
| `CLI-058` | `T2` | State-changing commands fail to summarize what changed. | Print concise actual-state summary (created/updated/skipped/failed). |
| `CLI-059` | `T2` | Large outputs flood the terminal uncontrollably. | Bound default TTY output (e.g. 20 items) with total count + `--limit`/`--offset`/`--all`. |
| `CLI-060` | `T2` | Tables break or wrap unreadably on narrow terminals. | Query terminal width, adapt/truncate cleanly, and provide `--plain`. |
| `CLI-061` | `T1` | Interactive pager opens inside CI or redirected output. | Invoke `$PAGER` ONLY on interactive TTY when not in CI/`--json`/`--no-pager`. |
| `CLI-062` | `T2` | Empty result sets print mysterious blank output. | Print clear empty notice on TTY `stderr` and valid empty array/object in `--json`. |
| `CLI-063` | `T1` | Downstream pipe close (`\| head`) causes unhandled `BrokenPipeError` traceback. | Catch `BrokenPipeError`/`EPIPE` cleanly at CLI boundary without traceback. |
| `CLI-064` | `T2` | Machine output format breaks silently between versions. | Version `--json` schema (`schema_version`); treat removals/renames as breaking. |
| `CLI-065` | `T2` | CLI forces pipe workarounds because it cannot export results to a file. | Provide built-in atomic `-o/--output <path>` export (clean data, progress on `stderr`). |
| `CLI-066` | `T2` | Machine output emits human-formatted units/dates (`4.2 KB`, `2 days ago`). | Emit raw numeric units (`size_bytes`) and ISO-8601 UTC timestamps in machine formats. |

## 5. Interactive Behavior & Prompts
*Governing Specification:* `references/06-interactivity-prompts-and-tty-contracts.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-067` | `T1` | CLI prompts for input when `stdin` is piped. | Detect non-TTY `stdin`; use `/dev/tty`/`CONIN$` if interactive confirm needed, else require flags. |
| `CLI-068` | `T1` | A required value can only be supplied via interactive prompt. | Enforce Flag-Parity Law: every prompted input has a CLI flag/stdin equivalent. |
| `CLI-069` | `T2` | CLI lacks a global `--no-input` switch. | Provide global `--no-input` (and honor `CI=true`) forbidding all prompts. |
| `CLI-070` | `T1` | Prompts hang forever in headless CI/automation. | Fail fast (exit 2) naming the exact flag required instead of blocking on EOF. |
| `CLI-071` | `T1` | Passwords/secrets echo visibly on screen while typing. | Disable terminal echo (`getpass`/`termios`/`ReadPassword`) for sensitive prompts. |
| `CLI-072` | `T1` | Destructive confirmation prompts auto-accept or behave unpredictably in scripts. | Refuse destructive ops in non-interactive mode unless `--yes`/`--force` is explicitly passed. |
| `CLI-073` | `T2` | Users cannot cleanly cancel an active prompt. | Handle `Ctrl+C`, `Esc`, and `Ctrl+D` cleanly with no mutations and terminal restore. |
| `CLI-074` | `T2` | Confirmation prompts fail to explain blast radius. | State exact scope, count, target, and irreversibility; default destructive prompts to No. |
| `CLI-075` | `T2` | Prompt asks for values already provided via CLI flags. | Explicitly supplied flags/args ALWAYS bypass prompts. |
| `CLI-076` | `T3` | Excessive sequential prompts create friction. | Group related setup prompts cleanly with sensible defaults or template file input. |
| `CLI-077` | `T2` | Prompt behavior differs between root and subcommands. | Route all prompts through one centralized `PromptService`. |

## 6. Errors, Exceptions & Exit Codes
*Governing Specification:* `references/07-errors-exceptions-and-exit-codes.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-078` | `T2` | Every failure prints the same generic message. | Classify failures via typed `CliError` hierarchy with error codes. |
| `CLI-079` | `T2` | Error states what failed without telling user how to fix it. | Use 3-part actionable format: What failed + Why + Suggested remediation command. |
| `CLI-080` | `T2` | Expected user errors dump raw stack tracebacks. | Render clean human/JSON error by default; reserve tracebacks for `--debug`. |
| `CLI-081` | `T2` | Unexpected crashes lack diagnostic context. | Offer `--debug` trace and sanitized crash log file. |
| `CLI-082` | `T1` | Secrets appear inside exception messages or URLs. | Filter every error/exception chain through central `SecretRedactor`. |
| `CLI-083` | `T2` | Multiple validation errors flood terminal with walls of text. | Group related errors, cap display count, and offer `--all` or `-o` export. |
| `CLI-084` | `T2` | Warnings and hard failures have ambiguous exit-code impact. | Keep warnings non-fatal by default (exit 0) and offer explicit `--strict`. |
| `CLI-085` | `T1` | Command exits `0` despite failing. | Guarantee non-zero exit status on every failure; ban empty catch blocks. |
| `CLI-086` | `T2` | Exit codes are arbitrary and undocumented. | Define, document in `--help`, and test a stable exit-code table (avoid `126–165`). |
| `CLI-087` | `T1` | Partial batch failure reports exit `0` (complete success). | Return dedicated partial-failure exit code (`5`) with exact per-item breakdown. |
| `CLI-088` | `T1` | Failed child process is swallowed and parent exits `0`. | Propagate child exit status or translate into typed error with child context. |
| `CLI-089` | `T2` | Invalid config produces generic runtime crash. | Report exact config path, line/key, expected type, and exit `4`. |
| `CLI-090` | `T2` | Permission errors are conflated with missing files. | Distinguish ENOENT (exit `3`) vs EACCES/EROFS (exit `6`) explicitly. |
| `CLI-091` | `T2` | Error omits which command or file failed. | Include operation name and sanitized target identifier in every error. |
| `CLI-092` | `T2` | Internal debug chatter prints to regular users by default. | Keep diagnostics hidden unless `-v`/`--debug` is requested. |

## 7. Operation Reliability, Signals & Recovery
*Governing Specification:* `references/08-reliability-signals-concurrency-and-recovery.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-093` | `T1` | Network requests have no timeout (hang indefinitely). | Enforce configurable connect + read timeouts on every network call. |
| `CLI-094` | `T1` | Retrying a failed command duplicates side effects. | Design idempotent mutations and deterministic content/key checks. |
| `CLI-095` | `T2` | Transient failure forces restarting entire long batch from zero. | Persist resumable checkpoint journal (`--resume`) for multi-step batches. |
| `CLI-096` | `T2` | Mutating CLI has no `--dry-run` preview. | Support `--dry-run` outputting planned diff/manifest on mutating commands. |
| `CLI-097` | `T1` | `--dry-run` still modifies files, dirs, locks, or remote state. | Guarantee zero intended side effects during `--dry-run` (tested in CI). |
| `CLI-098` | `T1` | Destructive operations run without confirmation or guardrails. | Require TTY confirmation or explicit `--yes`/`--force` for destructive ops. |
| `CLI-099` | `T2` | `--force` has inconsistent, overly broad meaning. | Document exact single safety guard `--force` bypasses per command. |
| `CLI-100` | `T1` | Mid-operation crash leaves half-written corrupted files. | Use temp-file-in-target-parent + `fsync` + atomic `os.replace`. |
| `CLI-101` | `T2` | Partial/completed runs do not report which steps succeeded. | Emit structured summary of completed, skipped, and failed items. |
| `CLI-102` | `T1` | Concurrent CLI invocations corrupt shared files/state. | Acquire OS advisory locks (`flock`/`LockFileEx`) or atomic `O_CREAT\|O_EXCL` locks. |
| `CLI-103` | `T1` | Crash leaves permanent stale lock blocking future runs. | Store `{pid, hostname, started_at, cmd}` in lock; prefer kernel-released `flock` or validated stale recovery. |
| `CLI-104` | `T1` | Concurrent runs clobber each other's output destination. | Lock shared outputs, use unique run dirs, or enforce explicit conflict policy. |
| `CLI-105` | `T1` | `Ctrl+C` leaves orphan child processes running. | Isolate children in process groups (`setpgid`) / Windows Job Objects and terminate group. |
| `CLI-106` | `T1` | Cleanup handler hangs indefinitely after `Ctrl+C`. | Enforce strict cleanup deadline (3–5s) + 2nd `Ctrl+C` immediate force-abort (exit `130`). |
| `CLI-107` | `T2` | CLI blindly retries permanent 4xx errors. | Retry ONLY transient network/429/5xx failures with bounded exponential backoff + jitter. |
| `CLI-108` | `T2` | Parallel workers produce garbled interleaved terminal output. | Serialize all progress/log writes through one synchronized presenter channel. |
| `CLI-109` | `T2` | Interrupted multi-step workflow cannot recover cleanly. | Persist atomic step state in XDG state dir for `--resume` or idempotent rerun. |
| `CLI-110` | `T2` | Resulting state of operations is not inspectable. | Provide read-only `status` / `inspect` commands for managed resources. |

## 8. Filesystem & Path Handling
*Governing Specification:* `references/09-filesystem-paths-and-security.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-111` | `T1` | Relative paths resolve against the wrong base directory. | Document and enforce explicit base rules (CWD for CLI args, config dir/project root for config paths). |
| `CLI-112` | `T2` | CLI breaks unless launched directly from project root. | Discover project root by walking upward to project markers + support `--cwd`/`-C`. |
| `CLI-113` | `T1` | Paths containing spaces break argument or subprocess handling. | Use path objects and argument arrays exclusively; test spaces in CI. |
| `CLI-114` | `T2` | Non-ASCII / Unicode paths fail. | Use UTF-8 path handling and test Unicode (Arabic/CJK/emoji) filenames. |
| `CLI-115` | `T2` | Absolute and relative paths behave inconsistently. | Normalize and validate both forms through one path resolver. |
| `CLI-116` | `T1` | Filenames starting with `-` are parsed as flags. | Honor `--` separator internally and when invoking child tools. |
| `CLI-117` | `T1` | Existing user files are silently overwritten. | Enforce explicit overwrite policy (fail/prompt unless `--force` or designated generated dir). |
| `CLI-118` | `T1` | Failed writes leave truncated/corrupt files. | Always write via temp file in same directory + `fsync` + atomic rename. |
| `CLI-119` | `T1` | Temp files use predictable hardcoded paths (`/tmp/app.tmp`). | Use secure random temp APIs (`mkstemp`/`NamedTemporaryFile`) in `target.parent`. |
| `CLI-120` | `T2` | Temp files leak after success or failure. | Unlink temp files unconditionally inside `finally` cleanup blocks. |
| `CLI-121` | `T1` | Symlinks allow reading/writing outside project root. | Enforce path confinement using `O_NOFOLLOW`/`dir_fd`/`os.Root`/`cap-std`. |
| `CLI-122` | `T1` | TOCTOU symlink race between path validation and file open. | Avoid check-then-open on strings; use descriptor-pinned `openat`/`os.Root` APIs. |
| `CLI-123` | `T1` | Recursive scans/deletes silently follow symlinks into loops or outside dirs. | Default to `follow_symlinks=False` with explicit opt-in and cycle protection. |
| `CLI-124` | `T2` | Recursive operations scan `.git`, `node_modules`, `.venv`, etc. | Apply explicit boundary and ignore/exclusion rules. |
| `CLI-125` | `T2` | Atomic replacement wipes original file permissions/execute bit. | Capture existing `st_mode` and apply via `fchmod` before `os.replace`. |
| `CLI-126` | `T1` | Sensitive output/credential files are created world-readable. | Create sensitive files with `0o600` (POSIX) or private user ACL (Windows) at creation time. |
| `CLI-127` | `T2` | Read-only directories trigger raw tracebacks. | Catch `EACCES`/`EROFS` and emit actionable permission error (exit `6`). |
| `CLI-128` | `T2` | CLI assumes case-sensitive filesystem everywhere. | Test case-insensitive collisions (macOS APFS / Windows NTFS). |
| `CLI-129` | `T1` | `os.replace`/`rename` crashes with `EXDEV` across mount points. | Create temp files in `target.parent` or implement safe copy+fsync+replace fallback. |
| `CLI-130` | `T2` | Unusual filenames (newlines, quotes, tabs) break parsing/listing. | Pass structured lists internally; support `--json` and NUL-delimited `--print0`. |

## 9. Security & Sensitive Information
*Governing Specification:* `references/09-filesystem-paths-and-security.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-131` | `T1` | Passwords/API tokens accepted via ordinary CLI flags (`argv`). | Ban secrets in `argv`; use `--token-stdin`, `--token-file` (0600), OS Keychain, or echo-off prompt. |
| `CLI-132` | `T1` | API keys/tokens leak into logs or `stderr`. | Pass all log/error sinks through central `SecretRedactor`. |
| `CLI-133` | `T1` | `--debug` dumps raw environment variables containing secrets. | Redact sensitive keys (`*TOKEN*`, `*SECRET*`, `*KEY*`, `*PASSWORD*`) in debug dumps. |
| `CLI-134` | `T1` | Credentials stored in plaintext config with default permissions. | Store credentials in OS Keychain or dedicated `0o600` credential store, never repo config. |
| `CLI-135` | `T1` | Crash reports capture tokens or private project data. | Sanitize crash dumps and require explicit user review before sharing. |
| `CLI-136` | `T1` | Environment variables treated as universally secure secret vault. | Recognize env inheritance/proc exposure risks; prefer keychain/stdin/cred helpers. |
| `CLI-137` | `T1` | Subprocesses inherit the entire parent environment blindly. | Construct explicit minimal allowlisted `env` dicts for subprocesses/plugins. |
| `CLI-138` | `T1` | User input is interpolated into a shell command string. | Eliminate shell interpretation; pass argument arrays exclusively. |
| `CLI-139` | `T1` | `shell=True` used unnecessarily in Python `subprocess`. | Mandate `shell=False` with sequence args + `--` before untrusted positionals. |
| `CLI-140` | `T1` | Untrusted input passed to `eval`/`exec`/dynamic code execution. | Ban `eval`/`exec` on user/config data; use safe parsers (`json`/`tomllib`/`ast.literal_eval`). |
| `CLI-141` | `T1` | User-supplied paths escape restricted workspace. | Enforce `openat`/`os.Root`/confinement checks and block Windows reserved device names. |
| `CLI-142` | `T1` | Archive extraction vulnerable to Zip-Slip / Tar-Slip / zip bombs. | Validate every archive member path, link target, and cumulative byte budget before extracting. |
| `CLI-143` | `T1` | CLI demands `sudo`/Administrator privileges unnecessarily. | Operate with least privilege in user XDG/workspace directories. |
| `CLI-144` | `T1` | Buggy path resolution allows deleting `/`, `$HOME`, or wrong directories. | Enforce hard deletion boundary checks and explicit scope confirmation. |
| `CLI-145` | `T1` | CLI silently downloads and executes remote scripts/code. | Require explicit trust policy, HTTPS, and cryptographic verification. |
| `CLI-146` | `T1` | Self-updater installs unverified packages/binaries. | Verify SHA-256 checksums + cryptographic signatures (cosign/GPG/SLSA) before swap. |
| `CLI-147` | `T2` | Hidden telemetry collects user data without consent. | Document clearly, honor `DO_NOT_TRACK=1`, default opt-in or transparent opt-out. |
| `CLI-148` | `T1` | Untrusted repository config executes arbitrary shell hooks automatically. | Enforce trust boundary requiring explicit user approval before running repo-defined commands. |
| `CLI-149` | `T1` | Debug logs or temp files expose sensitive workspace data. | Restrict debug log files to `0o600` with bounded retention/cleanup. |

## 10. Configuration Management
*Governing Specification:* `references/10-configuration-diagnostics-and-state.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-150` | `T2` | Configuration loading is scattered ad-hoc across commands. | Centralize in one `ConfigLoader` shared by the entire CLI. |
| `CLI-151` | `T2` | Configuration precedence is undocumented. | Document strict priority: CLI Flags > Env Vars > Project Config > User Config > System > Defaults. |
| `CLI-152` | `T2` | Env vars or config silently override explicit CLI flags. | Ensure explicit CLI flags ALWAYS take highest precedence. |
| `CLI-153` | `T2` | User cannot see effective resolved configuration. | Ship `config show --effective` displaying value + provenance source. |
| `CLI-154` | `T1` | Invalid config is only discovered halfway through mutating work. | Parse and schema-validate full configuration before side effects begin. |
| `CLI-155` | `T2` | Missing optional config causes unexplained crash. | Use safe built-in defaults or print clear `init` setup guidance. |
| `CLI-156` | `T2` | Config files get written into random current working directories. | Write user config to XDG/OS config dir and project config only to verified project root. |
| `CLI-157` | `T2` | User preferences and shared project settings are mixed in one file. | Strictly separate team project config from personal user config. |
| `CLI-158` | `T2` | Config format lacks schema versioning. | Include `schema_version` field for clean evolution. |
| `CLI-159` | `T2` | Upgrades silently break older config files. | Preserve backward compatibility or ship atomic `config migrate`. |
| `CLI-160` | `T1` | Config edits write directly without backup or atomicity. | Back up existing config and write updates atomically. |
| `CLI-161` | `T2` | Unknown/misspelled config keys are silently ignored. | Reject unknown keys (or warn loudly with closest-key suggestion) via strict schema. |
| `CLI-162` | `T2` | Config accepts inconsistent types (`"false"` treated as truthy). | Validate strict booleans, numbers, arrays, paths, and enums. |
| `CLI-163` | `T2` | Commands load/refresh config inconsistently. | Load immutable `ResolvedConfig` once per invocation inside `OperationContext`. |
| `CLI-164` | `T1` | `config show` prints plaintext credentials. | Redact all secret fields automatically in every config inspection view. |
| `CLI-165` | `T2` | Standard env vars are ignored in favor of proprietary ones. | Honor `NO_COLOR`, `FORCE_COLOR`, `EDITOR`, `PAGER`, `HTTP_PROXY`, `TMPDIR`, `CI`, `XDG_*`. |

## 11. Terminal Design, Accessibility & Output Formatting
*Governing Specification:* `references/05-streams-output-volume-and-terminal-ui.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-166` | `T2` | Unicode symbols/boxes render as mojibake on legacy terminals. | Detect terminal encoding and fall back cleanly to ASCII (`[OK]`, `-`, `...`). |
| `CLI-167` | `T2` | Meaning/status is communicated by color alone. | Pair every color cue with explicit text labels or symbols. |
| `CLI-168` | `T2` | Output becomes unreadable in narrow terminals (`40–60` cols). | Wrap text cleanly or switch to stacked layout below narrow width threshold. |
| `CLI-169` | `T2` | Tables assume hardcoded 120-column width. | Read real terminal columns (`COLUMNS` / `get_terminal_size`) dynamically. |
| `CLI-170` | `T2` | Long file paths blow up table alignment. | Apply readable middle-truncation (`src/.../file.py`) in TTY tables; keep full path in `--plain`/`--json`. |
| `CLI-171` | `T2` | Progress bars overwrite or corrupt normal data lines. | Keep progress exclusively on `stderr` and clear line cleanly before final summary. |
| `CLI-172` | `T2` | Rich/formatter detects wrong width in redirected/CI environments. | Configure console width explicitly and bypass Rich for machine output. |
| `CLI-173` | `T2` | Color output ignores `NO_COLOR`. | Check non-empty `NO_COLOR` in central `TerminalCapabilities` resolver. |
| `CLI-174` | `T3` | Everything is brightly colored so nothing stands out. | Use restrained 4-level semantic palette (muted/default/accent/status). |
| `CLI-175` | `T3` | Icons/prefixes vary randomly across commands. | Standardize one small visual vocabulary CLI-wide. |
| `CLI-176` | `T2` | Tables have no plain-text machine-friendly mode. | Support `--plain` (TSV/newline) alongside `--json`/`--ndjson`. |
| `CLI-177` | `T1` | CLI crashes with `UnicodeEncodeError` on non-UTF-8 stdout. | Handle encoding gracefully (UTF-8 explicit on files; safe fallback/replacement on non-UTF-8 TTY). |
| `CLI-178` | `T3` | Dates and units vary across commands. | Standardize human display units and ISO-8601 UTC machine formats. |
| `CLI-179` | `T2` | Output is hostile to terminal screen readers. | Avoid visual-only ASCII art; ensure `--plain` and `NO_COLOR` read linearly. |
| `CLI-180` | `T1` | Crash or `Ctrl+C` leaves cursor hidden, raw mode stuck, or alt-screen active. | Guarantee `\x1b[?25h\x1b[0m\x1b[?1049l` + `termios` restore in `finally` & signal handlers. |

## 12. OS & Shell Compatibility
*Governing Specification:* `references/11-portability-performance-and-distribution.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-181` | `T2` | CLI only works on Linux due to untested OS assumptions. | Declare supported OS matrix and run CI across Linux, macOS, and Windows. |
| `CLI-182` | `T1` | Windows paths break because of hardcoded `/` string joins. | Use standard library path objects (`pathlib`, `filepath`, `PathBuf`) exclusively. |
| `CLI-183` | `T2` | POSIX `chmod` permissions assumed to secure files on Windows. | Encapsulate private permissions using POSIX modes on Unix and NTFS ACLs/DPAPI on Windows. |
| `CLI-184` | `T2` | Windows quoting breaks under PowerShell or CMD. | Avoid shell strings; test argument quoting explicitly in both PowerShell and CMD. |
| `CLI-185` | `T2` | Application logic assumes Bash-specific globbing or syntax. | Do not depend on shell expansion internally; handle literal globs on Windows cleanly. |
| `CLI-186` | `T2` | External executable paths hardcoded (`/usr/bin/git`). | Resolve executables via `shutil.which` / `exec.LookPath` respecting `PATHEXT`. |
| `CLI-187` | `T2` | Case-only filename collisions break on macOS/Windows. | Avoid generating case-colliding filenames; test case-insensitive filesystems. |
| `CLI-188` | `T2` | `CRLF` vs `LF` line endings break parsing or diffs. | Normalize line endings on read and specify explicit `newline` on write. |
| `CLI-189` | `T2` | Signal handling crashes on Windows (`SIGPIPE`/`SIGKILL` missing). | Guard POSIX-only signal registrations behind platform abstractions. |
| `CLI-190` | `T2` | Unix-only syscalls (`fcntl`, `pty`, `termios`) crash on Windows import. | Isolate OS-specific primitives behind `infrastructure/` adapters with Windows equivalents. |
| `CLI-191` | `T1` | File I/O depends on machine locale encoding (Windows CP1252 bug). | Always pass explicit `encoding="utf-8"` on every text file open. |
| `CLI-192` | `T1` | Installed entry point/shim is broken even though `python main.py` works. | Test the actual packaged/installed executable in E2E CI. |
| `CLI-193` | `T2` | Wrapper shell scripts assume wrong interpreter or Bashisms under `/bin/sh`. | Use explicit portable shebang (`#!/usr/bin/env ...`) and POSIX sh or native binary. |
| `CLI-194` | `T2` | CLI breaks when installed in a directory containing spaces. | Test installed executable inside a path with spaces. |
| `CLI-195` | `T2` | Code assumes one specific terminal emulator (e.g. iTerm2/Kitty). | Detect capabilities (`TERM`, `COLORTERM`, `isatty`) with clean fallbacks. |

## 13. Performance & Long-Running Commands
*Governing Specification:* `references/11-portability-performance-and-distribution.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-196` | `T2` | Slow startup because every command and heavy SDK imports eagerly. | Use lazy subcommand and dependency imports (`--help` < 100 ms). |
| `CLI-197` | `T2` | `--help` or `--version` initializes databases or network clients. | Short-circuit `--help`/`--version` before app/DB/network bootstrap. |
| `CLI-198` | `T1` | Large files load completely into memory causing OOM. | Stream files line-by-line or chunk-by-chunk with O(1) memory. |
| `CLI-199` | `T2` | Huge collections buffer/render without pagination or streaming. | Support `--limit`/`--offset` and streaming `--ndjson`. |
| `CLI-200` | `T1` | Remote calls lack separate connection and read timeouts. | Configure explicit connect + read timeouts on all HTTP/RPC clients. |
| `CLI-201` | `T2` | Progress bars show meaningless indeterminate flicker when totals are known. | Display real counts, bytes, or named stages when determinable. |
| `CLI-202` | `T2` | Progress hits 100% before verification/commit/fsync finishes. | Reserve final progress phase for commit/finalization. |
| `CLI-203` | `T2` | Slow opaque step makes CLI appear frozen. | Print active stage label and elapsed heartbeat on `stderr`. |
| `CLI-204` | `T1` | Unbounded parallel tasks exhaust file descriptors or rate limits. | Bound worker concurrency (`--concurrency`) with safe defaults. |
| `CLI-205` | `T1` | Subprocess `stdout=PIPE`/`stderr=PIPE` deadlocks on full 64 KiB buffer. | Drain both pipes concurrently via `communicate()` or dedicated reader threads. |
| `CLI-206` | `T1` | Child processes outlive parent exit as orphans. | Use process-group teardown / Windows Job Objects on exit/cancel. |
| `CLI-207` | `T2` | Aggressive tight retry loops hammer failing external services. | Apply capped exponential backoff + jitter and honor `Retry-After`. |
| `CLI-208` | `T2` | Local commands fail when offline due to unnecessary network calls. | Keep local operations strictly offline; gate network features behind `--offline` awareness. |
| `CLI-209` | `T2` | Batch network failures hide which remote items failed. | Report exact failed targets, error reasons, and exit `5` on partial failure. |
| `CLI-210` | `T3` | Repeated runs recompute unchanged expensive work. | Cache local derived results in `$XDG_CACHE_HOME` with `--no-cache` override. |

## 14. Installation, Upgrades & Release Management
*Governing Specification:* `references/11-portability-performance-and-distribution.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-211` | `T2` | Installation docs omit prerequisites or verification step. | Document prerequisites, OS-native install commands, and `tool --version && tool doctor`. |
| `CLI-212` | `T2` | Uninstallation leaves undocumented state/config remnants. | Document clean uninstall including XDG config/data/cache paths. |
| `CLI-213` | `T2` | Installer scatters files across unpredictable directories. | Follow XDG / OS standard paths strictly. |
| `CLI-214` | `T2` | Multiple installation methods conflict silently in `PATH`. | Define supported channels and detect duplicate binaries in `doctor`. |
| `CLI-215` | `T3` | Users cannot install or pin a specific version. | Support SemVer-pinned installs across release channels. |
| `CLI-216` | `T1` | Built-in self-updater overwrites package-manager-managed binaries. | Detect Homebrew/apt/winget/pipx/uv installs and instruct users to upgrade via manager. |
| `CLI-217` | `T1` | In-place update corrupts an actively executing CLI binary. | Swap updated binaries atomically (rename running `.exe` on Windows first). |
| `CLI-218` | `T2` | Upgrades break existing user/project configs. | Version config schema and provide automatic/explicit backward-safe migration. |
| `CLI-219` | `T2` | Users cannot inspect installed version and build details. | Provide `--version` (clean SemVer) and detailed build/runtime info in `doctor`. |
| `CLI-220` | `T2` | No diagnostic report exists for bug reports. | Provide `tool doctor` (with `--json` and redacted secrets). |
| `CLI-221` | `T1` | Packaged wheel/archive misses bundled templates, schemas, or assets. | Test packaged distribution artifacts outside the git source tree in CI. |
| `CLI-222` | `T2` | Shell completion files are omitted or never updated. | Generate completions from registry and ship them with packages. |
| `CLI-223` | `T1` | Release artifacts lack integrity verification. | Publish SHA-256 checksums and cryptographic signatures (cosign/SLSA/GPG). |
| `CLI-224` | `T2` | Breaking CLI changes ship without deprecation warnings. | Follow SemVer deprecation window with `stderr` warning + replacement. |
| `CLI-225` | `T2` | Release docs disagree with actual shipped commands/flags. | Gate releases on automated registry-to-docs parity checks. |

## 15. Extensibility & Internal Architecture
*Governing Specification:* `references/02-command-architecture-and-extensibility.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-226` | `T2` | All commands live in one giant monolithic file. | Split into modular `cli/commands/`, `application/`, and `infrastructure/`. |
| `CLI-227` | `T2` | Argument parsing, business logic, and terminal printing are tightly coupled. | Enforce 4-layer separation (`Adapter -> Porcelain -> Plumbing -> Presenter`). |
| `CLI-228` | `T2` | A command reaches directly into unrelated internal subsystems. | Mediate through typed application use cases and `OperationContext`. |
| `CLI-229` | `T2` | Global options are copy-pasted across every command. | Define reusable shared options in one central module. |
| `CLI-230` | `T2` | Commands read configuration through different ad-hoc mechanisms. | Inject one immutable `ResolvedConfig` via shared `ConfigLoader`. |
| `CLI-231` | `T2` | Commands configure competing loggers. | Use one centralized logger routing strictly to `stderr` / log file with redaction. |
| `CLI-232` | `T2` | Adding a new command requires editing 6 unrelated files. | Use declarative registration into one `CommandRegistry`. |
| `CLI-233` | `T1` | Plugins silently shadow or collide with built-in commands. | Enforce built-in precedence, detect collisions, and namespace extensions. |
| `CLI-234` | `T1` | One broken plugin crashes the entire CLI (including `--help`/`doctor`). | Isolate plugin discovery/loading inside per-plugin error boundaries. |
| `CLI-235` | `T1` | Plugins receive full unrestricted environment and credentials. | Pass least-privilege allowlisted env and scoped workspace capabilities. |
| `CLI-236` | `T2` | Hooks execute in nondeterministic filesystem order. | Sort hooks deterministically by `(priority, tier, lexical_name)`. |
| `CLI-237` | `T1` | Hooks recursively trigger themselves into an infinite fork bomb. | Track `<APP>_HOOK_DEPTH` and `<APP>_ACTIVE_HOOKS` to block cycles/excess depth. |
| `CLI-238` | `T1` | Hooks have no timeout or clear failure policy. | Require per-hook timeout, process-group kill, and explicit `fail-fast`/`warn-continue` policy. |
| `CLI-239` | `T2` | Commands cannot be unit-tested without bootstrapping entire app/TTY. | Keep Plumbing primitives pure and inject I/O/filesystem/network interfaces. |
| `CLI-240` | `T2` | Shared behaviors (dry-run, JSON, errors) drift slightly across modules. | Centralize cross-cutting policies in shared middleware/presenters and test uniformly. |

## 16. Testing & Quality Assurance
*Governing Specification:* `references/14-audit-gates-and-verification.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-241` | `T1` | Tests call internal Python/Go functions only, never the CLI entry point. | Invoke the real CLI entry point / installed binary in CLI & E2E tests. |
| `CLI-242` | `T2` | Argument parsing edge cases go untested. | Test valid, invalid, conflicting, repeated, `--`, and boundary values. |
| `CLI-243` | `T2` | Help output is untested. | Assert exit 0, `stdout` routing, examples, and ANSI-free redirected help. |
| `CLI-244` | `T1` | Exit codes are never asserted in tests. | Assert exact numeric exit codes for both success and every failure class. |
| `CLI-245` | `T1` | `stdout` and `stderr` are merged instead of asserted separately. | Capture and assert `stdout` and `stderr` independently in every CLI test. |
| `CLI-246` | `T2` | CLI is only tested interactively. | Test redirected streams, closed stdin, `CI=true`, and `--no-input`. |
| `CLI-247` | `T2` | Interactive TTY behavior is never tested. | Use pseudo-terminals (`pty`/pexpect) to verify prompts, colors, and pagers. |
| `CLI-248` | `T2` | Color controls (`NO_COLOR`, `FORCE_COLOR`, redirected) are untested. | Test full color precedence matrix with clean controlled env vars. |
| `CLI-249` | `T2` | Narrow and wide terminal dimensions are untested. | Test `COLUMNS=40` and `COLUMNS=140` layouts. |
| `CLI-250` | `T1` | `Ctrl+C` interruption and cleanup are untested. | Send real `SIGINT` in tests and verify cleanup, cursor restore, and exit `130`. |
| `CLI-251` | `T1` | Broken pipe (`\| head -n 1`) is untested. | Run large-output pipe truncation test asserting zero tracebacks. |
| `CLI-252` | `T2` | Hostile paths (spaces, Unicode, `-dash`, newlines) are untested. | Include hostile filename fixtures in integration tests. |
| `CLI-253` | `T2` | Permission failures (`000` / read-only dir) are untested. | Test inaccessible files/dirs asserting exit `6` and readable errors. |
| `CLI-254` | `T1` | Symlinks and path traversal attacks are untested. | Test `../` escapes, outside symlinks, and Zip-Slip fixtures. |
| `CLI-255` | `T2` | Network timeouts and offline failures are untested. | Test simulated timeouts, 429/503 retries, and 4xx non-retry behavior. |
| `CLI-256` | `T1` | Concurrent CLI executions are untested. | Spawn parallel instances against shared workspace asserting zero corruption. |
| `CLI-257` | `T2` | Interrupted retry/resume paths are untested. | Simulate mid-batch failure and verify clean `--resume` / idempotent rerun. |
| `CLI-258` | `T2` | Large inputs/outputs (5,000+ items / big files) are untested. | Run volume/pagination/streaming tests checking memory & truncation. |
| `CLI-259` | `T2` | Documentation examples are never executed. | Run executable doc-example tests in CI. |
| `CLI-260` | `T1` | Only editable source checkout is tested, never the built package. | Install built wheel/binary into clean venv/container for E2E CI. |
| `CLI-261` | `T2` | macOS/Windows behavior is assumed from Linux tests. | Run cross-platform CI matrix (Linux + macOS + Windows). |
| `CLI-262` | `T1` | Tests read/mutate the developer's real `$HOME` or config. | Isolate `HOME`, `XDG_*`, and working dir per test using temp dirs. |
| `CLI-263` | `T1` | Tests touch real production credentials or databases. | Use isolated fixtures and local fakes/stubs exclusively. |
| `CLI-264` | `T2` | Tests assert only stdout text without checking real filesystem effects. | Inspect created, modified, deleted files, modes, and leftover temp files. |
| `CLI-265` | `T2` | Tests cover only the happy path. | Cover empty, invalid, partial, interrupted, permission, and error paths. |
| `CLI-266` | `T2` | Help text and reference docs silently diverge over time. | Run CI consistency gate diffing generated docs against live registry. |

## 17. Advanced CLI Diagnostics, Completions & State
*Governing Specification:* `references/10-configuration-diagnostics-and-state.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-267` | `T2` | Shell completions suggest nonexistent commands. | Generate completion scripts directly from the live `CommandRegistry`. |
| `CLI-268` | `T2` | Completions ignore command-specific flags and enums. | Emit subcommand options and closed value domains from parser metadata. |
| `CLI-269` | `T2` | Completion scripts go stale after CLI upgrades. | Bundle updated completions with packages and provide refresh command. |
| `CLI-270` | `T2` | No diagnostic command exists to troubleshoot user setups. | Provide `tool doctor` checking runtime, tools, config, and writable dirs. |
| `CLI-271` | `T2` | CLI cannot report which config file(s) it loaded. | Expose loaded paths and provenance via `config path` and `config show --effective`. |
| `CLI-272` | `T2` | Incompatible runtime/interpreter versions fail with obscure errors. | Validate runtime version bounds early and surface in `doctor`. |
| `CLI-273` | `T2` | Missing external executable throws raw `FileNotFoundError`. | Report exact missing binary name, purpose, and install remediation. |
| `CLI-274` | `T2` | CLI assumes every installed version of an external tool behaves identically. | Check external tool `--version` compatibility and warn/fail clearly. |
| `CLI-275` | `T2` | Missing optional dependency crashes unrelated commands. | Classify required vs optional dependencies with graceful degradation. |
| `CLI-276` | `T2` | Long-running operations cannot be inspected. | Provide `status` / progress metadata for active or resumable jobs. |
| `CLI-277` | `T2` | Command does not tell user where output files were saved. | Report exact generated output path(s) clearly on completion. |
| `CLI-278` | `T2` | No pre-flight readiness check exists for workspace/environment. | Provide `doctor` / `validate` pre-flight check. |
| `CLI-279` | `T2` | Multi-file commands emit files without explaining their relationships. | Print structured final artifact manifest summarizing roles and paths. |
| `CLI-280` | `T3` | Shell completion lacks dynamic resource names (projects/sessions/hooks). | Add fast (`<50 ms`, zero-network) `__complete` callback for local resources. |
| `CLI-281` | `T2` | Behavior depends on opaque machine-specific state. | Surface all active state/env/config sources in `doctor` and `config show --effective`. |
| `CLI-282` | `T2` | Command makes surprise hidden network calls. | Keep network calls explicit, documented, and gated by `--offline`. |
| `CLI-283` | `T2` | CLI cannot target an explicit project when multiple projects exist. | Support `--project <path>` / `--cwd` / `-C <dir>` explicitly. |
| `CLI-284` | `T2` | Missing project and corrupted/invalid project produce identical errors. | Return distinct errors (`E_PROJECT_NOT_FOUND` exit `3` vs `E_CONFIG_INVALID` exit `4`). |
| `CLI-285` | `T2` | Background daemon/worker processes have unmanaged lifecycles. | Track PID/logs in XDG state dir and ship `status`, `logs`, and `stop`. |
| `CLI-286` | `T2` | Multi-step batch cannot cancel cleanly between items. | Check cancellation token at every item boundary and persist resume journal. |

## 18. AI-Agent Era & Deep Systems Failure Modes (Beyond Standard Checklists)
*Governing Specification:* `references/01-principles-audiences-and-standards.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-287` | `T1` | AI coding agent allocates a PTY (`isatty() == true`), triggering blocking TUI menus or pagers. | Combine `CI`/agent env detection + `--no-input` + bounded defaults; never assume `isTTY` means interactive human. |
| `CLI-288` | `T2` | Spinner `\r` carriage-return redraws flood agent/CI logs with thousands of junk tokens. | Suppress `\r` animations whenever `CI`, `TERM=dumb`, `--no-input`, or `--json` is active. |
| `CLI-289` | `T2` | Unbounded JSON dump overflows AI agent context window with no pagination metadata. | Cap default output (or support `--limit`/`--fields`) and include `total`, `count`, `truncated`, `next_cursor`. |
| `CLI-290` | `T2` | Errors in `--json` mode still emit unstructured prose, forcing fragile regex parsing. | Emit structured JSON error envelope on `stderr` with `code`, `remediation`, `retryable`, and `input_echo`. |
| `CLI-291` | `T2` | Commands shell out to their own CLI binary (`subprocess.run(['tool', 'subcmd'])`), breaking debugging & cancellation. | Compose Tier 2/Tier 1 Plumbing services in-process using Command Pattern; never self-shell-out. |
| `CLI-292` | `T1` | Piped `stdin` + interactive confirmation reads `y/N` from `stdin`, corrupting piped data. | Read piped `stdin` fully first, then open controlling terminal (`/dev/tty` / `CONIN$`) for interactive confirm. |
| `CLI-293` | `T1` | Relative `$XDG_CONFIG_HOME` or `$XDG_CACHE_HOME` accepted instead of ignored. | Validate XDG env vars are absolute paths per XDG v0.8 spec; ignore relative values. |
| `CLI-294` | `T2` | Explicit `--help` prints to `stderr` instead of `stdout`, breaking `tool --help \| less`. | Route explicit `--help`/`-h` to `stdout` (exit `0`) and usage errors to `stderr` (exit `2`). |
| `CLI-295` | `T2` | `NO_COLOR=""` (empty string) mistakenly disables color. | Follow `no-color.org`: ONLY a **non-empty** `NO_COLOR` disables color. |
| `CLI-296` | `T2` | `NO_COLOR` vs `FORCE_COLOR` conflict behaves inconsistently across commands. | Enforce one documented precedence table in a single `TerminalCapabilities` resolver. |
| `CLI-297` | `T1` | Windows reserved device names (`CON`, `NUL`, `COM1`, `LPT1`) allowed as user filenames. | Reject Windows reserved device stems in path validation across platforms. |
| `CLI-298` | `T1` | Atomic write skips closing file handle before `os.replace`, crashing on Windows. | Flush, `fsync`, and close temp file BEFORE calling `os.replace`. |
| `CLI-299` | `T2` | Atomic write skips parent-directory `fsync` on POSIX, risking lost directory entry on power loss. | Perform parent-directory `fsync` on POSIX for critical registries/state. |
| `CLI-300` | `T1` | Secret file created with default umask then `chmod 600` (brief world-readable race window). | Create with `0o600` atomically at `os.open` / `mkstemp` time before writing secret bytes. |
| `CLI-301` | `T1` | Naive `if not lock.exists(): lock.write(...)` lockfile suffers TOCTOU race. | Use `flock`/`LockFileEx` or atomic `O_CREAT \| O_EXCL` file creation. |
| `CLI-302` | `T1` | Stale-lock cleanup blindly deletes lock after timeout while another slow process still runs. | Validate hostname + PID liveness + process start-time (or rely on OS-released `flock`). |
| `CLI-303` | `T2` | CLI allocates custom exit codes inside `126–165`, colliding with shell & POSIX signal codes. | Keep application exit codes in `1–63` (ideally `1–15`), never `126–165`. |
| `CLI-304` | `T2` | Python restores `signal.SIG_DFL` for `SIGPIPE` globally, killing process abruptly on closed network sockets. | Catch `BrokenPipeError` at `stdout` CLI boundary rather than globally resetting `SIGPIPE`. |
| `CLI-305` | `T2` | Overly verbose `--help` (>100 lines) degrades human scanning and AI-agent flag accuracy. | Keep default per-command `--help` under ~50 lines; link `--help --all` for exhaustive docs. |
| `CLI-306` | `T2` | No machine-readable CLI schema/introspection exists for agents, IDEs, or doc generators. | Provide `tool schema` or `--help-json` generated directly from `CommandRegistry`. |
| `CLI-307` | `T2` | `--yes` skips some confirmation prompts while still hanging on a secondary prompt. | Guarantee `--yes` skips ALL routine confirmations consistently (explicit extra guard only if documented). |
| `CLI-308` | `T1` | Subprocess invoked without `--` before untrusted positional arg allows argument injection (e.g. `git diff --output=...`). | Insert `--` option terminator before all untrusted positional arguments in child calls. |
| `CLI-309` | `T2` | High-frequency `--limit` / pagination lacks deterministic sorting, causing duplicates/skips across pages. | Always enforce a deterministic tie-breaker sort key before slicing pages. |
| `CLI-310` | `T2` | T3 stylistic preferences enforced as P0 errors by automated linters/agents, causing churn. | Tag every rule with Policy Tier (`T1` Safety / `T2` Quality / `T3` Preference) and defer `T3` to project spec. |

## 19. Additional Deep Design, Safety & Observability Failure Modes (`CLI-311`–`CLI-325`)
*Governing Specifications:* `references/00-cli-contract-and-command-archetypes.md`, `references/02-command-architecture-and-extensibility.md`, `references/05-streams-output-volume-and-terminal-ui.md`, `references/08-reliability-signals-concurrency-and-recovery.md`

| ID | Tier | Common Failure Mode | Required Fix / Engineering Contract |
|---|---|---|---|
| `CLI-311` | `T1` | Auto-fix (`--fix`) silently applies semantics-changing or destructive rewrites alongside safe formatting fixes. | Separate `--check` (read-only), `--fix` (safe semantics-preserving only), and `--fix --unsafe-fixes` (explicit opt-in) with `--diff`/`--dry-run`. |
| `CLI-312` | `T2` | `--verbose` is overloaded to control *result count* (e.g. show all 100 files) instead of diagnostic depth. | Keep verbosity (`-q`/`-v`/`--debug` on `stderr`) strictly separate from data volume (`--limit`/`--all`/`-o` on `stdout`/file). |
| `CLI-313` | `T2` | List/array options set in config cannot be cleared or reset on a single CLI invocation. | Document append vs replace semantics and provide `--clear-<flag>` / `--no-default-<flag>` reset switches. |
| `CLI-314` | `T2` | Command shortcuts (subcommand aliases) duplicate rows in `--help`, clutter completions, or alias destructive commands. | Show `list (aliases: ls)` on one help line, validate alias collisions in registry, and never alias high-blast-radius destructive ops. |
| `CLI-315` | `T2` | Enabling `-v` unleashes third-party library debug noise (`urllib3`, `httpx`, `asyncio`) drowning app diagnostics. | Pin third-party loggers to `WARNING` at `-v` inside centralized logging setup; unlock only at `-vvv`/`--debug`. |
| `CLI-316` | `T3` | Complex planning/filtering commands offer no `--explain` / `--plan` view, forcing users to grep raw `--debug` traces. | Provide structured `--explain` / `--dry-run` output stating *why* targets/rules were selected. |
| `CLI-317` | `T1` | Passing `-` (`stdin`) for two arguments (`tool diff - -`) silently reads empty second stream or crashes. | Detect duplicate `-` stdin references during parsing and reject with exit `2`. |
| `CLI-318` | `T1` | Command unconditionally enters full-screen TUI mode even in pipes, CI, or AI-agent PTYs with no `--no-tui` fallback. | Gate alternate-screen TUIs strictly on interactive human TTY + provide `--no-tui` / `--json` parity. |
| `CLI-319` | `T2` | Output order fluctuates across runs due to unsorted maps/sets or filesystem `readdir()` order. | Enforce deterministic sort keys and stable JSON/artifact ordering (honoring `SOURCE_DATE_EPOCH` where relevant). |
| `CLI-320` | `T1` | Timeouts, lock waits, or retry budgets use wall-clock time (`time.time()`/`Date.now()`), breaking on NTP/DST jumps. | Measure all durations and deadlines strictly with a monotonic clock (`time.monotonic()`, `Instant::now()`). |
| `CLI-321` | `T2` | Machine output formats numbers/dates using OS locale (`1,5` comma decimals, localized month names). | Force locale-independent numeric formatting and ISO-8601 UTC timestamps in all machine formats & logs. |
| `CLI-322` | `T2` | Quality gates apply destructive/network rules blindly to read-only local commands, causing false positives. | Route rules conditionally via the 6-archetype Command Applicability Matrix (`references/00-cli-contract-and-command-archetypes.md`). |
| `CLI-323` | `T2` | Developers add commands/flags ad-hoc without evaluating toggles, shortcuts, volume caps, export, or non-TTY paths. | Run the 9-point Per-Command Pre-Design Checklist before writing any new command or flag. |
| `CLI-324` | `T2` | `--json` schema evolves with unannounced field renames/removals breaking downstream scripts and agents. | Include `schema_version`, make additive-only minor changes, and gate breaking schema shifts behind major versions. |
| `CLI-325` | `T2` | Config or state upgrade modifies on-disk format with no backup or downgrade safety note. | Version config/state schemas, back up atomically before migrating, and fail clearly when encountering a newer unsupported schema version. |
