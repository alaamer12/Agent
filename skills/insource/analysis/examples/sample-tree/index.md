# Analysis map: Marketplace Admin (example)

Global decisions: [`_conventions.md`](_conventions.md) · interactions: [`_interactions.md`](_interactions.md) · data states: [`_states.md`](_states.md) ·
helpers: [`_helpers.md`](_helpers.md) · what discovery found: [`_context.md`](_context.md).
Documented: **5** charts (more are pending).

## How to read this tree

*This example documents a web admin. On other platforms the URL parameters become route or deep-link parameters, hover becomes the platform's pointer or long-press behaviour, and tokens come from that platform's theme system; the structure stays the same.*

One file per chart under its page folder. Anything shared is defined once in an underscore-named file and **filled in** by
the charts (the chart files state only what is specific to them). The chart table below is derived from each chart's front
matter. Data layers: raw and cleaning rules live only in `_inputs/`.

## Documented charts

| chart | page | kind | data shape | interaction | variations | file |
|---|---|---|---|---|---|---|
| 14-Day Market Pulse | overview | aggregate | daily time series | interactive | none | [pulse](overview/pulse.md) |
| How long listings stay open | lifecycle | derived | durations with censoring → survival curve | interactive | none | [survival](lifecycle/survival.md) |
| Risk-flag inflow and surge alert | risk | derived | daily series + learned baseline and control limit | interactive | none | [flow](risk/flow.md) |
| How unit price alone raises suspicion | risk | model-curve | function over a log range | interactive | none | [price-curve](risk/price-curve.md) |
| When listings are created | timing | aggregate | cyclic calendar (weekday × hour) | interactive | weekly grid · 24-hour curve | [heatmap](timing/heatmap.md) |

No documented chart navigates, so none has a Redirections subsection (and no pages documentation was found, see `_context.md`).

## Shared files

| kind | files |
|---|---|
| inputs | [listing](_inputs/listing.md) · [status-log](_inputs/status-log.md) · [risk-listing](_inputs/risk-listing.md) |
| metrics | [daily-listed-volume](_metrics/daily-listed-volume.md) · [same-day-sale-rate](_metrics/same-day-sale-rate.md) · [unit-price](_metrics/unit-price.md) |
| algorithms | [kaplan-meier](_algorithms/kaplan-meier.md) · [guarded-ewma](_algorithms/guarded-ewma.md) · [robust-log-shock](_algorithms/robust-log-shock.md) |

## Not yet documented

Charts found by `map` that have no file yet are listed here by page (example rows):

| page | charts |
|---|---|
| lifecycle | funnel · offer velocity |
| risk | inactivity curve · hourly arrival profile (split from flow, `risk-hourly`) · category mix |
| timing | day-of-month cycle |

## Open decisions (project level)

| id | decision | affects |
|---|---|---|
| O-1 | Audience literacy: assumed mixed; confirm whether operators read heatmaps and survival curves unaided | every chart's default view |
| O-2 | "Same-day sale": within 24 h of listing, or the same calendar day? | pulse |
| O-3 | Do manual closes count as leaving "open", or are they censored (curve = time to sale)? | survival |
| O-4 | Poll cadence per channel (sets exit-time accuracy; `status-log` is stated, not observed) | survival |
| O-5 | Detector spread floor for counts / share | flow |
| O-6 | "Flagged" = `high_risk` only, or plus `watch` | flow |
| O-7 | Interactions the project does not have today (click-through to a list or detail, zoom / pan, selectable windows): add them only if wanted, first to `_interactions.md`; a navigating click also needs an existing target page (none documented) | every chart |
| O-8 | Central state thresholds in `_states.md` are defaults; confirm or change them there, once | every chart that maps a state |
| O-9 | Compact notation for large counts (for example "12.3k") in tooltips and axes: not yet decided; until then counts show as whole numbers | every chart that shows counts |
| O-10 | Expected volume beyond one year is a projection, not a measurement; re-check `MAX_MARKS_PER_VIEW` against real growth | every chart whose volume grows |
