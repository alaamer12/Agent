---
name: <statement of the question the chart answers>
page: <page, from pages docs or the product's navigation>
kind: <e.g. [raw] · [aggregate] · [derived] · [model-curve], or the project's own>
data-shape: <e.g. [time series] · [cyclic calendar] · [durations with censoring] · [function over a range] · [categorical comparison] · [distribution], or your own>
interaction: <static | interactive>
variations: <none | list>
uses: [<_inputs/…>, <_metrics/…>, <_algorithms/…>, <_helpers/…>]
---
# <name>

## 1. Question & audience
"<the question in plain words>" Who asks it: <audience>. Literacy tier: <A | B> ([C-1](../_conventions.md#c-1-audience-and-literacy-abstraction)).
**Consolidation check:** <could this be a series, facet, table row or number elsewhere? why it stays separate>

## 2. What the viewer sees
**Owners:** [C-2 frame](../_conventions.md#c-2-chart-frame) · [C-6 numbers and time](../_conventions.md#c-6-number-display-and-time) <!-- tier B: add C-1 reading aids -->

| | meaning | unit / scale |
|---|---|---|
| X | <what> | <unit, scale, direction> |
| Y | <what> | <unit, scale, baseline> |

- **Frame:** title · description · chips · as-of (conventions C-2).
<!-- tier B only -->
**Reading aids (tier B)**

| slot | this chart |
|---|---|
| plain title | <…> |
| how to read | <one sentence> |
| takeaway | <generated sentence with placeholders> |
| simpler view | <variation, table or milestone table> |

## 3. Marks & layers
**Owner:** [C-13 mark vocabulary and rules](../_conventions.md#c-13-mark-vocabulary-and-drawing-rules)

| # | drawable (role) | represents | source | drawn when | label |
|---|---|---|---|---|---|
| 1 | <role> | <what it represents> | `<field>` | <condition> | <legend or direct label> |

Data-driven drawables only. The hover guide (H) and state treatments (section 8) are not listed.
`[EXCEPTION]` <only for a visual deviation from the conventions or design system — reason> (deviates from [<owner rule>](<link>))

## 4. Data it needs
**Owners (clean entities):** [`<entity>`](../_inputs/<entity>.md)

- **Shape / grain / span / freshness:** <…>
- **Volume:** <expected rows, series and marks per view (min, typical, max) with their basis; how the view-ready data is reduced as volume grows, by reference to [`level-of-detail`](../_helpers.md#level-of-detail); where aggregation happens>
- **Uses (clean):** `<entity>`: `<fields>`; entities live in `_inputs/`.
- **View-ready structure:**
```
<View>
  <field> = <description>
```

## 5. Calculation
**Owners:** [`<metric>`](../_metrics/<metric>.md) · [`<algorithm>`](../_algorithms/<algorithm>.md)

```
<ordered pseudo-code; link metrics and algorithms; rely on their defaults>
```
**Outliers:** *detect* … · *represent* … · *participate* …   (only if the chart has outliers)

## 6. Parameters
| name | value | reason |
|---|---|---|

## 7. More than one series or variable
**Owners:** [C-3 series modes](../_conventions.md#c-3-multiple-series-and-variables-abstraction) · [`categorical-color`](../_helpers.md#categorical-color)

Series: <entity>. Presentation: <default modes | `[EXCEPTION]` mode and reason>. Colors: `categorical-color`. <chart-specific rules>

## 8. States
**Owner:** [`_states.md` § States](../_states.md#states)

| state (scope here) | treatment | what the viewer sees |
|---|---|---|
| `<STATE>` (<scope>) | `<replace|reduce|hide|annotate|warn|none>` | <message / marker> |

## 9. Variations
<only if front matter lists any: when each applies · what changes · what stays the same>

## 10. Interaction
<only if interactive>
**Owners:** [`_interactions.md` § Catalog](../_interactions.md#catalog) · page filters: [`index.md` § Page filters](index.md#page-filters-f)

| alias | fills |
|---|---|
| H | tooltip fields: <…> · guide: <only if not the plain one> |
| S | selectable: <entities> |

`[EXCEPTION]` <only if behaviour differs from the catalog> (deviates from [<owner rule>](<link>))
**Shareable-state parameters:** <registry names>
<Redirections subsection ONLY if the chart navigates, and only to a page that exists>

## 11. Worked example
<real numbers a test can assert>

## 12. Reading guide
<how to read it; what it does not prove>

## 13. Open decisions
- <only what the owner must answer>
