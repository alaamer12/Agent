# Data verification: learn the data, never presume it

A chart spec is only as good as its description of the data. Do not assume the data is raw or already processed, that a
field exists, or what its units, grain or time zone are. Verify, then record **how** you know (the Basis line in the input file).

**Standing note:** the sources, tools and situations named here are *illustrative* (written `[like this]`); real projects mix
them, and any equivalent or hybrid is equally valid.

## Contents
- Which situation · Observe · Learning test · Stated · A prototype or demo source · What to learn · Raw or processed? · Safety · Recording

## Which situation, per entity

| situation | what to do |
|---|---|
| the system is running, or its code, schema, fixtures, API specs or sample files are available | **observe** |
| the system (or that data source) is not built yet, but a source can be sampled | **learning test** |
| neither: only the user can describe it | **stated** |

These situations overlap in practice (a half-built system, one source live and another not): combine the approaches per entity and say which applies to each.

## Observe (the system already has the data)

Inspect, read-only, in this order and stop when the questions below are answered:
1. Schemas and models: `[migrations]` · `[data-model or ORM definitions]` · `[type definitions]` · `[API or message schemas]` · `[table and column definitions]` · `[warehouse or transformation models]` · `[the columns of a notebook, spreadsheet or export]`.
2. Existing data access: queries, views, endpoints, ETL or transformation code, existing chart code (what it asks for).
3. Samples: `[fixture or export files]` · `[a handful of API responses]` · `[a bounded read-only query: a row limit, a dataframe head, a limited document-store query]` · `[log excerpts]`.
4. Profile what you can: record count, field list and types, null share, distinct values per categorical field, min/max,
   time range, whether a field is monotonic (time ordering), duplicates. Use whatever profiling tool is at hand, or write a short throwaway script in any available language. Do not save the script into the docs.

## Learning test (the system is not built yet)

Design the smallest probe that answers the open questions, then run it.
1. **State the hypothesis and the questions**: "I need to know the time format of the listing date, whether the price is a range, and whether outcome timestamps exist."
2. **Ask permission** before touching anything external, authenticated, rate-limited or personal. Say what you will fetch and how much.
3. **Probe minimally**: a few records or pages per source, a read-only query, one file; never a bulk crawl. Respect terms of use, robots rules and rate limits. If a source cannot be touched, treat it as stated.
4. **Record structure, not content**: field names, forms ("relative text like `18m ago`", "range `a–b`"), types, nullability, value ranges, distinct-value counts. Do not copy personal data, secrets or full records into the docs; anonymize any example value.
5. **Write the result as `probed`** with what, when and how many samples, and list what the probe could not show as open decisions.

## Stated

Take the user's description, restate it back as a short field list, and mark the Basis **stated**. Ask them to confirm
anything that would change a calculation (units, grain, time zone, what "null" means). Unverified statements also go to open
decisions so they are visible later.

## A prototype or demo source

When the source is a prototype, a mock-up or a demo file (for example a single HTML dashboard), the numbers inside are often
**hard-coded samples**, and some charts may be decorative. The prototype focuses on delivering the idea fast, not on accuracy, so
treat its *structure* (labels, units, formulas, controls, text that defines a metric) as evidence of **intent** and its *values*
as illustrations. Ask whether the sample data has the shape of the real data (fields, grain, volume, nulls). The analysis then
specifies the **production** calculation, not the prototype's: where nothing in the source really computes a chart, design the
logic (`procedure.md`), and never present sample numbers as facts.

## What to learn (the checklist)

| question | why it changes the spec |
|---|---|
| fields, types, units, currency | formulas and axis units |
| grain (event, row per day, aggregate) and time zone | bucketing and day boundaries |
| time range and update cadence (batch or live) | default window, freshness, provisional states, refresh cost |
| **volume**: rows now, typical and maximum, and growth; **cardinality** of each categorical field | series modes, top-N, color helpers, and whether one mark per datum is viable (`discovery.md`, scale) |
| nulls: unknown vs zero vs hidden by the source | state treatments (`NULL`, `ZERO`, `UNSUPPORTED`) |
| capabilities per source (what each source cannot supply) | `UNSUPPORTED` handling, re-normalization |
| duplicates, corrections, late-arriving data | maturity conditions, `PROVISIONAL` |
| quality and noise, outliers | outlier decisions, cleaning rules |
| schema drift and unknown/dynamic fields | what the chart does with a field it has not seen |
| identifiers and joins between entities | derived entities |

## Raw or processed?

Decide, do not assume. Ask of the data the chart will receive:
- Does a **pipeline** exist that cleans and aggregates it (transformation code, views, a backend that returns aggregates)? Then document the entity as the pipeline outputs it, and describe its raw layer only if that layer is visible and owned by this project.
- Does the chart receive **row-level** data it must aggregate itself? Then the aggregation belongs in the chart's Calculation and the cleaning rules belong in `_inputs/`.
- Is there **no pipeline yet**? The `_inputs/` file is the **requirement** for it: the raw forms (probed or stated), the clean shape the charts need, and the rules between them.

In all cases the chart file describes only the processed data it uses.

## Safety

Read-only always. Never write to, delete from or modify a data source. Never run heavy queries against production without
asking. Never put credentials, tokens, personal data or complete records in the docs. If access is denied or unclear, say so
and fall back to the stated situation for that entity.

## Recording

At the top of each `_inputs/<entity>.md`:

```
**Basis:** observed — <what you read: schema file, 3 sample payloads, a bounded 100-row sample query, on <date>>
```
(or `probed — <probe, sample size>`, or `stated — <by whom>, not yet observed`). Anything unverified is also an open decision.
