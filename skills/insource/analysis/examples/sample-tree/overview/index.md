# overview/

| chart | kind | data shape | file |
|---|---|---|---|
| 14-Day Market Pulse | aggregate | daily time series | [pulse](pulse.md) |

KPI cards (discovered, fill rate, time-to-sale, throughput) are single numbers, not charts; their
definitions go in `_metrics/` when documented.

## Page filters (F)

Filters follow the **F** pattern defined in [`_interactions.md`](../_interactions.md#catalog); the parameter names are in its registry.

`channels`. Every chart on this page honors them; charts say only if they do not.
