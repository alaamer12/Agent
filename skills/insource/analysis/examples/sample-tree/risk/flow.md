---
name: Risk inflow and surge alert
page: /admin/risk
kind: derived
data-shape: daily time series (flagged count or share) with a learned baseline and control limit
interaction: interactive
variations: none
uses: [_inputs/risk-listing, _metrics/daily-listed-volume, _algorithms/guarded-ewma, _helpers/categorical-color, _helpers/layout-panels, _helpers/label-fit, _helpers/level-of-detail]
---
# Risk inflow and surge alert

## 1. Question & audience
"Is flagged inflow normal today, or is a coordinated wave happening?" Moderators and operators deciding whether to tighten filters.
Literacy tier: A ([C-1 literacy tiers](../_conventions.md#c-1-audience-and-literacy-abstraction)); the *z* statistics stay in the tooltip, in words.
**Consolidation check:** count and share are two measures of one thing → a measure switch on this chart, not two charts. The "24-hour intraday" tab of the earlier layout answers a different question (*when in the day* flagged listings arrive, not *is today a surge*) and uses a different data shape, so it is split into its own chart (`risk-hourly`, pending).

## 2. What the viewer sees
**Owners:** [C-2 frame](../_conventions.md#c-2-chart-frame) · [C-6 numbers and time](../_conventions.md#c-6-number-display-and-time)

| | meaning | unit / scale |
|---|---|---|
| X | local calendar day, oldest → newest, absolute dates | 14 days shown by default |
| Y | flagged listings per day (**Count**) or flagged ÷ listed (**Share**) | `count` or `percent` (display per [C-6](../_conventions.md#c-6-number-display-and-time)); starts at 0; axis title states the unit |

- **Frame (C-2):** title "Risk inflow and surge alert" · description "Flagged listings per day against the channel's normal level" · a **method chip** "Guarded baseline" whose tooltip explains in plain words that alert days are kept out of the normal level so a wave cannot hide itself · as-of.
- **Generated takeaway** under the chart: "<n> days above normal: <date range>, peak <x> × normal" or "Within normal range".
- **Measure switch** Count | Share: two views of one measure, switched, never overlaid.

## 3. Marks & layers
**Owner:** [C-13 mark vocabulary and rules](../_conventions.md#c-13-mark-vocabulary-and-drawing-rules)

**Layout:** one **panel per channel** plus a first panel "All selected", on a shared x-axis (section 7 explains why).
Every panel draws the same layers, each computed **from that panel's own series** (rule M1):

| # | drawable (role) | represents | source | drawn when | label |
|---|---|---|---|---|---|
| 1 | **Flagged listings** (data series; Share measure: **Flagged share**) | listings the risk model flagged among those listed that day (or that count ÷ listed) | `value` | always | panel header = channel; y-axis title |
| 2 | **Normal level** (expected-value line, μ) | what the model treats as typical for this series, learned with alert days kept out | `baseline` | once ≥ 5 days of history | legend "Normal level" |
| 3 | **Alert ceiling** (control limit, UCL = μ + 2.5σ) | the value above which a day counts as a surge **for this series** | `ceiling` | with #2 | legend "Alert ceiling (+2.5σ)" |
| 4 | **Surge window** (event window) | the run of consecutive days above the ceiling, from the start of the first alert day to the end of the last | `alert_bands` | at least one alert | named by #5 |
| 5 | **Surge label** (annotation) | name and extent of the surge | `alert_bands` | with #4 | "Surge · <first day>–<last day>", shortened to "Surge" when the band is narrow |
| 6 | **Alert marker** (data-point marker) | a day above the ceiling | `alert` | alert days | legend "Above ceiling" |

"All selected" uses the same layers computed on the sum. Collapsed rows (see section 7) show only #1 and #6 with an "in alert" counter. Treatments of provisional, null, low-history and partially supported data are in States.

## 4. Data it needs
**Owners (clean entities):** [`risk-listing`](../_inputs/risk-listing.md)

- **Shape:** daily time series per channel (flagged, total) → derived baseline and ceiling.
- **Span:** displays 14 days; calculates over **44** (30-day warm-up) so the baseline is stable and alerts are possible on day 1 of the window.
- **Freshness:** per ingestion pass and per re-score.
- **Volume:** at most 44 daily points per series, one series per channel plus the combined one: per-datum marks; the daily flagged counts are aggregated before the view ([`level-of-detail`](../_helpers.md#level-of-detail)).
- **Uses (clean):** [`risk-listing`](../_inputs/risk-listing.md): `verdict`, `score`, `age_hours`, `scored_at`; the denominator comes from `daily-listed-volume`.
  - **Scoring moment and maturity:** rule A1 in `risk-listing`. Without it the newest days are understated and a real wave appears two days late.
  - **Flagged set:** the verdicts that count as "flagged" (open decision O-6).
- **View-ready structure:**

```
FlowView
  channel   = <registry id>  or  <"All selected">
  metric     = <count | share>
  days       = <14 local days, oldest first>
    each day:
      label      = <localized date>
      value      = <count or percent>
      baseline   = <normal level>
      ceiling    = <alert ceiling>
      alert      = <yes/no>
      provisional= <yes/no>
      listed     = <denominator, for share and tooltip>
  alert_bands = <list of {first day, last day}>        # derived: runs of consecutive alert days
```

## 5. Calculation
**Owners:** [`daily-listed-volume`](../_metrics/daily-listed-volume.md) · [`guarded-ewma`](../_algorithms/guarded-ewma.md) · [C-11 outlier decisions](../_conventions.md#c-11-outliers-three-separate-decisions-stated-per-chart)

```
FOR EACH channel (and once for the combined selection):
    series ← risk_daily over 44 days            # flagged and listed per local day
    values ← flagged                              (Count)   or   100 × flagged / max(1, listed)   (Share)
    result ← guarded-ewma(values)                # defaults of the algorithm
    show the last 14 entries
alert_bands ← group consecutive alert = yes into ranges
combined series ← SUM flagged and SUM listed across the selection first, then detect  # not an average of detectors
takeaway ← from alert_bands and the peak value ÷ baseline
```

**Outliers (C-11):** *detect* = the guarded EWMA (z > 2.5) · *represent* = surge window, alert markers, original value in the tooltip · *participate* = alert days are kept **out** of the baseline, and a caption says so.

## 6. Parameters
Detector parameters live in `guarded-ewma`. Chart-level:

| name | value | reason |
|---|---|---|
| displayed / calculated window | 14 d / 44 d | warm-up of 30 d |
| spread floor, Share view | to be set in percentage points | the count-scale floor does not transfer (O-5) |

## 7. More than one series or variable
**Owners:** [C-3 series modes](../_conventions.md#c-3-multiple-series-and-variables-abstraction) · [`categorical-color`](../_helpers.md#categorical-color) · [`layout-panels`](../_helpers.md#layout-panels) · [`label-fit`](../_helpers.md#label-fit)

Series: channels, plus "All selected". Panel count and columns come from `layout-panels`; colors from `categorical-color` (a detector run on the **sum**).

- `[EXCEPTION]` **`small-multiples` from 2 channels** (default is `overlay`; deviates from [the default modes in C-3](../_conventions.md#c-3-multiple-series-and-variables-abstraction)): a control limit belongs to the series it was computed from (rule M1). With one "combined ceiling" over overlaid channel lines, the ceiling governs the *sum*, which is not drawn, so each line is read against a limit that does not apply to it: on the earlier layout's worst day the channels read about 42 / 19 / 35 against a ceiling near 38, while the governed total was 96.
- **5+ channels:** "All selected" plus expanded panels only for channels currently in alert; the rest collapse to one-line rows with an "n in alert" counter.
- **Emphasis by exception:** channels in alert stay emphasized; quiet ones recede.

## 8. States
**Owner:** [`_states.md` § States](../_states.md#states): states, conditions and thresholds are defined there; this section only maps them to treatments.

| state (scope here) | treatment | what the viewer sees |
|---|---|---|
| `NO_DATA` (chart) | `replace` | "No risk telemetry scored yet" |
| `LOW_HISTORY` (chart) | `reduce` | the series is drawn; normal level, alert ceiling and surge windows are withheld; caption "alerts need <MIN_HISTORY_DAYS> days of history" |
| `PROVISIONAL` (day, scoring maturity) | `annotate` | hollow marker, dashed segment into it, "still being scored" |
| `NULL` (day: collector outage) | `annotate` | the line is broken; the normal level carries forward unchanged; tooltip "no data collected" |
| `UNSUPPORTED` (field: message and offer signals) | `warn` | notice strip "scored on <x> % of the model" |

## 9. Interaction
**Owners:** [`_interactions.md` § Catalog](../_interactions.md#catalog) · page filters: [`index.md` § Page filters](index.md#page-filters-f)

| alias | fills |
|---|---|
| H | tooltip fields: date · flagged out of listed (and %) · normal level and alert ceiling · status line ("<n> above normal" or "within range") · guide: spans all panels |
| S | selectable: channel panels; "All selected" cannot be hidden |
| T | tabs: "14-Day" (this chart) · "24-Hour" (`risk-hourly`, pending) |
| M | measures: Count · Share |
| F | page filters (`risk/index.md`) |

**URL parameters:** `channels`, `measure`, `tab`.

## 10. Worked example (Channel A, Count view)
Flagged per day, Nov 24 → Dec 7: `9 10 8 11 9 10 9 11 34 42 39 14 11 10` (14-day window with no warm-up, as an unambiguous test vector).

| date | flagged | normal | ceiling | z | alert |
|---|---|---|---|---|---|
| Nov 30 | 9 | 9.44 | 13.9 | −0.2 | no |
| Dec 01 | 11 | 9.35 | 13.8 | 0.9 | no |
| **Dec 02** | 34 | 9.68 | 14.2 | **13.5** | **yes** |
| **Dec 03** | 42 | 9.81 | 14.3 | **17.9** | **yes** |
| **Dec 04** | 39 | 9.95 | 14.4 | **16.1** | **yes** |
| Dec 05 | 14 | 10.08 | 14.6 | 2.2 | no |
| Dec 06 | 11 | 10.87 | 15.7 | 0.1 | no |
| Dec 07 | 10 | 10.89 | 15.4 | −0.5 | no |

Same series with a **plain EWMA** (no guard): Dec 02 z 13.5 (alert), Dec 03 z 2.8 (barely), **Dec 04 z 1.4 (missed)**, normal level already 20 by Dec 04. The guard keeps it near 10, so all three days alert. Share view on the same days: 22.4 / 25.6 / 24.7 % against a normal of ≈ 8 % → z 8.0 / 9.7 / 9.1. Resulting `alert_bands` = one band, Dec 02 – Dec 04.

## 11. Reading guide
The band means "above recent normal", not "proven risk". A z of 13–18 is an unmistakable wave; a single day at 2.5–3.5 is close to a coin flip at these counts. A long band means "still elevated", not "new each day". The ceiling is a threshold, not a confidence interval.

## 12. Open decisions
- **O-5** Spread floor: keep 1.8 or use `max(1.8, √mean)` for counts; set a separate floor for Share.
- **O-6** "Flagged" = `high_risk` only, or `high_risk` + `watch`? Moves the base rate and every alert.
- Confirm the split: the hourly arrival profile becomes its own chart (`risk-hourly`).
- **Departs from the source prototype:** the surge window and its label were typed in; production derives them from the detector's alerts, with a per-channel panel for each limit. Confirm.
