---
name: How long listings stay open
page: /admin/lifecycle
kind: derived
data-shape: durations with right-censoring, summarized as a survival curve at fixed milestones
interaction: interactive
variations: none
uses: [_inputs/listing, _inputs/status-log, _algorithms/kaplan-meier, _helpers/categorical-color, _helpers/nice-ticks, _helpers/level-of-detail]
---
# How long listings stay open

## 1. Question & audience
"If I watch a listing, how likely is it still open after 1 h, 24 h, 7 d, and how does that differ by channel?"
Operators deciding **when to act on a listing** (promote, review, follow up). Literacy tier: B ([C-1 literacy tiers](../_conventions.md#c-1-audience-and-literacy-abstraction)); reading aids in section 2.
**Consolidation check:** the funnel (what happened to listings) and time-to-sale quantiles answer different
questions (outcome, speed); this chart answers *timing of exit*. It stays separate.

## 2. What the viewer sees
**Owners:** [C-1 reading aids](../_conventions.md#c-1-audience-and-literacy-abstraction) · [C-2 frame](../_conventions.md#c-2-chart-frame) · [C-6 numbers and time](../_conventions.md#c-6-number-display-and-time)

| | meaning | unit / scale |
|---|---|---|
| X | time since the listing was listed | hours → days; **non-linear** (log-like) scale with ticks at the chart's milestones (Parameters) so early hours are not crushed |
| Y | share of listings **still open** | 0–100 %, starts at 0; `percent` (display per [C-6](../_conventions.md#c-6-number-display-and-time)) |

- One curve per channel, falling left to right, with a marker on each milestone (see Marks & layers for every drawable).
- Between milestones the line is drawn as **straight segments, not flat steps** (steps between sampled milestones would claim nothing changes between them).
- Frame (C-2): description "Share of listings still open over time since listing", cohort window and as-of.

**Reading aids (tier B, C-1)**

| slot | this chart |
|---|---|
| plain title | "How long listings stay open" |
| how to read | "Each point shows the share of listings still open that long after listing; lower means more have been sold or closed." |
| takeaway | generated: "Half of <channel> listings are gone within <duration>." |
| simpler view | a milestone table under the chart (milestone × channel, with the number of listings under observation) |

## 3. Marks & layers
**Owner:** [C-13 mark vocabulary and rules](../_conventions.md#c-13-mark-vocabulary-and-drawing-rules)

| # | drawable (role) | represents | source | drawn when | label |
|---|---|---|---|---|---|
| 1 | **Survival function S(t)** (data series, one per channel) | share of the cohort still open at each elapsed time since listing | `still_open_pct` | channel supplies exit times | legend = channel; direct label at the line's end |
| 2 | **Milestone marker** (data-point marker) | the estimate at one of the 7 decision times | `still_open_pct`, `at_risk` | each milestone with data | milestone ticks on the x-axis |
| 3 | **Value callout** (annotation) | the estimate in words at each milestone of the channel left selected through S | `still_open_pct` | one channel selected, ≥ 3 milestones visible | direct |
| 4 | **Median-survival reference line** (reference line) | y = 50 %: the level at which half the cohort has left | constant | always | "half gone" at the edge |
| 5 | **Auto-close marker** (reference line + annotation) | the channel's automatic closing time (21 days) | channel rule | channels that auto-close | tag "auto-close" in the header strip |

`[EXCEPTION]` **x-axis is non-linear** (log-like, ticks at the milestones from Parameters) — a linear axis would crush the first hours, where the decision is made (deviates from [rule M8](../_conventions.md#c-13-mark-vocabulary-and-drawing-rules): default axes are linear).
Not drawn: censoring ticks (the at-risk counts in the milestone table carry the same information for this audience). Treatments of too-few, null and unsupported data are in States.

## 4. Data it needs
**Owners (clean entities):** [`listing`](../_inputs/listing.md) · [`status-log`](../_inputs/status-log.md)

- **Shape:** one `(duration, exited?)` per listing; summarized to 7 milestone values per channel per tier.
- **Span:** cohort = listings created in the last 60 days (fixed). Follow-up reaches 21 days; recent listings contribute through censoring.
- **Freshness:** with every re-poll; the 24 h+ milestones change slowly, the first hours change daily.
- **Volume:** the cohort can hold many listings, but the view receives 7 milestone values per channel; the cost is in the **calculation** (Kaplan–Meier over the cohort, done before the view), not in drawing ([`level-of-detail`](../_helpers.md#level-of-detail)).
- **Uses (clean):** `listing` (`listed_at`, `status`) and `status-log` (`exit_open_at`, `last_seen_open_at`, `poll_gap`), both in [`_inputs/`](../_inputs/listing.md).
- **View-ready structure** (per channel per tier):

```
SurvivalView
  channel    = <registry id>
  tier        = <"All" or a price tier>
  cohort      = <window label, number of listings>
  milestones  = <7 items, ascending by elapsed time>
    each milestone:
      elapsed       = <duration label, e.g. "24 h">
      still_open_pct = <percent> | null            # null where the milestone is TOO_FEW
      at_risk       = <count under observation>
  coarse_note   = <count of listings with poll gap > 24 h>
  unsupported   = <channels that cannot supply exit times>
```

## 5. Calculation
**Owners:** [`kaplan-meier`](../_algorithms/kaplan-meier.md)

```
cohort ← listings of channel & tier listed within the window
FOR EACH listing:
    IF it left open: duration ← exit_open_at − listed_at ; exited ← yes
    ELSE:            duration ← last_seen_open_at − listed_at ; exited ← no   # censored
run Kaplan–Meier (see _algorithms/kaplan-meier)
FOR EACH milestone m: still_open_pct ← 100 × S(m), null if the milestone is TOO_FEW (`at-risk`)
takeaway ← earliest milestone where S ≤ 50 %, in words
```

## 6. Parameters
Algorithm parameters live in `kaplan-meier`. Chart-level:

| name | value | reason |
|---|---|---|
| cohort | listings created in the last 60 days | enough follow-up for the 21-day milestone, still recent |
| milestones | 1 h · 6 h · 24 h · 72 h · 7 d · 14 d · 21 d | the decision points of an operator |

## 7. More than one series or variable
**Owners:** [C-3 series modes](../_conventions.md#c-3-multiple-series-and-variables-abstraction) · [`categorical-color`](../_helpers.md#categorical-color) · [`nice-ticks`](../_helpers.md#nice-ticks)

Series: channels. Presentation: default modes (C-3). Series colors come from `categorical-color`. **Tier** is a page filter (F), not a second dimension: changing it recomputes the chart.

## 8. States
**Owner:** [`_states.md` § States](../_states.md#states): states, conditions and thresholds are defined there; this section only maps them to treatments.

| state (scope here) | treatment | what the viewer sees |
|---|---|---|
| `NO_DATA` (chart) | `replace` | "Waiting for multi-snapshot history" |
| `LOW_HISTORY` (chart) | `warn` | milestones are drawn; note "history is still building, later milestones may be missing" |
| `TOO_FEW` (milestone, `at-risk`) | `reduce` | the milestone marker is hollow, the segment into it muted, nothing interpolated beyond it; message "n = <n>, too few" |
| `UNSUPPORTED` (series: exit times) | `hide` | the channel is named in a note; no curve |
| `PARTIAL_COVERAGE` (listings polled less often than daily) | `warn` | caption "<n> listings observed less often than daily" |

## 9. Interaction
**Owners:** [`_interactions.md` § Catalog](../_interactions.md#catalog) · page filters: [`index.md` § Page filters](index.md#page-filters-f)

| alias | fills |
|---|---|
| H | tooltip fields: milestone · channel · % still open · listings under observation out of the cohort · for the 21-day point of an auto-closing channel: "ends at 0 because the channel auto-closes" · guide: snaps to the nearest milestone |
| S | selectable: channels; the one left selected gets the value callouts |
| F | page filters (`lifecycle/index.md`): `channels`, `tier` |

**URL parameters:** `channels`, `tier`.

## 10. Worked example (10 listings on one channel)
| id | duration (h) | exited? |
|---|---|---|
| A | 0.4 | yes |
| B | 0.8 | yes |
| C | 2.5 | yes |
| D | 5 | yes |
| E | 8 | yes |
| F | 20 | yes |
| G | 30 | **no (still open)** |
| H | 50 | yes |
| I | 70 | **no (still open)** |
| J | 100 | yes |

| t (h) | at risk | exits | S |
|---|---|---|---|
| 0.4 | 10 | 1 | 0.900 |
| 0.8 | 9 | 1 | 0.800 |
| 2.5 | 8 | 1 | 0.700 |
| 5 | 7 | 1 | 0.600 |
| 8 | 6 | 1 | 0.500 |
| 20 | 5 | 1 | 0.400 |
| 50 | 3 | 1 | 0.267 |
| 100 | 1 | 1 | 0.000 |

Milestones: 1 h → **80 %**, 6 h → **60 %**, 24 h → **40 %**, 72 h → **27 %**. Ignoring G and I (dropping them) would give 12.5 % at 72 h, overstating how fast listings leave.

## 11. Reading guide
"40 % still open at 24 h" does **not** mean "40 % are never sold": leaving open includes manual closes and the day-21 auto-close. For sales, read the funnel. A shallow early slope = a long window to act; a steep one = act in the first hours.

## 12. Open decisions
- **O-3** Are manual closes "leaving open" (this chart) or censored (so it means *time to sale*)?
- **O-4** Poll cadence per channel (sets exit-time accuracy).
- Should an uncertainty band be offered? It is not part of the chart today.
- **Departs from the source prototype:** the milestone values were typed in; production derives them with Kaplan–Meier, which accounts for listings still open. Confirm.
