# Dynamic helpers (contracts)

Anything whose correct value depends on the number of categories, the data range, the theme, the locale or the available
width is produced by a **helper**, never written as a literal (C-15). This file states each helper's **contract**: inputs,
output, and the invariants an implementation must satisfy. It is not code. Before a helper is listed as *to build*,
discovery checks whether the project already has one; an existing helper is referenced and checked against the invariants.

| helper | status in this project |
|---|---|
| `categorical-color` | to build (positional palettes found, see `_context.md`) |
| `status-color` | found: resolves status roles from tokens |
| `sequential-ramp` | to build |
| `nice-ticks` | to build |
| `label-fit` | to build |
| `domain-fit` | to build |
| `layout-panels` | to build |
| `format-value` | found: shared formatting module (gap: it must read the display policy from C-6 instead of fixed decimals) |
| `level-of-detail` | to build |
| `downsample` | to build |

## categorical-color
**Inputs:** entity id, theme (and, optionally, the set of entity ids currently shown).
**Output:** a color token value for that entity.
**Invariants:** the same entity id gets the same color in every chart, session and filter state · the result never depends on
how many entities exist or on their order · resolves from the design system's categorical tokens for the active theme · when
there are more entities than distinct tokens, further colors are *derived* (perceptual hue rotation with a minimum contrast
against the background and against already-assigned colors) and, if the chart cannot keep them distinguishable, the chart
falls back to `top-n-others` · always paired with a second cue (M7) · colors pass the system's contrast requirement in
every theme.
**Never:** a fixed array indexed by position.

## status-color
**Inputs:** role (`alarm`, `caution`, `ok`, `neutral`), theme. **Output:** the role's token for that theme.
**Invariants:** one meaning per role on every chart · light and dark variants always resolve.

## sequential-ramp
**Inputs:** value, domain (min, max, optional cap), theme. **Output:** a color.
**Invariants:** perceptually uniform and monotonic (lighter = lower) · a cap is shown in the legend as "≥ <cap>" with the true
maximum written out · a real zero is distinguishable from "no data" · every step meets the contrast requirement on its theme's background.

## nice-ticks
**Inputs:** domain, scale (linear, log, time), target count, available pixels. **Output:** tick values and their labels.
**Invariants:** ticks are derived from the data range, never a fixed list · "round" values for the scale (multiples of 1, 2, 5
per decade; calendar boundaries for time) · the count thins as space shrinks and never overlaps.

## label-fit
**Inputs:** labels, available pixels, direction, locale. **Output:** which labels show, rotation or truncation, and the full text for tooltips.
**Invariants:** no overlapping labels · truncation keeps the discriminating part · right-to-left text handled · the full label is always reachable.

## domain-fit
**Inputs:** values, policy (`zero-based`, `padded`, `capped-at-percentile`). **Output:** axis domain.
**Invariants:** `zero-based` for counts and bars · `padded` never clips a real value · `capped-at-percentile` reports the true maximum in the legend.

## layout-panels
**Inputs:** panel count, available width, minimum panel width. **Output:** columns and rows.
**Invariants:** works for 1 to any count · never below the minimum panel width · reflows with the viewport · order stable.

## format-value
**Inputs:** value, kind (`count`, `percent`, `currency`, `duration`, `time`), context (tooltip, axis, table, export), locale, the **project's display policy** (C-6). **Output:** display text.
**Invariants:** rounds late (full precision until display) · decimals and rounding come from the policy, per kind and context, never from a fixed rule in the helper · locale-aware digits, separators and units · compact notation only where the policy says · null, zero and "too few" are written as the project decided.

## level-of-detail
**Inputs:** row count, series count, available pixels, the project's marks budget (`MAX_MARKS_PER_VIEW`), interaction needs. **Output:** the representation: `per-datum`, `binned`, `density-shaded` or `aggregated`.
**Invariants:** chosen from volume, never fixed · the switch never changes what the chart means · the legend says what a mark or a shade stands for · counts stay exact · extremes are not lost · hover still works on the aggregate · aggregation happens before the data reaches the view whenever the data can be large.
**Never:** one visual object per datum for data that can grow.

## downsample
**Inputs:** a series, available pixels. **Output:** a reduced series.
**Invariants:** keeps peaks, troughs and endpoints (for example min and max per pixel bucket) · deterministic · the chart says it is reduced.
