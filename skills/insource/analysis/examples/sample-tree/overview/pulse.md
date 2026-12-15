---
name: 14-Day Market Pulse
page: /admin/overview
kind: aggregate
data-shape: daily time series, one point per local day, per channel
interaction: interactive
variations: none
uses: [_inputs/listing, _metrics/daily-listed-volume, _metrics/same-day-sale-rate, _helpers/categorical-color, _helpers/label-fit, _helpers/domain-fit, _helpers/level-of-detail]
---
# 14-Day Market Pulse

## 1. Question & audience
"Is the market getting busier or quieter, and how fast are listings being sold?" Asked daily by operators.
Literacy tier: A ([C-1 literacy tiers](../_conventions.md#c-1-audience-and-literacy-abstraction)).
**Consolidation check:** the headline numbers stay as KPI cards; this chart exists for the *trend*. "Sales
occurring" and "same-day rate" answer one question (selling speed) and share the lower panel; they are not separate charts.

## 2. What the viewer sees
**Owners:** [C-2 frame](../_conventions.md#c-2-chart-frame) · [C-6 numbers and time](../_conventions.md#c-6-number-display-and-time)

Two panels stacked on **one shared x-axis** (a hover guide crosses both).

| | meaning | unit / scale |
|---|---|---|
| X (both) | calendar day in the selected zone, oldest left → newest right; labelled weekday + date; the last slot reads "today (so far)" | 14 consecutive days |
| Y, top | listings created that day (primary bars) and sales that occurred that day (secondary, narrower, neutral) | `count` (display per [C-6](../_conventions.md#c-6-number-display-and-time)), starts at 0 |
| Y, bottom | % of that day's new listings sold within 24 h (line + points) | `percent` (display per [C-6](../_conventions.md#c-6-number-display-and-time)); range auto-fitted with padding, **never clipped** to a fixed band |

- No dual y-axes: counts and percent are different units (C-3).
- Frame (C-2): title "Market pulse", description "New listings vs sales, last 14 days", zone label, as-of time.
- Annotations: none by default; the weekend columns are lightly banded so weekly rhythm is visible.

## 3. Marks & layers
**Owner:** [C-13 mark vocabulary and rules](../_conventions.md#c-13-mark-vocabulary-and-drawing-rules)

Two panels, one shared x-axis. **Single channel that supports sale outcomes:**

| # | drawable (role) | represents | source | drawn when | label |
|---|---|---|---|---|---|
| 1 | **New listings** (data series, columns) | listings first listed on the local day | `listed` | always | legend "New" |
| 2 | **Sales occurring** (data series, columns) | sales whose sale time falls on that day, whatever the listing date | `sales` | channel supplies sale outcomes | legend "Sold" |
| 3 | **Same-day sale rate** (data series, line, lower panel) | % of that day's new listings sold within 24 h | `same_day_pct` | channel supplies sale outcomes | legend "Sold within 24 h (%)" |
| 4 | **Today boundary** (reference line + annotation) | start of the current, incomplete day | calendar | always | tag "today" |
| 5 | **Weekend band** (reference band) | the weekend days of the configured locale | calendar | always | direct label "weekend" |

**Several channels, volume view:** #1 and #2 give way to one **data series per channel** (listed per day); with `index`
on, the y unit becomes "index (own window mean = 100)" and a **reference line** at 100 is added, labelled "own average".
**Several channels, rate view:** one #3-style series per channel that supports sale outcomes; no columns.
Treatments of provisional, too-few, null and unsupported data are in States.

## 4. Data it needs
**Owners (clean entities):** [`listing`](../_inputs/listing.md)

- **Shape:** time series, grain = 1 local day, span = the last 14 days (fixed).
- **Freshness:** each ingestion pass; today's column grows live.
- **Volume:** at most 14 days × the number of channels points per measure: small, so one mark per datum (`level-of-detail` stays `per-datum`); the daily counts are aggregated before they reach the view ([`level-of-detail`](../_helpers.md#level-of-detail)).
- **Uses (clean):** [`listing`](../_inputs/listing.md): `listed_at`, `sold_at`, `is_duplicate_of`.
- **View-ready structure** (per channel):

```
PulseView
  channel   = <registry id>
  zone       = <selected zone label>
  days       = <N consecutive local days, oldest first>
    each day:
      label        = <localized weekday + date>
      listed       = <count>                              # daily-listed-volume
      sales       = <count> | unsupported                # sales whose sale time falls on this day
      same_day_pct = <percent, full precision> | null | unsupported   # same-day-sale-rate
      provisional  = <yes/no>
      n_for_rate   = <listed count that is the rate's denominator>
  excluded_note = <duplicates removed, rows without timestamps: counts>
```
Labels are generated from the calendar, never typed.

## 5. Calculation
**Owners:** [`daily-listed-volume`](../_metrics/daily-listed-volume.md) · [`same-day-sale-rate`](../_metrics/same-day-sale-rate.md)

```
build calendar of N local days ending today
FOR EACH channel in selection:
    FOR EACH day D:
        listed[D]       ← daily-listed-volume(channel, D)
        sales[D]       ← count listings with sale time on D            (if capability)
        same_day_pct[D] ← same-day-sale-rate(channel, D)               (if capability)
        provisional[D]  ← D is today, or (for the rate) D is yesterday
rate axis range ← domain-fit(rates, policy = padded, never clipped)
```

## 6. Parameters
| name | value | reason |
|---|---|---|
| window | 14 days, fixed | two weekly cycles |
| rate-axis padding | the `padded` policy of `domain-fit` | readable without exaggerating |

## 7. More than one series or variable
**Owners:** [C-3 series modes](../_conventions.md#c-3-multiple-series-and-variables-abstraction) · [`categorical-color`](../_helpers.md#categorical-color) · [`label-fit`](../_helpers.md#label-fit) · [`domain-fit`](../_helpers.md#domain-fit)

Series: channels. Presentation: default modes (C-3). Series colors come from `categorical-color`; date labels from `label-fit`.

- **Volume view, several channels:** `index` is offered, and **on by default** when the largest channel exceeds 5× the smallest.
- **Two measures** (volume and rate) are always two panels, per the different-units rule (C-3).

## 8. States
**Owner:** [`_states.md` § States](../_states.md#states): states, conditions and thresholds are defined there; this section only maps them to treatments.

| state (scope here) | treatment | what the viewer sees |
|---|---|---|
| `NO_DATA` (chart) | `replace` | "No market data recorded yet", with the next ingestion time |
| `LOW_HISTORY` (chart) | `warn` | the days that exist are drawn; note "history is still building" |
| `UNSUPPORTED` (series: sale outcomes), single channel | `replace` (lower panel only) | "This channel does not expose sale outcomes"; the top panel stays |
| `UNSUPPORTED` (series: sale outcomes), several channels in the rate view | `hide` | the channel is omitted and named in a note ("Channel C: no sale data") |
| `NULL` (day) | `annotate` | the line is broken, no marker; tooltip "no data collected" |
| `TOO_FEW` (day, `day-denominator`) | `reduce` | the rate is withheld from the line and shown as a muted ring; tooltip "n = <n>, too few" |
| `PROVISIONAL` (day) | `annotate` | hollow / hatched marks labelled "still counting" |

## 9. Interaction
**Owners:** [`_interactions.md` § Catalog](../_interactions.md#catalog) · page filters: [`index.md` § Page filters](index.md#page-filters-f)

| alias | fills |
|---|---|
| H | tooltip fields: weekday + date (absolute) · per channel: listed, sales, same-day rate with its denominator · "vs window average: ±x %" · guide: spans both panels |
| S | selectable: channels (several channels) or measures (single channel) |
| M | measures: "Daily listed volume" · "Same-day sale rate" (several channels only) · scales: `absolute` · `index` (volume view) |
| F | page filters (`overview/index.md`) |

**URL parameters:** `channels`, `measure`, `scale`.

## 10. Worked example
Channel A, local day Thu 3 Dec; five of that day's listings:

| listing | listed (Zone A) | sold | within 24 h? |
|---|---|---|---|
| a | 00:20 | 06:00 same day | yes |
| b | 09:10 | 09:55 next day | no (24 h 45 m) |
| c | 14:30 | 03:00 next day | yes |
| d | 23:30 | 10:00 next day | yes |
| e | 18:00 | not sold | no |

Listed 5, within 24 h 3 → **60 %**. Under a calendar-day reading only a counts → 20 %. The two readings diverge by design, which is why O-2 must be answered.

## 11. Reading guide
With about 120 listings a day the rate moves in ~1-point steps, so a 2-point wobble is noise. "Sales occurring" counts sales of older listings too, so it can exceed same-day sales. Compare rates across channels only when their volumes are similar.

## 12. Open decisions
- **O-2** Is "same-day" *24 h from listing* (used here) or *same calendar day*?
- Should the volume view default to the index toggle whenever scales differ > 5× (proposed) or stay absolute?
- **Departs from the source prototype:** the series were typed in and the rate axis was fixed to a narrow band; production computes both from the data and auto-fits the axis (nothing clipped). Confirm.
