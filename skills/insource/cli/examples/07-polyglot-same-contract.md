# Examples 07 — The Same Contract in Five Stacks (Polyglot)

Every contract in this skill is **stack-neutral**. The pairs in `01`–`06` use Python as the worked example because it is the
most verbose to get wrong; this file shows that the *same contract* is equally expressible — and equally strict — in
TypeScript/Node, Go, Rust and C#/.NET. Nothing here mandates a stack: pick the project's, and read the matching playbook in
`references/12-stack-playbooks.md` for the stack-specific footguns (lazy imports, EPIPE traps, `os.Root`, `cap-std`, NativeAOT).

*Standing note: the option names and APIs shown are illustrative, not a closed menu — a different parser, a hybrid, or an
unlisted approach is acceptable whenever it satisfies the contract (exact matching, symmetric toggles, validated bounds,
zero silent failures).*

---

## Contract A — Strict Parsing: symmetric toggles, bounded values, no silent typos

The contract: `--cache/--no-cache` pair (tri-state so config can be overridden per run) · `--limit N` must be `>= 1` ·
unknown flags and abbreviations are hard errors (exit `2`) · `--` ends option parsing.

### Python (`argparse`)
```python
import argparse

def positive_int(raw: str) -> int:
    val = int(raw)  # ValueError -> argparse reports it and exits 2
    if val < 1:
        raise argparse.ArgumentTypeError(f"--limit must be >= 1, got {val}")
    return val

parser = argparse.ArgumentParser(prog="mycli docs search", allow_abbrev=False)
parser.add_argument("--cache", action=argparse.BooleanOptionalAction, default=None,
                    help="override config cache setting for this run")
parser.add_argument("--limit", type=positive_int, default=20)
args = parser.parse_args()  # unknown flags / '--verb' abbreviation -> exit 2
```

### TypeScript (`node:util` `parseArgs`)
```ts
import { parseArgs } from "node:util";

const { values } = parseArgs({
  strict: true,               // unknown flags are hard errors
  allowNegative: true,        // '--limit -1' reaches our validator, not the parser
  options: {
    cache: { type: "boolean", default: undefined },  // undefined = "not set", config may fill in
    "no-cache": { type: "boolean" },
    limit: { type: "string", default: "20" },
  },
});
const limit = Number(values.limit);
if (!Number.isInteger(limit) || limit < 1) {
  process.stderr.write(`error: --limit must be an integer >= 1, got '${values.limit}'\n`);
  process.exit(2);
}
const cache = values.cache ?? !values["no-cache"];  // explicit flag wins; absent -> undefined for config
```

### Go (`kong` struct tags)
```go
type SearchCmd struct {
	Cache  *bool `kong:"optional" help:"override config cache setting"`
	NoCache bool  `kong:"optional" help:"disable cache for this run"`
	Limit  int   `kong:"optional,default='20',gt=0" help:"max results (>= 1)"`
	Query  string `kong:"arg" help:"search query"`
}
// kong validates gt=0 and rejects unknown flags before Run() is called;
// *bool stays nil when unset so config precedence can tell "absent" from "false".
```

### Rust (`clap` derive)
```rust
use clap::Parser;

#[derive(Parser)]
#[command(name = "mycli docs search", disable_help_flag = false)]
struct Args {
    /// Override config cache setting for this run
    #[arg(long, overrides_with = "no_cache")]
    cache: bool,
    /// Disable cache for this run
    #[arg(long)]
    no_cache: bool,
    /// Max results (>= 1)
    #[arg(long, default_value_t = 20, value_parser = clap::value_parser!(u32).range(1..))]
    limit: u32,
    query: String,
}
// clap rejects unknown flags/abbreviations and out-of-range values with exit code 2 by default.
```

### C# / .NET (`System.CommandLine`)
```csharp
var limitOption = new Option<int>("--limit", () => 20)
{
    Description = "Max results (>= 1)",
};
limitOption.Validators.Add(result =>
{
    if (result.GetValueOrDefault<int>() < 1)
        result.ErrorMessage = $"--limit must be >= 1, got {result.Tokens[^1].Value}";
});
var cacheOption = new Option<bool?>("--cache");          // null = unset -> config may fill in
var noCacheOption = new Option<bool>("--no-cache");
// The parser reports unknown options and validator failures as usage errors;
// map them to exit code 2 in the invocation pipeline.
```

**What stays identical across all five:** tri-state cache flag · validated lower bound · hard failure on typos · the same
exit-code contract. Only the syntax changes.

---

## Contract B — Clean `SIGPIPE`/`EPIPE` exit and bounded `Ctrl+C`

The contract: when downstream closes the pipe (`| head`), exit quietly (`0`, or `130`/`141` only if the project documents
signal-exact status) — never a traceback; `Ctrl+C` once cancels gracefully, twice forces exit `130` after bounded cleanup.

### Python
```python
def entrypoint() -> int:
    try:
        return run_cli(sys.argv[1:])
    except BrokenPipeError:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        os.close(devnull)
        return 0
    except KeyboardInterrupt:
        sys.stderr.write("\x1b[?25h\x1b[0m\nCancelled.\n")
        return 130
```

### TypeScript
```ts
process.stdout.on("error", (err: NodeJS.ErrnoException) => {
  if (err.code === "EPIPE") process.exit(0);  // downstream closed the pipe: quiet success
  throw err;
});
// SIGINT: first press aborts via AbortController + bounded force-exit timer,
// second press restores the cursor and exits 130 (see 12-stack-playbooks §3).
```

### Go
```go
// Go's default SIGPIPE behaviour already terminates quietly on a closed pipe —
// the contract work here is Context propagation, not pipe handling:
ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
defer stop()
// Pass ctx into every blocking call; on cancel, return and let main exit 130.
```

### Rust
```rust
use std::io::Write;

fn write_all_lines(out: &mut impl Write, lines: &[String]) -> std::io::Result<()> {
    for line in lines {
        match writeln!(out, "{line}") {
            Ok(()) => {}
            Err(e) if e.kind() == std::io::ErrorKind::BrokenPipe => return Ok(()), // quiet exit
            Err(e) => return Err(e),
        }
    }
    Ok(())
}
// Never bare `println!` in streaming commands — it panics on BrokenPipe.
```

### C# / .NET
```csharp
try
{
    await WriteOutputAsync(invocationContext, ct);
    return 0;
}
catch (IOException ex) when (ex.InnerException is SocketException { SocketErrorCode: SocketError.ConnectionReset })
{
    return 0;  // or detect EPIPE-equivalent per platform and exit quietly
}
// Cancellation flows through InvocationContext.GetCancellationToken().
```

---

## Reading this file

- The **contract** (left column of every reference table, every `T1` red line) is what must hold; the **syntax** is
  replaceable. When a snippet here and a project's stack idiom disagree, satisfy the contract in the project's idiom and
  record the choice in the CLI Contract Table (`references/00`).
- For per-stack footguns and fuller implementations: `references/12-stack-playbooks.md`.
- For the failure modes each stack falls into by default: `references/13-pitfalls-catalog.md` (grep heuristics per stack).
