# Case — Bound a query to the returned window

Domain: performance (transfer volume, operation count).

## Situation

A detail endpoint returns the latest 90 records. The handler fetches the full history, sorts it, and slices the result in memory.

## Evidence

- Storage rows fetched: 3,650.
- Rows returned: 90.
- Output digest: stable.
- Existing index supports the filter and timestamp order.

## Competing hypotheses

1. **The read is unbounded.** The endpoint asks storage for the full history and narrows in memory. *Falsifier: the query already carries a limit and still scans 3,650 rows.*
2. **The projection is too wide.** The row volume is unavoidable but the selected columns are mostly unused. *Falsifier: row count is high, not byte count per row.*
3. **The sort is the cost.** Storage already returns the needed order and the in-memory sort is redundant. *Falsifier: the query plan sorts before returning.*

The observations support (1): fetched rows are three orders of magnitude above returned rows, and the existing index covers both the filter and the order.

## Experiment

Ask storage for only the latest page, using the existing index and response contract, then reverse the page if the public order is ascending.

- Add a descending limited query.
- Project only consumed fields.
- Skip total-count work when counters are unused.
- Reverse the bounded page for the existing response order.
- Leave the separate full-history endpoint unchanged.

## Verification

- Test 0, 1, 89, 90, 91, and 3,650 records.
- Assert identical latest values and timestamps.
- Assert at most 90 rows are fetched.
- Assert the full-history endpoint still returns all rows.

## Result

- Rows fetched: 3,650 → 90.
- Output digest: identical.
- Timing: improved, but the verdict rests on the deterministic row count.

## General lesson

Push the work to the boundary that can bound it. A limit applied after the data has already crossed the boundary is a presentation detail, not a bound.
