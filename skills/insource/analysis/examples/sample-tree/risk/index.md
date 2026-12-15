# risk/

| chart | kind | data shape | file |
|---|---|---|---|
| Risk inflow and surge alert | derived | daily time series + learned baseline | [flow](flow.md) |
| How price alone raises suspicion | model-curve | function over a range, channel baselines learned from data | [price-curve](price-curve.md) |
| inactivity curve · archetype mix · hourly arrival profile (split from flow) | pending | | |

Model behind the page: a four-signal risk score (price shock, inactivity, seller account, description) re-normalized over
the signals a channel can supply. Components are charted individually; the final score lives in the review
queue.

**Consolidation note:** price-curve and the pending inactivity curve both *explain a score component*. When the
inactivity chart is documented, evaluate merging them into one "Why was it scored?" panel (small multiples, one
mini-curve per component, with the selected listing marked on each).

## Page filters (F)

Filters follow the **F** pattern defined in [`_interactions.md`](../_interactions.md#catalog); the parameter names are in its registry.

`channels`. Every chart on this page honors them; charts say only if they do not.
