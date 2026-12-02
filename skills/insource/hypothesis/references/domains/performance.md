# Domain Pack — Performance

A worked pack, not the subject of the skill. It exists because performance has cost classes and observations that are easy to get wrong, and because it is the most common way the loop is requested.

Everything here is illustrative. Select a mechanism only when live evidence names the cost, and keep the project's own stack, contracts, and constraints in charge.

## Cost classes and their closest observations

Use the observation closest to the causal mechanism. Prefer the deterministic count over the duration it produces.

| Cost class | Mechanism | Primary observation | Secondary observation |
|---|---|---|---|
| Transfer volume | duplicate requests | request count, shared in-flight count | latency, bytes |
| Transfer volume | serial dependency | dependency depth, critical-path waves | elapsed time |
| Operation count | N+1 reads or writes | operation count by collection or method | rows, latency |
| Operation count | unbounded read | rows scanned and rows fetched | bytes, query plan |
| Operation count | write loop | write requests or batch sends | transaction duration |
| Transfer volume | overfetch | bytes, fields, records | parse time |
| Transfer volume | cache miss | hit/miss, revalidation status | transferred bytes |
| CPU | repeated computation | invocation count, input cardinality | CPU time |
| Render | broad invalidation | affected subscribers or elements | render duration |
| Capacity | lifecycle leak | retained objects, listeners, nodes | heap growth |

A mechanism missing from this table is not invalid. Add it when its decisive observation is not already covered; do not force it into a neighboring row.

## Mechanism families

Each family is symptom → options → guardrails → reject-when. Options are families, not mandates.

### Round-trip reduction

**Symptoms:** serial requests, duplicate calls, chatty interfaces, per-record network operations.

**Options:** server-side composition, parallel independent reads, bounded read batch, request coalescing, aggregation layer, command/query consolidation.

**Guardrails:** authorization, freshness, failure isolation, request limits, cache keys, deterministic response mapping.

**Reject when:** one request hides unrelated failure domains, increases blast radius, or violates the owning boundary.

### Read batching versus write transactions

**Read batching** groups independent lookups. Items may fail independently and results map by position or key.

**Write transactions** preserve atomicity for related mutations. All changes commit or none do.

Never use a read-batch abstraction as proof of write atomicity. Never combine independent writes into one large transaction merely to reduce calls.

### Query bounding and projection

**Symptoms:** full-table reads followed by in-memory filtering, sorting, or slicing; payloads that carry unused fields.

**Options:** predicate pushdown, sort/limit pushdown, field projection, count skipping, keyset pagination, cursor pagination, covering index.

**Guardrails:** exact filter semantics, deterministic order, null behavior, locale and collation, authorization, unchanged public contracts.

**Proof:** compare query plans and rows scanned before/after. Do not add an index by intuition.

### Parallel fan-out

**Symptoms:** independent reads await one another; critical-path depth exceeds the real dependency graph.

**Options:** parallel async, bounded concurrency, pipeline stages, prefetch only proven dependencies.

**Guardrails:** never parallelize across auth or authorization gates; bound concurrency; propagate cancellation; avoid amplifying overload.

### Cache and revalidation

**Symptoms:** identical public or revision-keyed data is rebuilt or retransferred.

**Options:** immutable versioned cache, conditional revalidation (ETag/If-None-Match), TTL, stale-while-revalidate, bounded in-process LRU, edge cache.

**Guardrails:** principal separation, revision invalidation, cache-key completeness, memory bounds, failure convergence, private/no-store policy.

A cache hit is not a correctness strategy. Define who invalidates it and what happens when an invalidation is lost.

### In-flight request sharing

**Symptoms:** two callers request the same resource before the first completes.

**Options:** shared promise, single-flight map, request-scoped cache, framework async-data key.

**Guardrails:** same auth scope, same query key, same freshness semantics, explicit force bypass, error propagation, cancellation ownership.

One caller must not cancel work another caller still needs.

### Scoped hydration

**Symptoms:** a detail lookup reloads a whole collection; sibling relations are fetched serially or without filters.

**Options:** detail-scoped relation queries, parallel relation hydration, batch relation load by parent ids.

**Guardrails:** output parity, missing-row behavior, abort propagation, authorization at the data source.

### Revalidation ownership

**Symptoms:** the mutation layer and the view layer both refresh the same state.

**Options:** mutation response is authoritative, mutation layer owns refresh, view owns refresh, shared non-forced refresh promise.

**Guardrails:** failed actions still reconcile authoritative state; no duplicate forced requests abort each other.

### Computation reuse

**Symptoms:** identical pure computation runs repeatedly for the same input.

**Options:** memoization, computed cache by stable key, precomputed index, single-pass grouping.

**Guardrails:** input identity, invalidation, memory bound, stale results, mutation safety.

### Narrow invalidation

**Symptoms:** one changed fact rerenders or recomputes unrelated work.

**Options:** stable props, fine-grained dependencies, computed stability, shallow immutable state, indexed lookups.

**Guardrails:** no stale dependencies, no lost updates, equivalent output.

### Lifecycle and scheduling

**Symptoms:** retained listeners, timers, requests, observers, or detached nodes; inactive pages continue scheduling work.

**Options:** scope disposal, abort controllers, visibility-aware scheduling, ref-counted shared work.

**Guardrails:** cleanup on every exit, exactly one active loop after resume, no work while inactive.

### Rendering and delivery

**Symptoms:** large initial bundles, oversized images, render-blocking resources, unvirtualized long lists, layout thrashing.

**Options:** code splitting, lazy hydration, responsive images, virtualization, transform/opacity animation, batched layout reads and writes.

**Guardrails:** SEO first packet, accessibility tree, focus restoration, layout stability, memory, feature readiness.

### Compression and hints

**Symptoms:** repetitive text payloads, or server think-time before critical resource discovery.

**Options:** Brotli or gzip, preload, preconnect, early hints.

**Guardrails:** CPU cost, proxy support, stable resource URLs, cacheability, redirects, browser support.

Do not add hints when the server responds immediately or the hinted resource is not reliably used.

## Timing protocol

When duration, rate, or load is the observation:

1. Warm up the path.
2. Run paired baseline/after samples under identical conditions.
3. Record runtime, hardware, and background load.
4. Report median and dispersion.
5. Treat effects inside noise as inconclusive.
6. Keep deterministic counts as the verdict when timing is secondary.

Never hide a regression behind a favorable average. Preserve raw samples.

## Thresholds and limits

Do not invent universal sample counts, batch sizes, time budgets, or partial-failure policy. Derive them from pinned API and storage limits, existing product and error contracts, observed workload and cardinality, or explicit user acceptance criteria.

Record the source and rationale for every threshold. If a choice changes behavior, risk, or cost and the evidence cannot settle it, ask at the approval gate.

## Anti-patterns

- optimizing without a reproduced cost;
- adding a cache before defining invalidation;
- batching unrelated writes into one transaction;
- parallelizing across authorization boundaries;
- replacing a bounded query with an unbounded in-memory scan;
- accepting timing noise as proof;
- hiding regressions behind averages;
- changing public contracts inside a performance refactor;
- fixing unrelated baseline failures silently;
- claiming field metrics from lab fixtures.
