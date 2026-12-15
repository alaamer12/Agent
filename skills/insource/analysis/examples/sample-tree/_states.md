# Data states (single owner of definitions)

**Abstraction** half of the pattern. This file defines each data state, the condition that triggers it and the
thresholds, once. It says nothing about how a chart looks. **Concrete** half: each chart's *States* section maps the
states that apply to it onto a **treatment** (vocabulary below) and says what the viewer sees. A chart never
redefines a state, a condition or a threshold.

## Scope levels

| scope | meaning |
|---|---|
| chart | the whole dataset the chart reads |
| series | one channel or entity inside the chart |
| unit | one point, day, cell, milestone or listing |

## Thresholds (named; changing one changes every chart that uses it)

| name | meaning | default |
|---|---|---|
| `MIN_HISTORY_DAYS` | days of observed history below which a time-based chart has **low history** | 14 days |
| `MIN_ROWS` | eligible rows in the chart's window below which volume is **low** | 100 rows |
| `COVERAGE_WARN` | share of rows excluded, or lacking the needed precision, above which coverage is **partial** | 30 % |
| `STALE_AFTER` | age of the last successful ingestion, in ingestion cycles | 2 cycles |
| `MAX_MARKS_PER_VIEW` | marks (one visual object per datum) above which a chart reduces its representation | **from `_context.md`** (measured or asked); this example project: 2,000 |

**Unit sample minimums** (below them a unit is **too few**):

| unit type | counts | default |
|---|---|---|
| `day-denominator` | listings in one day's rate denominator | 20 |
| `at-risk` | listings under observation at one survival milestone | 30 |
| `cell-sample` | listings behind a median in one grid cell | 5 |
| `baseline-pool` | listings in a channel's learned-baseline window | 200 |

A chart that needs a different value says so as an `[EXCEPTION]` with the reason.

## States

| id | state | scope | condition |
|---|---|---|---|
| `NO_DATA` | no data | chart, series | zero eligible rows in the window |
| `LOW_HISTORY` | low history | chart | observed history is shorter than `MIN_HISTORY_DAYS` (and not zero) |
| `LOW_VOLUME` | low volume | chart, series | fewer than `MIN_ROWS` eligible rows in the window (and not zero) |
| `HIGH_VOLUME` | high volume | chart, series | a one-object-per-datum rendering would need more than `MAX_MARKS_PER_VIEW` marks |
| `TOO_FEW` | too few | unit | the unit's sample is below its unit sample minimum |
| `ESTIMATED` | estimated | series | a model parameter fell back to its default because its sample (`baseline-pool`) was below the minimum |
| `UNSUPPORTED` | unsupported | series, field | the channel cannot supply a field the chart needs (whole measure, or only some inputs) |
| `PARTIAL_COVERAGE` | partial coverage | chart, series | the share of rows excluded or lacking the needed precision exceeds `COVERAGE_WARN` |
| `NULL` | unknown | unit | the value could not be observed (outage, hidden field); **not** zero |
| `ZERO` | zero | unit | the value was observed and is 0; a real value |
| `PROVISIONAL` | provisional | unit | the metric's maturity condition (owned by the metric or entity) is not yet met; the value will still change |
| `STALE` | stale | chart | the last successful ingestion is older than `STALE_AFTER` |
| `ERROR` | error | chart | loading or computation failed |

**Aggregation rules (apply everywhere):** `NULL`, `UNSUPPORTED` and `TOO_FEW` units are **excluded** from aggregates, never
counted as 0 · `ZERO` is included · `PROVISIONAL` is included and flagged.
**Precedence at chart scope:** `ERROR` > `NO_DATA` > `LOW_HISTORY` > `LOW_VOLUME` / `HIGH_VOLUME` > the rest. Unit-level states are independent of it.

## Treatment vocabulary (what a chart may do)

| treatment | meaning |
|---|---|
| `replace` | the chart (or the affected panel) is replaced by a message |
| `reduce` | the chart is drawn, with the affected part withheld, muted or simplified |
| `aggregate` | the data is summarized (binned, shaded by density, downsampled) instead of one mark per datum, and the chart says so |
| `hide` | the affected element or series is omitted and named in a note |
| `annotate` | the affected mark is drawn and visibly marked (marker, caption, tooltip) |
| `warn` | the chart is drawn unchanged, with a notice |
| `none` | nothing special: the value is drawn as any value |

Default for `ERROR` and `STALE`: C-10 in `_conventions.md` (inline message; as-of turns amber). A chart lists them
only when it differs. Default visual identity of each treatment (muted, hatched, hollow…) belongs to the design system.

## How a chart's States section reads

One row per **applicable** state, by id: `state (scope in this chart) · treatment · what the viewer sees`. States that
do not apply are omitted. Messages are the chart's own wording.
