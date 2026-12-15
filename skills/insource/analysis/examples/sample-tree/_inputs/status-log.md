# Input: `status-log` (clean entity, append-only)

**Basis:** stated — described by the data owner; not yet observed in a running system (open decision O-4).

One row per successful observation of one listing by the lifecycle re-poller.

## Raw
The status label shown on the channel page at each poll, in the channel's own (often in a non-Latin script) vocabulary.
Poll cadence is per channel and sets the exit-time uncertainty (open decision O-4 in `index.md`).

## Clean
| field | note |
|---|---|
| `listing_id` | link to `listing` |
| `observed_at` | UTC fetch time of the poll |
| `status` | mapped to the shared status vocabulary through a per-channel mapping table |
| `offers_count` | optional, powers velocity charts |

A failed fetch is **not** an observation and never writes a status.

## Derived per listing
| field | rule |
|---|---|
| `exit_open_at` | `observed_at` of the first snapshot whose status is not `open`; null if never seen |
| `last_seen_open_at` | `observed_at` of the last snapshot with status `open` |
| `poll_gap` | `exit_open_at − last_seen_open_at` = exit-time uncertainty |
| `vanished` | listing disappears while last status was `open` |

Rules: S1 status only from successful polls · S2 a later regression (sold → open) stays in the log, `exit_open_at` keeps the first exit · S3 `poll_gap` > 24 h marks the listing `coarse`, counted under the survival chart.
