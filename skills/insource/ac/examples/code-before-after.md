# Example: code, across paradigms

The same two moves in a [dynamically typed scripting language], a [structurally typed managed language], two
[compiled systems languages] and a [functional language]. The languages are **illustrative**: the move is
language-independent, and any other language, or a hybrid of these idioms, is equally valid (the mechanisms by language are in
`references/languages.md`). Every snippet below was compiled and run, and each *before*/*after* pair produced identical output.

In code, a concrete's reference to its owner is the import, call or type reference itself, and the compiler or type-checker
enforces it (`references/pattern.md`, rule 11); in docs the same obligation is an explicit `Owner:` link, checked by `verify.py refs`.

## 1 · Parallel branches on one vocabulary (AC-3)

Scanner: `repeated-vocabulary`: the options `high_risk`, `watch`, `clean` are branched on in several functions, and the concept (a risk level and its attributes) is defined nowhere. The move: one **vocabulary with per-option attributes** (the owner); callers become concretes that look an option up. The unknown-value fall-through is preserved on purpose, so behaviour is identical.

### TypeScript

**Before**
```typescript
export function labelBefore(level: string): string {
  switch (level) {
    case "high_risk": return "Needs review";
    case "watch":     return "Keep an eye on it";
    case "clean":     return "No action";
    default:          return "Unknown";
  }
}
export function colorBefore(level: string): string {
  switch (level) {
    case "high_risk": return "#d33";
    case "watch":     return "#e90";
    case "clean":     return "#2a2";
    default:          return "#999";
  }
}
```

**After**
```typescript
export interface RiskLevel { readonly id: string; readonly label: string; readonly color: string }

export const RISK_LEVELS: readonly RiskLevel[] = [
  { id: "high_risk", label: "Needs review",      color: "#d33" },
  { id: "watch",     label: "Keep an eye on it", color: "#e90" },
  { id: "clean",     label: "No action",         color: "#2a2" },
];
const UNKNOWN: RiskLevel = { id: "unknown", label: "Unknown", color: "#999" }; // preserves the old fall-through
const BY_ID: ReadonlyMap<string, RiskLevel> = new Map(RISK_LEVELS.map((l): [string, RiskLevel] => [l.id, l]));

export const level = (id: string): RiskLevel => BY_ID.get(id) ?? UNKNOWN;
export const label = (id: string): string => level(id).label;
export const color = (id: string): string => level(id).color;
```

### Python

**Before**
```python
def label_before(level):
    if level == "high_risk": return "Needs review"
    elif level == "watch":   return "Keep an eye on it"
    elif level == "clean":   return "No action"
    return "Unknown"

def color_before(level):
    if level == "high_risk": return "#d33"
    elif level == "watch":   return "#e90"
    elif level == "clean":   return "#2a2"
    return "#999"
```

**After**
```python
from dataclasses import dataclass

@dataclass(frozen=True)
class RiskLevel:
    id: str
    label: str
    color: str

RISK_LEVELS: dict[str, RiskLevel] = {l.id: l for l in (
    RiskLevel("high_risk", "Needs review",      "#d33"),
    RiskLevel("watch",     "Keep an eye on it", "#e90"),
    RiskLevel("clean",     "No action",         "#2a2"),
)}
UNKNOWN = RiskLevel("unknown", "Unknown", "#999")   # preserves the old fall-through

def level(id: str) -> RiskLevel: return RISK_LEVELS.get(id, UNKNOWN)
def label(id: str) -> str:       return level(id).label
def color(id: str) -> str:       return level(id).color
```

### Go

**Before**
```go
func labelBefore(level string) string {
	switch level {
	case "high_risk":
		return "Needs review"
	case "watch":
		return "Keep an eye on it"
	case "clean":
		return "No action"
	}
	return "Unknown"
}
func colorBefore(level string) string {
	switch level {
	case "high_risk":
		return "#d33"
	case "watch":
		return "#e90"
	case "clean":
		return "#2a2"
	}
	return "#999"
}
```

**After**
```go
type RiskLevel struct{ ID, Label, Color string }

var riskLevels = map[string]RiskLevel{
	"high_risk": {"high_risk", "Needs review", "#d33"},
	"watch":     {"watch", "Keep an eye on it", "#e90"},
	"clean":     {"clean", "No action", "#2a2"},
}
var unknown = RiskLevel{"unknown", "Unknown", "#999"} // preserves the old fall-through

func Level(id string) RiskLevel {
	if l, ok := riskLevels[id]; ok {
		return l
	}
	return unknown
}
func Label(id string) string { return Level(id).Label }
func Color(id string) string { return Level(id).Color }
```

### Rust

**Before**
```rust
fn label_before(level: &str) -> &'static str {
    match level {
        "high_risk" => "Needs review",
        "watch" => "Keep an eye on it",
        "clean" => "No action",
        _ => "Unknown",
    }
}
fn color_before(level: &str) -> &'static str {
    match level {
        "high_risk" => "#d33",
        "watch" => "#e90",
        "clean" => "#2a2",
        _ => "#999",
    }
}
```

**After**
```rust
pub struct RiskLevel {
    pub id: &'static str,
    pub label: &'static str,
    pub color: &'static str,
}

pub static RISK_LEVELS: [RiskLevel; 3] = [
    RiskLevel { id: "high_risk", label: "Needs review", color: "#d33" },
    RiskLevel { id: "watch", label: "Keep an eye on it", color: "#e90" },
    RiskLevel { id: "clean", label: "No action", color: "#2a2" },
];
static UNKNOWN: RiskLevel = RiskLevel { id: "unknown", label: "Unknown", color: "#999" }; // preserves the old fall-through

pub fn level(id: &str) -> &'static RiskLevel {
    RISK_LEVELS.iter().find(|l| l.id == id).unwrap_or(&UNKNOWN)
}
pub fn label(id: &str) -> &'static str { level(id).label }
pub fn color(id: &str) -> &'static str { level(id).color }
```

### Elixir

**Before**
```elixir
defmodule Before do
  def label("high_risk"), do: "Needs review"
  def label("watch"), do: "Keep an eye on it"
  def label("clean"), do: "No action"
  def label(_), do: "Unknown"

  def color("high_risk"), do: "#d33"
  def color("watch"), do: "#e90"
  def color("clean"), do: "#2a2"
  def color(_), do: "#999"
end
```

**After**
```elixir
defmodule Risk do
  @levels %{
    "high_risk" => %{label: "Needs review", color: "#d33"},
    "watch" => %{label: "Keep an eye on it", color: "#e90"},
    "clean" => %{label: "No action", color: "#2a2"}
  }
  @unknown %{label: "Unknown", color: "#999"}   # preserves the old fall-through

  def level(id), do: Map.get(@levels, id, @unknown)
  def label(id), do: level(id).label
  def color(id), do: level(id).color
end
```

**Equivalence check:** each pair was compiled and run; for four inputs (`high_risk`, `watch`, `clean`, an unknown id) the *before* and *after* versions return the same label and color in all five languages. Adding a level is now one table row. (Making unknown ids an *error* would be new behaviour: Tier 2.)

## 2 · Duplicate that differs only in literals (AC-4)

Scanner: `shape-duplicate`: two functions with the same lines whose only differences are the literals `4.0 | 9.0` and `2.5 | 3.0`, which the scanner lists as the **slots**. The move: one function whose parameters are the slots, with the defaults in the owner; each call site becomes a concrete that supplies only what varies.

### TypeScript

**Before**
```typescript
export function surgeABefore(values: readonly number[]): boolean[] {
  let mean = values[0]; const out: boolean[] = [];
  for (const x of values) {
    const spread = Math.max(1.8, Math.sqrt(4.0));
    out.push((x - mean) / spread > 2.5);
    mean = 0.2 * x + 0.8 * mean;
  }
  return out;
}
export function surgeBBefore(values: readonly number[]): boolean[] {
  let mean = values[0]; const out: boolean[] = [];
  for (const x of values) {
    const spread = Math.max(1.8, Math.sqrt(9.0));
    out.push((x - mean) / spread > 3.0);
    mean = 0.2 * x + 0.8 * mean;
  }
  return out;
}
```

**After**
```typescript
export interface SurgeOptions {
  readonly initialVar: number;
  readonly zThreshold: number;
  readonly floor?: number;
  readonly alpha?: number;
}
export function surge(values: readonly number[], o: SurgeOptions): boolean[] {
  const { initialVar, zThreshold, floor = 1.8, alpha = 0.2 } = o;
  let mean = values[0]; const out: boolean[] = [];
  for (const x of values) {
    const spread = Math.max(floor, Math.sqrt(initialVar));
    out.push((x - mean) / spread > zThreshold);
    mean = alpha * x + (1 - alpha) * mean;
  }
  return out;
}
export const surgeA = (v: readonly number[]) => surge(v, { initialVar: 4.0, zThreshold: 2.5 });
export const surgeB = (v: readonly number[]) => surge(v, { initialVar: 9.0, zThreshold: 3.0 });
```

### Python

**Before**
```python
from collections.abc import Sequence

def surge_a_before(values: Sequence[float]) -> list[bool]:
    mean, out = values[0], []
    for x in values:
        spread = max(1.8, 4.0 ** 0.5)
        out.append((x - mean) / spread > 2.5)
        mean = 0.2 * x + 0.8 * mean
    return out

def surge_b_before(values: Sequence[float]) -> list[bool]:
    mean, out = values[0], []
    for x in values:
        spread = max(1.8, 9.0 ** 0.5)
        out.append((x - mean) / spread > 3.0)
        mean = 0.2 * x + 0.8 * mean
    return out
```

**After**
```python
def surge(values: Sequence[float], *, initial_var: float, z_threshold: float,
          floor: float = 1.8, alpha: float = 0.2) -> list[bool]:
    mean, out = values[0], []
    for x in values:
        spread = max(floor, initial_var ** 0.5)
        out.append((x - mean) / spread > z_threshold)
        mean = alpha * x + (1 - alpha) * mean
    return out

def surge_a(v: Sequence[float]) -> list[bool]: return surge(v, initial_var=4.0, z_threshold=2.5)
def surge_b(v: Sequence[float]) -> list[bool]: return surge(v, initial_var=9.0, z_threshold=3.0)
```

### Go

**Before**
```go
import "math"

func surgeABefore(values []float64) []bool {
	mean, out := values[0], make([]bool, 0, len(values))
	for _, x := range values {
		spread := math.Max(1.8, math.Sqrt(4.0))
		out = append(out, (x-mean)/spread > 2.5)
		mean = 0.2*x + 0.8*mean
	}
	return out
}
func surgeBBefore(values []float64) []bool {
	mean, out := values[0], make([]bool, 0, len(values))
	for _, x := range values {
		spread := math.Max(1.8, math.Sqrt(9.0))
		out = append(out, (x-mean)/spread > 3.0)
		mean = 0.2*x + 0.8*mean
	}
	return out
}
```

**After**
```go
type SurgeParams struct{ InitialVar, ZThreshold, Floor, Alpha float64 }

// NewSurgeParams holds the defaults; call sites pass only what varies.
func NewSurgeParams(initialVar, zThreshold float64) SurgeParams {
	return SurgeParams{InitialVar: initialVar, ZThreshold: zThreshold, Floor: 1.8, Alpha: 0.2}
}

func Surge(values []float64, p SurgeParams) []bool {
	mean, out := values[0], make([]bool, 0, len(values))
	for _, x := range values {
		spread := math.Max(p.Floor, math.Sqrt(p.InitialVar))
		out = append(out, (x-mean)/spread > p.ZThreshold)
		mean = p.Alpha*x + (1-p.Alpha)*mean
	}
	return out
}
func SurgeA(v []float64) []bool { return Surge(v, NewSurgeParams(4.0, 2.5)) }
func SurgeB(v []float64) []bool { return Surge(v, NewSurgeParams(9.0, 3.0)) }
```

### Rust

**Before**
```rust
fn surge_a_before(values: &[f64]) -> Vec<bool> {
    let (mut mean, mut out) = (values[0], Vec::new());
    for &x in values {
        let spread = f64::max(1.8, f64::sqrt(4.0));
        out.push((x - mean) / spread > 2.5);
        mean = 0.2 * x + 0.8 * mean;
    }
    out
}
fn surge_b_before(values: &[f64]) -> Vec<bool> {
    let (mut mean, mut out) = (values[0], Vec::new());
    for &x in values {
        let spread = f64::max(1.8, f64::sqrt(9.0));
        out.push((x - mean) / spread > 3.0);
        mean = 0.2 * x + 0.8 * mean;
    }
    out
}
```

**After**
```rust
pub struct SurgeParams { pub initial_var: f64, pub z_threshold: f64, pub floor: f64, pub alpha: f64 }

impl Default for SurgeParams {
    fn default() -> Self { SurgeParams { initial_var: 4.0, z_threshold: 2.5, floor: 1.8, alpha: 0.2 } }
}

pub fn surge(values: &[f64], p: &SurgeParams) -> Vec<bool> {
    let (mut mean, mut out) = (values[0], Vec::with_capacity(values.len()));
    for &x in values {
        let spread = p.floor.max(p.initial_var.sqrt());
        out.push((x - mean) / spread > p.z_threshold);
        mean = p.alpha * x + (1.0 - p.alpha) * mean;
    }
    out
}
pub fn surge_a(v: &[f64]) -> Vec<bool> { surge(v, &SurgeParams::default()) }
pub fn surge_b(v: &[f64]) -> Vec<bool> { surge(v, &SurgeParams { initial_var: 9.0, z_threshold: 3.0, ..Default::default() }) }
```

### Elixir

**Before**
```elixir
defmodule Before do
  def surge_a([first | _] = values) do
    {flags, _} =
      Enum.map_reduce(values, first, fn x, mean ->
        spread = max(1.8, :math.sqrt(4.0))
        {(x - mean) / spread > 2.5, 0.2 * x + 0.8 * mean}
      end)
    flags
  end

  def surge_b([first | _] = values) do
    {flags, _} =
      Enum.map_reduce(values, first, fn x, mean ->
        spread = max(1.8, :math.sqrt(9.0))
        {(x - mean) / spread > 3.0, 0.2 * x + 0.8 * mean}
      end)
    flags
  end
end
```

**After**
```elixir
defmodule Surge do
  def run([first | _] = values, opts) do
    var = Keyword.fetch!(opts, :initial_var)
    z = Keyword.fetch!(opts, :z_threshold)
    floor = Keyword.get(opts, :floor, 1.8)
    alpha = Keyword.get(opts, :alpha, 0.2)

    {flags, _} =
      Enum.map_reduce(values, first, fn x, mean ->
        spread = max(floor, :math.sqrt(var))
        {(x - mean) / spread > z, alpha * x + (1 - alpha) * mean}
      end)

    flags
  end

  def a(v), do: run(v, initial_var: 4.0, z_threshold: 2.5)
  def b(v), do: run(v, initial_var: 9.0, z_threshold: 3.0)
end
```

**Equivalence check:** both variants were run on the same 20-point series in all five languages; the flags are identical before and after, and across languages (`00001100010010001100` for both variants on that series). The literals `4.0 9.0 2.5 3.0` still exist (moved to call sites), so `verify` reports none lost.

## 3 · Leave alone: equal values, different concepts (Tier 3)

Scanner: `repeated-literal` `30000` ×4 with a **low** same-context share. The same number, but two different reasons to change.

### TypeScript
```typescript
export const RETRY_MS = 30000;       // how long to wait before a retry
export const STALE_AFTER_MS = 30000; // how old a cached value may be
```

### Go
```go
const (
	retryDelay = 30 * time.Second // how long to wait before a retry
	staleAfter = 30 * time.Second // how old a cached value may be
)
```

### Rust
```rust
const RETRY_DELAY: Duration = Duration::from_secs(30); // how long to wait before a retry
const STALE_AFTER: Duration = Duration::from_secs(30); // how old a cached value may be
```

### Python
```python
RETRY_DELAY = timedelta(seconds=30)  # how long to wait before a retry
STALE_AFTER = timedelta(seconds=30)  # how old a cached value may be
```

Merging them into one `THIRTY_SECONDS` would couple retry policy to cache freshness. Both already have **names that say what they
are**, which is the real fix for a magic number. Record: *left alone, coincidental equality (different reasons to change)*. If a
rule later says "these must always be the same timeout", that is the moment to create one owner.
