---
name: When listings are listed
page: /admin/timing
kind: aggregate
data-shape: cyclic calendar, weekday × hour of day, one value per cell, averaged over many weeks
interaction: interactive
variations: [weekly grid, 24-hour curve]
uses: [_inputs/listing, _helpers/sequential-ramp, _helpers/domain-fit, _helpers/layout-panels, _helpers/categorical-color, _helpers/level-of-detail]
---
# When listings are listed

## 1. Question & audience
"When are listings created, how valuable are they, and how much offer competition is there, by day and hour?" Sellers and operators choosing when to list and when to watch.
Literacy tier: B ([C-1 literacy tiers](../_conventions.md#c-1-audience-and-literacy-abstraction)); reading aids in section 2.
**Consolidation check:** the grid and the curve are two renderings of the same aggregate (the curve averages the weekday away) → one chart with two variations, not two charts. The payday cycle asks a different question (day of month) and stays separate.

## 2. What the viewer sees
**Owners:** [C-1 reading aids](../_conventions.md#c-1-audience-and-literacy-abstraction) · [C-2 frame](../_conventions.md#c-2-chart-frame) · [C-6 numbers and time](../_conventions.md#c-6-number-display-and-time)

Describes the default variation, the **weekly grid**; the 24-hour curve is in section 9.

| | meaning | unit / scale |
|---|---|---|
| Rows | weekday, starting at the **configured week start** (locale setting), top to bottom | 7 |
| Columns | hour of day in the selected zone, 2-hour slots (`00–02 … 22–24`) | 12 |
| Cell color | the selected **layer** | one sequential ramp from `sequential-ramp`, light = low, shared across panels |

Layers (switchable, never stacked): **Volume** = average new listings in that slot on that weekday · **Price** = median price (USD) · **Competition** = median offers per listing (channels that supply offers only).

- **Frame (C-2):** title "When listings are listed" · description "Average activity by weekday and hour" · zone label "Zone A time (UTC+2)", updated for daylight saving · window "last 28 days" · as-of.

**Reading aids (tier B, C-1)**

| slot | this chart |
|---|---|
| plain title | "When listings are listed" |
| how to read | "Darker cells mean more activity on average in that weekday and hour; hatched cells have too little data." |
| takeaway | generated: "Busiest: <weekday> <hours>; quietest: <weekday> <hours>." |
| simpler view | the 24-hour curve variation (section 9), and the table export |

## 3. Marks & layers
**Owner:** [C-13 mark vocabulary and rules](../_conventions.md#c-13-mark-vocabulary-and-drawing-rules)

Weekly grid (default variation):

| # | drawable (role) | represents | source | drawn when | label |
|---|---|---|---|---|---|
| 1 | **Cell** (tile) | the layer's value for one weekday × 2-hour slot | `value` | always (states decide how a cell looks) | the color ramp (#2) |
| 2 | **Color ramp** (continuous legend) | how color maps to value; minimum and maximum written out, the top reads "≥ <p95>" when capped | `shared_scale` | always, one for all panels | itself |
| 3 | **Peak / trough outline** (annotation) | the busiest and quietest slots | `summary` | at least 20 cells with a value | named in the takeaway and tooltip |
| 4 | **Capped-value outline** (outlier representation) | cells above the 95th percentile, whose color is capped | `value` | only when the ramp is capped | caption "outlined = above ramp maximum" |
| 5 | **Axis labels** (category labels) | weekday names (from the configured week start) and hour ranges | calendar | always | direct |
| 6 | **Zone tag** (annotation) | the time zone in force, e.g. "Zone A time (UTC+2)" | `zone` | always | direct |

Treatments of too-few, zero and unsupported data are in States.

## 4. Data it needs
**Owners (clean entities):** [`listing`](../_inputs/listing.md)

- **Shape:** one aggregate of **168 hourly cells** per channel × zone × window; the 2-hour grid and the 24-hour curve are both derived from it.
- **Span:** the last 28 days, fixed (each weekday sampled 4 times).
- **Freshness:** daily recompute; the last day's cells change as it fills.
- **Volume:** always 168 hourly cells per channel however many listings exist, because they are aggregated into cells before the view; only the cell **values** are scale-sensitive ([`level-of-detail`](../_helpers.md#level-of-detail)).
- **Uses (clean):** `listing` (in [`_inputs/`](../_inputs/listing.md)): `listed_at` (only rows with `listed_at_precision = minute` are eligible; the rest count toward `PARTIAL_COVERAGE`), `price_point_usd`, `offers_count`.
- **View-ready structure:**

```
TimingView
  channel  = <registry id>
  zone      = <zone label with current UTC offset>
  window    = <days>
  layer     = <volume | price | competition>
  excluded  = <percent of listings without minute-level time>
  cells     = <7 weekdays × 24 hours>                # base resolution
    each cell:
      weekday     = <index from the configured week start>
      hour        = <0..23>
      listings    = <total in window>
      occurrences = <how many such weekdays fall in the window>
      value       = <layer value at full precision> | null   # null if the cell is TOO_FEW
      n           = <listings behind a median>
  summary   = <busiest slot, quietest slot, in words>
shared_scale = <minimum and maximum across all panels shown>
```

## 5. Calculation
**Owners:** [C-11 outlier decisions](../_conventions.md#c-11-outliers-three-separate-decisions-stated-per-chart)

```
FOR EACH clean listing with minute-level time:
    local ← convert listed_at (UTC) into the selected zone using that zone's rules for that instant
    weekday ← weekday of local, counted from the configured week start ; hour ← hour of local
    listings[weekday, hour] += 1
FOR EACH weekday: occurrences ← number of that weekday in the window
FOR EACH cell:
    Volume:      value ← listings / occurrences
    Price:      value ← median(price_point_usd), null if the cell is TOO_FEW (`cell-sample`)
    Competition: value ← median(offers_count), null if TOO_FEW                    # skip channels without offers
Grid (2-hour): Volume = sum of the two hourly values ; Price/Competition = median over the pooled listings of both hours
Curve:         value[h] ← mean over the 7 weekdays of the hourly cell value
shared_scale ← [0, maximum cell value across all panels shown]
summary ← slot with max value, slot with min non-null value
```

**Outliers (C-11):** *detect* cells above the 95th percentile · *represent* thin outline, true value in the tooltip · *participate* included in all averages, but the ramp maximum is capped at the 95th percentile and the legend shows the true maximum.

## 6. Parameters
| name | value | reason |
|---|---|---|
| window | 28 days | 7 days gives one sample per cell |
| week start | from the locale setting | never hard-coded; follows the project's locale configuration |
| grid slot | 2 h | readability |

## 7. More than one series or variable
**Owners:** [C-3 series modes](../_conventions.md#c-3-multiple-series-and-variables-abstraction) · [`sequential-ramp`](../_helpers.md#sequential-ramp) · [`domain-fit`](../_helpers.md#domain-fit) · [`layout-panels`](../_helpers.md#layout-panels) · [`categorical-color`](../_helpers.md#categorical-color)

Series: channels (and, within a channel, the layer).

- **2–3 channels:** `small-multiples` (panel grid from `layout-panels`), one grid per channel with **one shared ramp and legend**; channel identity is in the panel header, because color is reserved for magnitude (C-4). The grid is two-dimensional, so overlay is not possible.
- **4+ channels:** the **24-hour curve variation** for all channels (grids would not fit); beyond 4 lines the default `top-n-others` (C-3).
- **Layers** are alternatives of one grid (M), never stacked.
- Open decision: with an absolute shared scale a high-volume channel looks "hotter" everywhere; comparing *when* rather than *how much* would need each channel normalized to its own weekly volume.

## 8. States
**Owner:** [`_states.md` § States](../_states.md#states): states, conditions and thresholds are defined there; this section only maps them to treatments.

| state (scope here) | treatment | what the viewer sees |
|---|---|---|
| `LOW_HISTORY` (chart) | `replace` | "Need multi-day timestamps for heatmaps" (cells would be noise) |
| `TOO_FEW` (cell, `cell-sample`; Price and Competition layers) | `reduce` | the cell takes the no-data pattern; tooltip "n = <n>, too few" |
| `ZERO` (cell, Volume layer) | `none` | the lightest ramp color; tooltip "0 listings" |
| `UNSUPPORTED` (series: Competition layer) | `hide` | the channel's panel is omitted and named ("no offer data") |
| `PARTIAL_COVERAGE` (timestamps not precise enough) | `warn` | chip "<x> % of listings excluded: time not precise enough" |

## 9. Variations
| variation | use it when | what changes | what stays the same |
|---|---|---|---|
| **Weekly grid** (default on desktop) | scanning for weekday × hour windows | marks = cells (section 3); one panel per channel; weekday and hour both visible | the aggregate, layer, window, zone, minimum sample |
| **24-hour curve** (default on phones) | a quick read of the daily rhythm, 4+ channels, small screens | marks = series (below); the weekday is averaged away, so weekday differences are not visible; one plot for all channels | the aggregate, layer, window, zone, minimum sample |

Switch: variation control (V), URL parameter `view` (`grid` | `curve`). The default follows screen width (open decision O-1).

**Curve marks**

| drawable (role) | represents | source | label |
|---|---|---|---|
| **Hourly series** (data series, one per channel) | the layer's value for each hour of day, averaged over the seven weekdays | per-hour value | legend = channel |
| **Daily average** (reference line) | the mean of the 24 hourly values, for the channel left selected through S | derived | "daily average" |
| **Peak marker** (data-point marker + annotation) | the busiest hour of that channel | derived | "peak <hour>" |

Axes: X = hour of day (00–23, selected zone) · Y = the selected layer's value (Volume: average listings per hour; Price: median USD; Competition: median offers). Up to 4 channels overlaid; beyond that Top-N + "Others" (C-3).

## 10. Interaction
**Owners:** [`_interactions.md` § Catalog](../_interactions.md#catalog) · page filters: [`index.md` § Page filters](index.md#page-filters-f)

| alias | fills |
|---|---|
| H | tooltip fields: weekday · hour range · zone · Volume: average listings per such weekday · Price: median price with n · Competition: median offers with n · rank phrase ("among the busiest 10 % of slots") · number of weekdays behind the value · guide: cell highlight (curve variation: the hour's value per channel) |
| S | curve variation only: channels (the grid has one ramp and nothing to select) |
| M | measures: Volume · Price · Competition (Competition only for channels that supply offers) |
| V | variations: weekly grid · 24-hour curve |
| F | page filters (`timing/index.md`): `channels`, `zone` |

`[EXCEPTION]` **Touch layout:** 12 columns cannot reach the system's minimum touch-target size on narrow screens (deviates from the touch rule in [`_interactions.md` § Shared rules](../_interactions.md#shared-rules)), so the grid **transposes** (days as 7 columns, hours as rows) and scrolls with the page, with no inner scroll area. The curve variation is the default on phones.

**URL parameters:** `channels`, `zone`, `measure`, `view`.

## 11. Worked example
| listed (UTC) | zone | local time | cell |
|---|---|---|---|
| Thu 2026-12-03 22:15 | Zone A (UTC+2, winter) | Fri 00:15 | **Fri, 00–02** |
| Thu 2026-07-02 21:30 | Zone A (UTC+3 under daylight saving) | Fri 00:30 | **Fri, 00–02** |
| Thu 2026-07-02 21:30 | *a fixed +2 offset* | Thu 23:30 | Thu, 22–24 → **wrong cell** |
| Thu 2026-12-03 22:15 | Zone B (UTC+3) | Fri 01:15 | **Fri, 00–02** |

A Thursday-night listing lands on **Friday** in both zones: the weekday flips, not only the hour. Volume example: 61 listings in Fri 00–02 over 4 Fridays → **15.25 per Friday**.

## 12. Reading guide
Darker = busier **on average**, not on any single day. With an absolute shared scale a large channel looks hotter everywhere: read the *shape* within a channel. Quiet slots are good windows to engage only if the Competition layer is also low.

## 13. Open decisions
- Zone A's daylight-saving rule should be confirmed against current zone data before this ships.
- Default view for the audience: grid (assumed for operators) or curve (O-1)?
- Competition layer: "median offers per listing" or "offers received in the first 24 h"?
- The payday chart must use the same zone and day boundary as this one.
- Should a per-channel normalization (% of the channel's own weekly volume) be added so timing *shape* can be compared across unequal channels? It is not in the chart today.
- **Departs from the source prototype:** the cell values came from a smooth synthetic curve with a fixed time-zone offset; production aggregates real timestamps with zone rules per timestamp. Confirm.
