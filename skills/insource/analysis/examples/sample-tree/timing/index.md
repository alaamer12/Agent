# timing/

| chart | kind | data shape | file |
|---|---|---|---|
| When listings are listed (weekly 24×7 grid + 24-hour curve) | aggregate | cyclic calendar: weekday × hour | [heatmap](heatmap.md) |
| payday cycle | pending | | |

## Page filters (F)

Filters follow the **F** pattern defined in [`_interactions.md`](../_interactions.md#catalog); the parameter names are in its registry.

`channels`, `zone` (time zone). Every chart on this page honors them, including the pending payday chart, which uses the same zone and day boundary; charts say only if they do not.
