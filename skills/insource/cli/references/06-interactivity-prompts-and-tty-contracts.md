# 06 — Interactivity, Prompts, Controlling Terminals & AI-Agent PTY Contracts

> **Worked Before/After Examples:** See `examples/03-interactivity-errors-and-agents.md` for concrete avoid-vs-prefer implementations, runtime proofs, and test assertions.

Covers **`CLI-067`–`CLI-077`** plus controlling-terminal dual-stream safety and AI-agent PTY defense.

The fastest way to break a CI pipeline or hang an AI coding agent is an unguarded `input("Continue? [y/N]: ")`. Conversely, skipping confirmation silently on destructive operations in scripts causes irreversible data loss.

---

## 1. The Interactivity Decision Tree (`CLI-067`–`CLI-070`)

NEVER decide interactivity using `sys.stdin.isatty()` alone! Modern CI runners and AI coding agents frequently run CLIs inside pseudo-terminals (PTYs). Evaluate interactivity in one shared `InteractionPolicy` helper:

```text
Is --no-input passed OR <APP>_NO_INPUT=1?
  ├── YES ──> NON-INTERACTIVE (hard ban on all prompts)
  └── NO  ──> Is CI=true / GITHUB_ACTIONS=true / TERM=dumb / known headless agent env set?
                ├── YES (and --input NOT explicitly forced) ──> NON-INTERACTIVE
                └── NO  ──> Is stdin a TTY?
                              ├── YES ──> INTERACTIVE (read prompts from stdin)
                              └── NO  ──> Is stdin piped data AND controlling terminal (/dev/tty or CONIN$) available?
                                            ├── YES (explicit interactive confirm needed) ──> CONTROLLING-TTY PROMPT
                                            └── NO  ──> NON-INTERACTIVE (fail fast with exact flag!)
```

### Non-Negotiable Interactivity Laws
1. **The Flag-Parity Law (`CLI-068`):** NEVER make an interactive prompt the ONLY way to supply a value or confirmation. Every prompt MUST have an equivalent CLI flag (or `--token-stdin` / config key) documented in `--help`.
2. **Flags Always Beat Prompts (`CLI-075`):** If the user already passed `--env prod` or `--yes`, NEVER re-ask for it interactively.
3. **Fail Fast Instead of Hanging (`CLI-070`):** When a required input or destructive confirmation is missing in non-interactive mode, exit immediately (exit code `2`) with the exact flag needed:
   ```text
   Error: Missing required confirmation for destructive operation 'mycli sessions purge'.
   Reason: Standard input is non-interactive (--no-input / pipe / CI).
   Suggested action: Re-run with '--yes' (or '--dry-run' first to preview).
   ```
4. **Uniform Root & Subcommand Behavior (`CLI-077`):** Every subcommand uses the same `PromptService` honoring global `--no-input`, `--yes`, and `--input`.

---

## 2. The Controlling Terminal Pattern (`/dev/tty` & `CONIN$`) (`[Platform Contract]`)

**The Subtle Pipe + Confirmation Bug:**
Suppose a user runs:
```bash
cat plan.json | mycli apply
```
Here, `stdin` (FD 0) carries the JSON payload! If `mycli apply` tries to read `"Proceed? [y/N]"` from `stdin`, it either reads bytes from `plan.json` (corrupting input!) or immediately hits EOF and aborts/hangs.

**Proper Architecture:**
- **Step 1:** Read the piped data completely from `stdin` (FD 0) first.
- **Step 2:** If confirmation is required and `--yes` was NOT passed:
  - In non-interactive mode (`--no-input` / `CI` / no controlling terminal): fail fast requiring `--yes`.
  - In interactive terminal with piped stdin: open the **controlling terminal directly** — `/dev/tty` on POSIX (Linux/macOS) or `CONIN$` on Windows — to read the user's `y/N` confirmation while writing the prompt text to `stderr` (or `/dev/tty` / `CONOUT$`).
  - Always close the controlling terminal handle cleanly in `finally`.

---

## 3. Prompt Safety, UX & Destructive Confirmations (`CLI-071`–`CLI-076`)

| Requirement | Engineering Contract |
|---|---|
| **Secret Input Echo Off (`CLI-071`)** | Always disable terminal echo for passwords, passphrases, and API keys (`getpass.getpass` in Python, `golang.org/x/term.ReadPassword`, `rpassword` in Rust). **NEVER** log or echo the secret back in error messages. |
| **Non-Interactive Destructive Policy (`CLI-072`)** | Destructive operations (`delete`, `purge`, `reset`, overwrite) MUST **refuse** to proceed in non-interactive mode unless the caller explicitly passed `--yes` (or `--force` where specifically scoped). Never silently default destructive prompts to "Yes" in scripts! |
| **Consistent `--yes` Semantics** | When `--yes` is passed, it skips **ALL** routine confirmation prompts in that invocation — never skip 2 prompts and hang on a 3rd. High-blast-radius irreversible ops (e.g., deleting a production DB) may require `--yes --confirm-name <target>` documented clearly in `--help`. |
| **Clear Consequences (`CLI-074`)** | Every confirmation prompt states **exact blast radius** (count, target path/resource, reversibility): `"Delete 14 cached sessions in .mycli/sessions (irreversible)? [y/N]"` — never vague `"Are you sure?"`. |
| **Default Safe Choice** | Destructive prompts ALWAYS default to **No (`[y/N]`)** on empty Enter. |
| **Clear Cancellation (`CLI-073`)** | Pressing `Ctrl+C`, `Esc`, or `Ctrl+D` (EOF) cancels immediately, prints `"Cancelled. No changes were made."` on `stderr`, restores terminal mode, and exits cleanly (`130` for `Ctrl+C` or documented cancel code). |
| **Grouped Prompts (`CLI-076`)** | When initializing multi-field config interactively, group related questions cleanly with sensible defaults shown in brackets, and support passing a file/flags (`--config-template`) for automation. |

---

## 4. The AI Coding Agent Execution Contract (2025–2026+) (`[Pattern]`)

AI agents invoke CLIs hundreds of times per session, often inside a PTY. Make your CLI natively agent-friendly without degrading human UX:
- **Explicit Agent Opt-In:** Document `--no-input --json --limit 20` prominently in the top 15 lines of `--help`.
- **No Unbounded Spinners or `\r` Spam:** When `CI`, `TERM=dumb`, `--no-input`, or `--json` is active, emit zero `\r` carriage-return redraw animations (which bloat agent transcripts with thousands of junk tokens).
- **Predictable Truncation:** Cap default list/search output and include `total`, `count`, `truncated`, and `next_command` so an agent knows whether to narrow filters instead of blindly blowing its context window.
- **Structured Error Echo:** When an agent passes an invalid flag or enum value in `--json` / non-TTY mode, return a JSON error on `stderr` echoing the invalid input, valid choices, and `retryable: false`.
