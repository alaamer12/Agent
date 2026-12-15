# Conventions: decisions made once for every chart

Per-chart files list only deviations. Numbered so charts can cite them (`C-4`).

## C-1 Audience and literacy (abstraction)

Admin-console operators; mixed literacy (open decision O-1). Each chart declares a **literacy tier** in its Question section.

| tier | typical charts | required aids (slots the chart fills in a "Reading aids" block of section 2) |
|---|---|---|
| **A** lay-readable | lines, bars, tables, single numbers | none |
| **B** data-literate | heatmaps, survival curves, model curves, distributions | **plain title** (states the question) · **how to read** (one sentence) · **takeaway** (a generated sentence) · **simpler view** (a variation, table or milestone table reachable from the chart) |

Denser views are offered as a drill-in from a simple one, never the other way round.

## C-2 Chart frame

Every chart shows: **title** (a statement of what it answers) · **description** (one line) ·
**units** on the axes · **as-of** time and covered window · **time-zone label** when time of day matters ·
**caveat chip** when part of the data is provisional or excluded (with the count).

## C-3 Multiple series and variables (abstraction)

Named **presentation modes**, chosen by the number of series; a chart states its mode only where it **differs** from the default, as an `[EXCEPTION]` with the reason.

| series | default mode |
|---|---|
| 1 | `single`: no legend |
| 2–4 | `overlay`: one plot, direct labels or compact legend, color **and** a second cue (dash, marker, label) |
| 5–8 | `small-multiples` (one panel per series, shared axes) or `top-n-others` keeping the selected series |
| 9+ | `top-n-others` or `table`; "Others" expands on request |

Rules: **different units** (counts vs percent) → separate panels on one shared x-axis, never dual y-axes · **same unit, very
different scale** → offer `index` (÷ own window mean) · **emphasis** comes from S (selected stays emphasized, the rest
recede) or, by exception, from the data (a series in alert) · the series list comes from the registry: charts work for
any N, not for "the channels we have today".

## C-4 Color roles (identical on every chart; resolved per theme)

Charts name color **roles**, never colors. Every role resolves through the design system's tokens for the active theme
(`_context.md` records where the tokens are and which themes exist); if none are configured, nothing is invented
(see `_context.md`).

| meaning | role | resolved by |
|---|---|---|
| a category (channel, segment…) | categorical | `categorical-color` (`_helpers.md`): stable per entity id, independent of how many categories exist |
| alarm / risk / surge | alarm | `status-color` |
| caution / provisional / stale | caution | `status-color` |
| clean / safe / healthy | ok | `status-color` |
| baseline / reference / expected | neutral | `status-color` |
| magnitude (heatmaps) | sequential | `sequential-ramp` |

A categorical color never signals status; a status color never identifies a category.

## C-5 Data states

Owned by [`_states.md`](_states.md): the states, their conditions, the thresholds and the aggregation rules. Charts map the
states that apply to them onto treatments in their own *States* section. Visual identity of each treatment belongs to the
design system.

## C-6 Number display and time

**Number display is the project's decision**, found in the system or asked, never defaulted by the spec (the question log is in
`_context.md`). Charts and metrics name the **kind** of value and the **context**; the digits shown come from this table, applied
through `format-value` (`_helpers.md`). *The rows are this example project's answers, stated by its owner; yours come from your project.*

| kind | tooltip | axis | table / export | basis |
|---|---|---|---|---|
| count | whole number | whole number | whole number | stated |
| percent, ratio | 1 decimal | whole number | 1 decimal | stated |
| currency (USD) | whole dollars from 100, otherwise 2 decimals | whole dollars | 2 decimals | stated |
| duration | humanized with a unit (`3 h 20 m`) | humanized | seconds | stated |
| null · zero · too few | `—` · `0` · "n = <n>, too few" | n/a | empty · `0` · empty | stated |
| **compact notation for large counts** | **open decision O-9** | | | not decided |

- **Round late**: compute at full precision, round only for display; rounding is half away from zero **[stated]**.
- Time is stored UTC and displayed in the selected zone (default: the configured display zone, `_context.md`), always with the zone label; conversion uses zone rules per timestamp, never a fixed offset.
- Axes use absolute dates; relative time ("18 m ago") only for as-of; the precise timestamp stays in the tooltip.

## C-7 Windows and progressive disclosure

Each chart has a default window chosen for its question, stated in its frame. A chart that offers timeframing (T)
lists its windows in its own file; otherwise the window is fixed. At most 90 days at daily resolution; longer spans
roll up weekly. Narrowing the default never deletes the rest: wherever a window can change, the rest stays reachable.

## C-8 Interaction

Owned by [`_interactions.md`](_interactions.md) (catalog of aliases, gesture rules, redirection rules). Charts
reference aliases and document only what is specific to them.

## C-9 State

- **URL (shareable; on other platforms the route or deep-link parameters):** whatever F, T, M, V set: channels, time zone, tier, window/tab, measure/layer, variation.
- **Local (personal):** legend selection (S), panel collapse, theme.
- Precedence: code defaults → configuration → URL → interactive controls.

## C-10 Failure and refresh

- A chart that fails or receives unexpected fields fails alone, with an inline message; the page stays up. Unknown fields are ignored and logged.
- Three cache layers (raw, clean, view-ready) invalidated independently; recompute only the changed days/cells.
- Updates replace data in place without re-animating the whole chart.
- As-of turns amber when older than two ingestion cycles.

## C-11 Outliers: three separate decisions, stated per chart

**Detect** (method) · **represent** (how a flagged point looks, original value in tooltip) · **participate**
(in axes, means, baselines: included, excluded, or toggle). If excluded from a calculation, the chart says so with the count.

## C-12 Data-handling defaults

Applied to every chart unless the chart file says otherwise: **grouping**: daily → weekly beyond 90 days · **"Others"**:
9+ series (C-3) · **comparing channels**: per C-3 · **export**: image and a table of the plotted values · **outliers**: a
chart that detects or caps outliers states the three decisions of C-11; one that does not says nothing.

## C-13 Mark vocabulary and drawing rules

Every chart lists its **data-driven** drawables in **Marks & layers** by these role names and says what each **represents**, its
**source**, **when it is drawn** and its **label**. Two things are **not** listed there: the hover guide (part of H, `_interactions.md`) and the treatments of data states (hollow, muted, hatched, annotated…), which belong to the chart's States section (`_states.md`). *How* each role is drawn (stroke weights, sizes, opacities,
colors, fills) is owned by the project's **design system / brand file**, not by chart files. A chart documents a
visual detail only when it **deviates**, marked `[EXCEPTION]` with the reason. The same badge marks a deviation from any other central rule (a threshold, an interaction default).

| role | represents | drawing intent (exact values live in the design system) |
|---|---|---|
| **data series** | observed values of one measure for one entity | solid; entity color; markers at observed points |
| **data-point marker** | one observation | hollow = provisional; alarm fill = flagged |
| **area fill** | magnitude under a series | soft fill in the series hue, single-series panels only |
| **expected-value line (baseline)** | what the model considers normal | dashed, neutral |
| **control limit (UCL / LCL)** | alert threshold = baseline ± k × spread | dashed, alarm role |
| **reference line** | a fixed value for comparison (50 %, mean, index 100) | thin, dashed, neutral |
| **event window (highlighted interval)** | an interval in which something notable held, e.g. an alert run | translucent band over the plot height, status role |
| **annotation (callout label)** | text attached to a mark, band or point | in the header strip or margins, or by a leader line; never over data |
| **uncertainty band** | confidence / prediction interval around a series | translucent, series hue |
| **severity band (zone)** | an axis partitioned by thresholds | low-opacity horizontal bands, labelled at the edge |
| **cell (tile)** | the value for one category pair | ramp color |
| **guide (crosshair)** | the hover position | thin, neutral |

Rules:
- **M1** A baseline or control limit is drawn only with the series it was computed from, never against a different (for example aggregated) series.
- **M2** Between observed daily points use **straight segments**: smoothing invents values between days and can overshoot. Smoothing is allowed only for a function evaluated on a dense grid, and is then an `[EXCEPTION]`.
- **M3** A null breaks the line; nothing is interpolated across a gap.
- **M4** Every drawable has a legend entry or a direct label; reference layers are never unnamed.
- **M5** Annotations stay in the header strip or margins; a band too narrow for its label gets a shorter label; rotated text is for axis titles only.
- **M6** Z-order, bottom → top: severity bands → gridlines → area fills → baseline / control limit / reference lines → event windows → series → markers → annotations → guide.
- **M7** Series are distinguished by color **and** a second cue (dash, marker shape, direct label).
- **M8** Default axes are linear; a non-linear scale is an `[EXCEPTION]` with the reason.

## C-14 System adaptation

Every chart adapts to the requirements the system actually has, as recorded in `_context.md`: **themes** (each role resolves
per theme from tokens; no theme-specific literals in any chart) · **locale** (number, date and week-start conventions come
from the locale configuration; text direction follows the data's language) · **viewport** (layout adapts; touch targets
per `_interactions.md`) · **accessibility** (a second cue besides color; contrast per the system's requirement) ·
**motion** (updates in place; honor a reduced-motion setting if the system has one). A requirement the system does not
have is not invented.

## C-15 No literal values that depend on data, theme, locale or viewport

Anything whose correct value changes with the number of categories, the data range, the theme, the locale or the
available width is specified as a **helper from `_helpers.md`**, never as a literal list (fixed colors, fixed ticks, a fixed
number of slices, fixed label widths, fixed column counts).

## C-16 Scale and volume

Each chart states its **expected volume** (rows, series, marks per view) and how it stays usable as that grows. One visual object
per datum is used only while the data is small. Beyond the project's marks budget (`MAX_MARKS_PER_VIEW` in `_states.md`, set from
`_context.md`), the chart reduces its representation through `level-of-detail` (`_helpers.md`): `[binning or aggregation]`,
`[shading regions by density instead of creating an object per datum]`, `[downsampling that keeps extremes]`. Whenever the data can
be large, aggregation happens **before** the data reaches the view. The reduced condition is the `HIGH_VOLUME` state (`_states.md`),
handled per chart with the `aggregate` or `reduce` treatment.
