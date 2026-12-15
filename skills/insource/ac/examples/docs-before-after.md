# Example: docs (AC-1, AC-3, AC-12, AC-14)

## Before: three chart docs each define the state *and* its look

`charts/chart-a.md`
```
## States
Low history means fewer than 14 days of data. Alerts are withheld and a notice is shown.
If the last ingestion is older than 2 cycles, the as-of label turns amber.
- **Stale**: data older than two ingestion cycles
```
`charts/chart-b.md`
```
## States
Low history means fewer than 14 days of data, so the whole chart is replaced by "Need more history".
If the last ingestion is older than 2 cycles the as-of label turns amber.
- **Stale**: the last ingestion is too old to trust
```
`charts/chart-c.md` repeats the same two sentences again.

What the scanner reported: `duplicate-region` / `repeated-sentence` (AC-1), `repeated-literal` `14 days` with a high
same-context share (AC-2), `term-definition` "stale" **diverged** (AC-12), a repeated treatment list (AC-3).
What the read-through added: the *definition* of the state and the *look* chosen by each chart are mixed (AC-14).

## After: one owner with stable anchors, concretes that point back to it

`_states.md` (the owner). Every defined item has its own heading, so a concrete can link straight to it.
```
# Data states

## Thresholds
MIN_HISTORY_DAYS = 14        STALE_AFTER = 2 ingestion cycles

## States
### LOW_HISTORY
Condition: observed history < MIN_HISTORY_DAYS.
### STALE
Condition: last successful ingestion older than STALE_AFTER. Default treatment: the as-of label turns amber.

## Treatments
replace · reduce · hide · annotate · warn · none      (closed vocabulary)
```

`charts/chart-a.md`
```
## States
**Owner:** [`_states.md` § States](../_states.md#states): conditions and thresholds are defined there; this section only maps them.

| state | treatment | what the viewer sees |
|---|---|---|
| [`LOW_HISTORY`](../_states.md#low_history) | `reduce` | alerts withheld; caption "alerts need <MIN_HISTORY_DAYS> days" |
```
`charts/chart-b.md`
```
## States
**Owner:** [`_states.md` § States](../_states.md#states)

| state | treatment | what the viewer sees |
|---|---|---|
| [`LOW_HISTORY`](../_states.md#low_history) | `replace` | "Need more history" |
```
`charts/chart-c.md`
```
## States
**Owner:** [`_states.md` § States](../_states.md#states)

| state | treatment | what the viewer sees |
|---|---|---|
| [`LOW_HISTORY`](../_states.md#low_history) | `warn` | notice only |

`[EXCEPTION]` STALE: this chart also freezes the guide line, because it is a live view and must not look current
(deviates from the default treatment in [`_states.md` § STALE](../_states.md#stale)).
```

## The reference rule (what makes this a correct concrete)

Each concrete section starts with an **`Owner:` line**: a relative link, with an anchor, to the owner section it fills. The
ids are written exactly as the owner names them (so they can be searched and checked), and the `[EXCEPTION]` names the owner
rule it deviates from. Without that line a reader cannot tell whose definition `LOW_HISTORY` is, and the file has quietly
become a second source of truth. In code this reference is forced on you (an import or a call); in docs nothing forces it, so
it is an explicit obligation (`references/pattern.md`, rule 11) and it is checked.

## What made it safe

- **References checked:** `verify.py refs --owner _states.md --scope charts` reports any file that uses `LOW_HISTORY` or `STALE` without linking to the owner. (A first draft of this very example showed `chart-b` without its `Owner:` line; the check is what keeps that from shipping.)
- **Links resolve:** the link check passes, including the new anchors (`#low_history`, `#stale`).
- **Nothing lost:** the literal inventory shows `14 days` and the stale wording still exist (moved to the owner).
- **Divergence decided, not merged silently:** "too old to trust" vs "older than two cycles" was surfaced; the owner kept the measurable condition.
- **The three charts chose different treatments for one state**: proof that the owner defines the state and each chart owns the look (AC-14 was real, not ceremonial).

## What the change achieved

Changing the threshold: 3 files → 1. A fourth chart: one table row plus its `Owner:` line. A new treatment: added once in the owner.
Asking "where does this state come from?": answered by a link, in every chart.
