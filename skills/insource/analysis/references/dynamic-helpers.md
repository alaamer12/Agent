# Dynamic helpers: never hard-code what depends on data, theme, locale or viewport

The classic mistake: a pie chart whose slice colors are a fixed list of five hex codes. It works on the sample and breaks the
first time there are six slices, a dark theme, or a color-blind reader. The cure is not a longer list. It is to specify the
**function** that produces the value, with the properties it must keep for any input.

## Contents
- The rule · Anti-patterns and their function form · Illustration across paradigms · Helper catalog (contracts) · Writing a contract · In chart files · Existing helpers

## The rule

In the docs, any value whose correct form changes with **the number of categories, the data range, the theme, the locale or
the available width** is written as a reference to a **helper contract** in `_helpers.md`, never as a literal list or constant.
Why: a literal silently encodes an assumption ("five slices", "values under 100", "light background") that the spec has no way
to flag, so the implementer copies it and ships the bug.

The docs describe *contracts* (inputs, output, invariants); they never contain helper code.

## Anti-patterns and their function form

| anti-pattern in a spec | breaks when | specify instead |
|---|---|---|
| a fixed list of slice / series colors | more entities than colors; reordering; a theme change | `categorical-color(entity id, theme)`: stable per entity, independent of count |
| per-theme color literals | a third theme; contrast changes | roles resolved from tokens per theme (`status-color`, `sequential-ramp`) |
| a fixed tick list (0, 25, 50, 75, 100) | a different data range or scale | `nice-ticks(domain, scale, target count, pixels)` |
| "show the top 5" | the 6th entity is the one the viewer selected, or 40 entities exist | `top-n-others(items, rule)` where the rule is by share or cumulative share, always keeping the selected entity |
| a fixed axis range (0–100) | data exceeds it or sits in a narrow band | `domain-fit(values, policy)` |
| a fixed number of columns for small multiples | different panel counts and widths | `layout-panels(count, width, min panel width)` |
| a fixed label width or character cut-off | longer, right-to-left or localized labels | `label-fit(labels, pixels, direction)` with the full text always reachable |
| literal number and date formats | another locale | `format-value(value, kind, locale, precision policy)` |
| fixed bin edges | different distributions | a binning rule (count rule, or width rule) computed from the data, stated in the chart's Calculation |
| fixed marker size or density | many points | `mark-density(points, pixels)`: draw markers only when they do not overlap |
| **one visual object per datum** (marks = rows) | thousands to millions of rows in a small window: rendering collapses | `level-of-detail(rows, pixels, budgets)`: per-datum marks only while few; beyond the project's budget, bin or aggregate, **shade regions by density** (no object per datum), or downsample; aggregate *before* the data reaches the view |
| **hard-coded decimals** in the render code (a fixed "1 decimal" or whole-number rule) | another kind of value, another context (hover vs axis), another locale, or the project's own display rule | `format-value(value, kind, context, locale, display policy)` where the policy is the project's decision recorded in `_conventions.md`, never a default invented in the spec |
| a hard-coded text color on fills | any fill color | `contrast-text(background)` |

Why the volume row matters: a mark per datum is fine at fifty points and fatal at fifty million. Professional charting tools avoid
it by shading the needed area from a density computation instead of creating an object per datum. That is **one** of several
performance dimensions (compute cost, payload, update rate, interaction latency, device class: see `discovery.md`, scale), which
is why the spec states the *representation by volume* and its thresholds as named, measured parameters, never as a guess.

Same family, same treatment: whenever you are about to write "for example five", "up to three", a hex code, or a fixed
list inside a chart spec, stop and write the function.

## Illustration across paradigms

The same anti-pattern and the same contract core in a [managed, typed language], a [dynamic language], a [systems language]
and a [functional language]. These languages are **illustrative**; the contract is the same in any language, and a different
idiom or a hybrid is equally valid. Each version was compiled and run (a Rust version too), and all produce identical output.

### TypeScript

**Anti-pattern**
```typescript
const PALETTE = ["cat-1", "cat-2", "cat-3", "cat-4", "cat-5"];
export const colorByPosition = (index: number): string => PALETTE[index % PALETTE.length];
```

**Contract (stable core)**
```typescript
const fnv1a = (s: string): number => {
  let h = 0x811c9dc5;
  for (const b of new TextEncoder().encode(s)) h = Math.imul(h ^ b, 0x01000193) >>> 0;
  return h >>> 0;
};
export const colorFor = (id: string, tokens: readonly string[]): string => tokens[fnv1a(id) % tokens.length];
```

### Python

**Anti-pattern**
```python
PALETTE = ["cat-1", "cat-2", "cat-3", "cat-4", "cat-5"]
def color_by_position(index: int) -> str:
    return PALETTE[index % len(PALETTE)]
```

**Contract (stable core)**
```python
from collections.abc import Sequence

def fnv1a(s: str) -> int:
    h = 0x811C9DC5
    for b in s.encode("utf-8"):
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h

def color_for(id: str, tokens: Sequence[str]) -> str:
    return tokens[fnv1a(id) % len(tokens)]
```

### Go

**Anti-pattern**
```go
var palette = []string{"cat-1", "cat-2", "cat-3", "cat-4", "cat-5"}

func colorByPosition(index int) string { return palette[index%len(palette)] }
```

**Contract (stable core)**
```go
func fnv1a(s string) uint32 {
	h := uint32(2166136261)
	for i := 0; i < len(s); i++ {
		h ^= uint32(s[i])
		h *= 16777619
	}
	return h
}

func ColorFor(id string, tokens []string) string { return tokens[int(fnv1a(id))%len(tokens)] }
```

### Elixir

**Anti-pattern**
```elixir
defmodule Positional do
  @palette ["cat-1", "cat-2", "cat-3", "cat-4", "cat-5"]
  def color(index), do: Enum.at(@palette, rem(index, length(@palette)))
end
```

**Contract (stable core)**
```elixir
import Bitwise

defmodule Colors do
  def fnv1a(s) do
    s |> :binary.bin_to_list() |> Enum.reduce(0x811C9DC5, fn b, h -> bxor(h, b) * 0x01000193 &&& 0xFFFFFFFF end)
  end

  def color_for(id, tokens), do: Enum.at(tokens, rem(fnv1a(id), length(tokens)))
end
```

What running them shows, with `ids = [alpha, beta, gamma]` and a five-token palette:

| | alpha | beta | gamma |
|---|---|---|---|
| by position, all three shown | cat-1 | cat-2 | cat-3 |
| by position, after **removing alpha** | n/a | **cat-1** (was cat-2) | **cat-2** (was cat-3) |
| stable, all three shown | cat-3 | cat-2 | cat-5 |
| stable, **reversed, with two extra ids** | cat-3 | cat-2 | cat-5 |

Positional colors silently change when a filter, a sort or a new entity shifts positions; the stable function does not. This is
only the **stable core** of the contract. A hash modulo the token count can give two *visible* ids the same token, and more
entities than tokens must still work, which is why the full contract also requires a collision policy (derive a distinguishable
color, or fall back to `top-n-others`) and a second cue. The spec states those invariants; it never hard-codes the palette size.

## Helper catalog (contracts to demand; adopt the ones the project needs)

| helper | inputs → output | must hold for any input |
|---|---|---|
| `categorical-color` | entity id, theme → color | same id, same color everywhere; independent of count and order; from the design system's categorical tokens; beyond the token count, derived colors keep a minimum contrast against the background and neighbors, else the chart falls back to `top-n-others`; a second cue always accompanies it; passes the contrast requirement in every theme |
| `status-color` | role, theme → color | one meaning per role; every theme resolves |
| `sequential-ramp` | value, domain (min, max, cap), theme → color | monotonic and perceptually uniform; a real zero differs from "no data"; a cap is announced in the legend |
| `contrast-text` | background → text color | readable on any fill in any theme |
| `nice-ticks` | domain, scale (linear / log / time), count, pixels → ticks and labels | derived from the data; round values for the scale; never overlap; thins as space shrinks |
| `time-granularity` | span, pixels → day / week / month ticks | coarser as the span grows; calendar-aligned |
| `label-fit` | labels, pixels, direction, locale → shown labels, rotation or truncation | no overlap; keeps the discriminating part; direction-aware; full text reachable |
| `top-n-others` | items, value, rule → shown items + "Others" | rule by share; always keeps the selected entity; "Others" expandable |
| `domain-fit` | values, policy → axis domain | `zero-based` for counts and bars; `padded` never clips; `capped-at-percentile` states the true max |
| `layout-panels` | count, width, min width → columns and rows | any count from 1; reflows with the viewport; stable order |
| `format-value` | value, kind, context (hover, axis, table, export), locale, **the project's display policy** → text | rounds late; decimals and rounding come from the policy, per kind and context; locale digits and separators; compact only when the policy says; null, zero and "too few" written as the project decided |
| `mark-density` | point count, pixels → markers on/off | never an unreadable clump |
| `level-of-detail` | row count, series count, pixels, the project's marks budget, interaction needs → representation (`per-datum`, `binned`, `density-shaded`, `aggregated`) | chosen from volume, never fixed; the switch never changes what the chart means; the legend says what a mark or a shade stands for; counts stay exact; extremes are not lost; hover still works on the aggregate |
| `downsample` | series, pixels → reduced series | keeps peaks, troughs and endpoints (for example min and max per pixel bucket); deterministic; the chart says it is reduced |

## Writing a contract in `_helpers.md`

```
## <helper-name>
Inputs: …            Output: …
Invariants: <properties that must hold for ANY input, including 0, 1 and "far more than the sample">
Never: <the literal form this replaces>
```
Add test-style examples when helpful ("N = 3, 12, 80; light and dark; right-to-left labels"). Also state, for each helper, its
status in the project: **found** (path, and whether it satisfies the invariants) or **to build**.

## In chart files

- Reference helpers by name, in the front matter `uses` and **as a link** where the value appears (colors: [`categorical-color`](../_helpers.md#categorical-color)).
- Parameters that are *chart-level policy* (a window, a milestone list, a threshold) are fine as values with a reason, because they are decisions, not assumptions about data shape. Milestones the chart is *about* (1 h, 24 h, 7 d) are data of the chart, not a hard-coded helper output.
- A literal that is a **worked example** is fine: it is labelled as an example.

## Existing helpers

Discovery lists them (`discovery.md`, topic 7). If the project already has a color utility or tick function, **reference it**
and check it against the invariants; list each unmet invariant as an open decision. Do not define a competing helper. Flag
anti-patterns you found in the code (a positional palette) so the spec does not copy them.
