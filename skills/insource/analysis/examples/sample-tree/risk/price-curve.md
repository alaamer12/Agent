---
name: How price alone raises suspicion
page: /admin/risk
kind: model-curve
data-shape: a function evaluated over a log range of unit prices; the only data inputs are each channel's learned price baseline and the listings to mark
interaction: interactive
variations: none
uses: [_inputs/listing, _metrics/unit-price, _algorithms/robust-log-shock, _helpers/categorical-color, _helpers/status-color, _helpers/nice-ticks, _helpers/level-of-detail]
---
# How price alone raises suspicion

## 1. Question & audience
"At what unit price does a listing start to look economically implausible on each channel?" People who tune the risk
model and moderators learning *why* a listing scored high. Literacy tier: B ([C-1 literacy tiers](../_conventions.md#c-1-audience-and-literacy-abstraction)); reading aids in section 2.
**Consolidation check:** it explains one of four score components, as does the inactivity curve → candidate to merge
into one "Why was it scored?" panel (see `risk/index.md`). Kept standalone until then.

## 2. What the viewer sees
**Owners:** [C-1 reading aids](../_conventions.md#c-1-audience-and-literacy-abstraction) · [C-2 frame](../_conventions.md#c-2-chart-frame) · [C-6 numbers and time](../_conventions.md#c-6-number-display-and-time)

| | meaning | unit / scale |
|---|---|---|
| X | unit price = price ÷ quantity | USD per unit, **log scale**, ticks from `nice-ticks` |
| Y | **economic shock**: how strongly price alone points to risk | 0–100 %, starts at 0; `percent` (display per [C-6](../_conventions.md#c-6-number-display-and-time)) |

- **Frame (C-2):** title states the question · description "How the unit price compares with what is typical on each channel" · caption "typical prices from the last 30 days" · as-of.
- Number format: the unit price is `currency (USD)` and the shock is `percent`, both displayed per [C-6](../_conventions.md#c-6-number-display-and-time).

**Reading aids (tier B, C-1)**

| slot | this chart |
|---|---|
| plain title | "How price alone raises suspicion" |
| how to read | "Each step right is a multiple of the channel's typical price, not a fixed amount; higher on the curve means price alone looks more suspicious." |
| takeaway | generated: "Typical on <channel> is $<x>/day; price alone becomes high risk above about $<y>/day." |
| simpler view | a table of the marked listings (listing, unit price, shock, verdict) under the chart |

## 3. Marks & layers
**Owner:** [C-13 mark vocabulary and rules](../_conventions.md#c-13-mark-vocabulary-and-drawing-rules)

| # | drawable (role) | represents | source | drawn when | label |
|---|---|---|---|---|---|
| 1 | **Shock curve** (model curve, one per channel) | economic shock as a function of the unit price, for that channel's learned baseline | `curve` | always | legend = channel |
| 2 | **Typical-range bar** (interquartile range bar, on the x-axis) | where the middle half of the channel's real listings sit | `typical` | always, per channel | legend "Typical prices (middle half)" |
| 3 | **Typical-price tick** (reference line, short) | the channel's typical (median) unit price | `baseline` | always | direct "typical $<x>" |
| 4 | **Severity bands** (zones) | readability thresholds on the y-axis: low < 20 %, rising 20–60 %, high > 60 % | constants | always | labelled at the edge |
| 5 | **Listing marker** (observation point) | one listing at its own rate and shock, **on its own channel's curve**; status color = verdict | `markers` | the top 5 review-queue listings by score | compact verdict key |
| 6 | **Marker label** (annotation) | listing id and unit price; at most 5 labelled, nudged apart | `markers` | with #5 | direct |
| 7 | **Edge pin** (annotation) | a listing whose rate is off the grid; the true value is in the tooltip | `markers` | unit price outside the grid | tooltip |

`[EXCEPTION]` **#1 is smoothed** — the curve is a continuous function evaluated on a dense grid (about 40 points), so smoothing invents nothing; it never leaves 0–100 % (deviates from [rule M2](../_conventions.md#c-13-mark-vocabulary-and-drawing-rules): default is straight segments).
`[EXCEPTION]` **x-axis is logarithmic**, ticks from `nice-ticks` on a log scale — the shock depends on multiples of the typical price, not on differences (deviates from [rule M8](../_conventions.md#c-13-mark-vocabulary-and-drawing-rules): default axes are linear). The estimated-baseline treatment is in States.

## 4. Data it needs
**Owners (clean entities):** [`listing`](../_inputs/listing.md)

- **Shape:** function over a log-spaced grid (about 40 points across the channel's observed range plus headroom), evaluated per channel; baselines from a 30-day rolling window; markers from the queue.
- **Freshness:** baselines recomputed daily; markers live.
- **Volume:** about 40 curve points per channel and at most 5 markers; the baseline is computed over the channel's last 30 days of listings (compute cost, done before the view), not drawn ([`level-of-detail`](../_helpers.md#level-of-detail)).
- **Uses (clean):** [`listing`](../_inputs/listing.md): `price_point_usd`, `quantity` ; the review queue for the listings to mark.
- **View-ready structure:**

```
RateCurveView
  grid      = <log-spaced rates, USD/unit>
  channels = <list>
    each channel:
      baseline  = <typical unit price, spread, number of listings used, learned | estimated>
      typical   = <low, high of the middle half of real listings>
      curve     = <shock percent at each grid rate>
  markers   = <list>
    each marker:  listing id, channel, unit price, shock percent, verdict
```

## 5. Calculation
**Owners:** [`unit-price`](../_metrics/unit-price.md) · [`robust-log-shock`](../_algorithms/robust-log-shock.md)

```
FOR EACH channel:
    baseline ← robust-log-shock baseline (30-day median and MAD in log space, high_risk listings excluded)
    FOR EACH grid rate r:
        curve[r] ← round(100 × shock(r, baseline))            # see _algorithms/robust-log-shock
    typical ← 25th and 75th percentile of real unit prices in the window
FOR EACH selected listing: rate ← unit-price ; shock ← shock(rate, its channel's baseline)
```

## 6. Parameters
Shock parameters (k, z0, dispersion, minimum sample) live in `robust-log-shock`. Chart-level: grid ≈ 40 points · typical band = middle half · zones at 20 % and 60 % (readability thresholds, not model thresholds; tunable).

## 7. More than one series or variable
**Owners:** [C-3 series modes](../_conventions.md#c-3-multiple-series-and-variables-abstraction) · [`categorical-color`](../_helpers.md#categorical-color) · [`status-color`](../_helpers.md#status-color) · [`nice-ticks`](../_helpers.md#nice-ticks)

Series: channels. Presentation: default modes (C-3); curve colors from `categorical-color`, marker fills from `status-color` (verdict). Markers always sit on **their own channel's** curve (rule M1); with `small-multiples` a marker appears only in its channel's panel.

## 8. States
**Owner:** [`_states.md` § States](../_states.md#states): states, conditions and thresholds are defined there; this section only maps them to treatments.

| state (scope here) | treatment | what the viewer sees |
|---|---|---|
| `NO_DATA` (chart) | `replace` | "No pricing baseline yet" |
| `ESTIMATED` (series, `baseline-pool`) | `annotate` | the curve is drawn as estimated; legend "<channel> (estimated)"; tooltip "<n> listings so far" |
| `NULL` (listing: quantity unknown) | `hide` | the listing is not plotted; note "<n> listings not placed (no quantity)" |

## 9. Interaction
**Owners:** [`_interactions.md` § Catalog](../_interactions.md#catalog) · page filters: [`index.md` § Page filters](index.md#page-filters-f)

| alias | fills |
|---|---|
| H | tooltip fields: on the curve: rate · multiple of the channel's typical price · shock · on a marker: listing id · unit price · shock · verdict · on the typical-range bar: channel · middle-half range · number of listings · guide: vertical line plus a drop line to the y readout |
| S | selectable: channels (markers follow their channel) |
| F | page filters (`risk/index.md`) |

**URL parameters:** `channels`.

## 10. Worked example
| listing | price / quantity | unit price | channel typical | z | shock |
|---|---|---|---|---|---|
| L-1001 (spam-like) | $10,000 / 4 | $2,500 | $42 | 4.24 | **97 %** |
| L-1002 (protected, long listing) | $5,000 / 90 | $55.6 | $42 | 0.29 | **9 %** |
| L-1003 (control) | $4,000 / 30 | $133.3 | $105 | 0.25 | **9 %** |

Grid check at $60/unit: Channel A 10 %, Channel B 17 %, Channel C 3 %. At $2,500/unit: 97 % / 98 % / 90 %.
Typical prices used: 42 / 30 / 105 USD per unit with a log-spread of 0.964 (log MAD 0.65).

## 11. Reading guide
Below about twice the typical price the shock is near zero; above about 23 × it is near certain. This is **one of four** signals: a high shock without inactivity, seller-account or description evidence is not risk, and a protected description (specificity ≥ 0.75) is discounted afterwards. The same dollar amount means different things on different channels.

## 12. Open decisions
- Price point for ranges: geometric mean (assumed) or the maximum (more conservative)?
- Currency conversion: pegged or unit price for non-USD channels?
- Merge with the inactivity curve into one component explainer?
- **Departs from the source prototype:** the typical prices and the dispersion were typed-in constants and the annotations were typed by hand; production learns the baselines per channel from the last 30 days and marks real listings. Confirm.
