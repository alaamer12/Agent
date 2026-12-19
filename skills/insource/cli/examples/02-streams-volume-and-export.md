# Examples 02 — Stream Purity, Output Volume Control, `-o` Export & `SIGPIPE`

Before-and-after contrast pairs for `references/05-streams-output-volume-and-terminal-ui.md` and `references/11-portability-performance-and-distribution.md`. *Stack note: snippets are illustrative — Python is the worked example; the same contracts in TypeScript, Go, Rust and C# live in `references/12-stack-playbooks.md` and `examples/07-polyglot-same-contract.md`.*

---

## Example 2.1 — The "100 Files" Problem: Bounded TTY View + Built-In Atomic `-o` Export + Pure `--json`
**Rules:** `CLI-049`, `CLI-050`, `CLI-051`, `CLI-059`, `CLI-062`, `CLI-065`, `CLI-312` (`T1`/`T2`)
**Scenario:** `mycli docs search "auth"` finds **100 matching files**. A human runs it in a terminal, then wants all 100 saved to `matches.txt`, while a script runs `--json > matches.json`.

### ❌ BEFORE (Avoid — Mixed Streams, Terminal Flood, Pipe Workaround Corruption)
```python
from rich.console import Console
from rich.progress import track
import json

# BUG 1 (CLI-050/051): Default Console() writes progress & status directly to stdout!
console = Console()

def cmd_search(query: str, as_json: bool, verbose: bool):
    console.print(f"[cyan]Searching for '{query}'...[/cyan]")  # Pollutes stdout!
    matches = []
    for path in track(scan_files(), description="Scanning..."):  # Progress bar goes to stdout!
        if query in path.read_text():
            matches.append(str(path))

    # BUG 2 (CLI-059/312): Dumps all 100 (or 10,000) files unconditionally—OR abuses --verbose for count!
    if as_json:
        console.print_json(json.dumps(matches))  # BUG 3 (CLI-051): Rich wraps/colors JSON!
    else:
        for m in matches:
            print(m)
    # BUG 4 (CLI-065): No -o/--output flag -> user runs `mycli search auth > matches.txt`,
    # dragging "Searching..." and ANSI progress bar characters straight into matches.txt!
```

**Why It Breaks:**
- `mycli docs search "auth" --json > out.json` produces **corrupt, unparseable JSON** (`Searching for 'auth'...` + progress bar bytes prepended to stdout!).
- A human terminal gets flooded by 100–5,000 lines, pushing the top matches off scrollback; an AI agent blows its context window.
- Redirecting `> matches.txt` writes terminal spinner noise into the user's text file.

### ✅ AFTER (Preferred — Strict Dual Channels, Bounded Default 20, Built-In Atomic `-o` Export)
```python
import json, sys
from pathlib import Path
from rich.console import Console
from rich.table import Table

def render_search_results(
    all_matches: list[dict],
    *,
    fmt: str,              # "table" | "plain" | "json" | "ndjson"
    limit: int | None,     # default 20 on TTY, None when --all is passed
    output_path: Path | None,
    out_is_tty: bool,
    err_console: Console,  # ALWAYS Console(stderr=True)
    atomic_write_text,
) -> int:
    # Deterministic sort BEFORE slicing (CLI-309 / CLI-319)
    ordered = sorted(all_matches, key=lambda r: (r["path"], r["line"]))
    total = len(ordered)

    # 1. Explicit file export (-o): writes FULL (or explicitly --limited) set cleanly with 0 ANSI!
    if output_path is not None and str(output_path) != "-":
        sliced = ordered[:limit] if limit is not None else ordered
        payload = _serialize_clean(sliced, total=total, fmt=fmt)
        atomic_write_text(output_path, payload)
        err_console.print(f"Wrote {len(sliced)} of {total} matches to {output_path}")
        return 0

    # 2. Bounded display on TTY (default 20); pure machine formats stay strictly on stdout
    effective_limit = limit if limit is not None else (20 if out_is_tty and fmt == "table" else total)
    shown = ordered[:effective_limit]
    truncated = len(shown) < total

    if fmt == "json":
        # Bypass Rich completely -> guaranteed valid UTF-8 JSON on stdout!
        envelope = {
            "schema_version": "1",
            "count": len(shown),
            "total": total,
            "truncated": truncated,
            "results": shown,
        }
        sys.stdout.write(json.dumps(envelope, ensure_ascii=False) + "\n")
    elif fmt == "ndjson":
        for row in shown:
            sys.stdout.write(json.dumps(row, ensure_ascii=False) + "\n")
    elif fmt == "plain" or not out_is_tty:
        for row in shown:
            sys.stdout.write(f"{row['path']}:{row['line']}\t{row['snippet']}\n")
    else:
        if total == 0:
            err_console.print("No matching files found.")  # CLI-062: Never mysterious silence!
            return 0
        out_console = Console(stderr=False)
        table = Table(show_header=True, box=None, expand=False)
        table.add_column("Path", overflow="fold")
        table.add_column("Line", justify="right", no_wrap=True)
        table.add_column("Match", overflow="ellipsis")
        for row in shown:
            table.add_row(row["path"], str(row["line"]), row["snippet"])
        out_console.print(table)

    # Status footer goes strictly to stderr so stdout remains pure
    if truncated:
        err_console.print(
            f"Showing {len(shown)} of {total} matches. "
            f"Pass '--all', '--limit N', or '-o results.txt' to export all."
        )
    return 0
```

**Runtime Proof (100 Matches):**
```text
# 1. Human TTY
$ mycli docs search "auth"
stdout: <clean 20-row width-adapted table>
stderr: Showing 20 of 100 matches. Pass '--all', '--limit N', or '-o results.txt' to export all.
exit:   0

# 2. Built-in Export (no pipe workaround!)
$ mycli docs search "auth" -o matches.txt
stdout: <empty>
stderr: [██████████] 100/100 scanned
        Wrote 100 of 100 matches to matches.txt
file:   matches.txt contains 100 clean lines, 0 ANSI bytes, written atomically
exit:   0

# 3. Machine JSON Pipeline
$ mycli docs search "auth" --json --limit 10 > results.json
stdout (results.json): {"schema_version":"1","count":10,"total":100,"truncated":true,"results":[...]}
stderr:                Showing 10 of 100 matches. Pass '--all', '--limit N', or '-o results.txt' to export all.
exit:                  0
```

---

## Example 2.2 — `NO_COLOR` / `FORCE_COLOR` Precedence & Non-UTF-8 Fallback
**Rules:** `CLI-053`, `CLI-054`, `CLI-055`, `CLI-166`, `CLI-173`, `CLI-177`, `CLI-295`, `CLI-296` (`T1`/`T2`)

### ❌ BEFORE (Avoid — Ad-Hoc Checks, Empty `NO_COLOR=""` Bug & Windows `UnicodeEncodeError`)
```ts
// BUG 1 (CLI-295): `"NO_COLOR" in process.env` disables color even when NO_COLOR="" (empty)!
// BUG 2 (CLI-053): Checks stdout.isTTY for stderr output too!
// BUG 3 (CLI-166): Hardcodes Unicode checkmark '✓' which throws/mojibakes on CP1252 consoles!
const useColor = !("NO_COLOR" in process.env) && process.stdout.isTTY;
console.log(useColor ? "\x1b[32m✓ Done\x1b[0m" : "✓ Done");
```

### ✅ AFTER (Preferred — Per-Stream Capability Resolver + ASCII Fallback)
```ts
export type ColorFlag = "auto" | "always" | "never";

export interface StreamCaps {
  color: boolean;
  unicode: boolean;
  animations: boolean;
}

export function resolveStreamCaps(
  stream: NodeJS.WriteStream,
  opts: { colorFlag: ColorFlag; plain?: boolean; noInput?: boolean; env?: NodeJS.ProcessEnv }
): StreamCaps {
  const env = opts.env ?? process.env;
  const isTTY = Boolean(stream.isTTY);
  const isDumb = env.TERM === "dumb";
  const isCI = Boolean(env.CI && env.CI !== "0" && env.CI.toLowerCase() !== "false");

  let color: boolean;
  if (opts.plain || opts.colorFlag === "never") color = false;
  else if (opts.colorFlag === "always") color = true;
  else if (env.NO_COLOR && env.NO_COLOR.length > 0) color = false; // no-color.org: non-empty ONLY!
  else if (env.FORCE_COLOR && env.FORCE_COLOR.length > 0) color = true;
  else if (isDumb) color = false;
  else color = isTTY;

  const lang = `${env.LC_ALL ?? ""}${env.LC_CTYPE ?? ""}${env.LANG ?? ""}`.toLowerCase();
  const unicode = !opts.plain && (process.platform !== "win32" ? lang.includes("utf") : Boolean(env.WT_SESSION || env.TERM_PROGRAM));
  const animations = isTTY && !isDumb && !isCI && !opts.plain && !opts.noInput;
  return { color, unicode, animations };
}

export function formatOk(msg: string, caps: StreamCaps): string {
  const badge = caps.unicode ? "✓" : "[OK]";
  return caps.color ? `\x1b[32m${badge}\x1b[0m ${msg}` : `${badge} ${msg}`;
}
```

---

## Example 2.3 — Clean `SIGPIPE` / `BrokenPipeError` Handling (`| head -n 5`)
**Rules:** `CLI-063`, `CLI-304` (`T1`/`T2`)

### ❌ BEFORE (Avoid — Noisy Traceback OR Dangerous Global `SIG_DFL`)
```python
# BAD A: Uncaught BrokenPipeError prints ugly traceback and exits 120 when piped to `head`!
for item in range(100_000):
    print(item)

# BAD B (CLI-304): Restoring SIG_DFL globally kills the whole process abruptly on a closed HTTP socket!
import signal
signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # Do NOT do this if CLI uses sockets/cleanup!
```

### ✅ AFTER (Preferred — Boundary Catch + `devnull` Flush Redirect)
```python
import os, sys

def main(argv: list[str] | None = None) -> int:
    try:
        return dispatch(argv if argv is not None else sys.argv[1:])
    except BrokenPipeError:
        # Redirect stdout to devnull so Python's interpreter shutdown flush doesn't re-raise!
        devnull_fd = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(devnull_fd, sys.stdout.fileno())
        finally:
            os.close(devnull_fd)
        return 0
```

**Verification Assertion:**
```python
def test_broken_pipe_clean(installed_bin):
    p1 = subprocess.Popen([installed_bin, "docs", "list", "--all", "--plain"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p2 = subprocess.Popen(["head", "-n", "1"], stdin=p1.stdout, stdout=subprocess.PIPE)
    p1.stdout.close()
    p2.communicate(timeout=5)
    _, err = p1.communicate(timeout=5)
    assert b"BrokenPipeError" not in err and b"Traceback" not in err
```
