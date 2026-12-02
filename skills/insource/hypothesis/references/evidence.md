# Evidence Design

Evidence is what moves a hypothesis from opinion to verdict. Design it before touching the implementation.

## Evidence ladder

Prefer the strongest evidence the question allows, and label which rung you reached:

| Strength | Examples | When it settles the question |
|---|---|---|
| Deterministic identity | counts, sizes, digests, status codes, row sets, ordered events, invariant checks | Any causal claim about volume, correctness, or shape |
| Reproduced behavior | a scripted reproduction, a failing test, a recorded trace | Any claim that a mechanism runs at all |
| Statistical observation | durations, rates, profiles with protocol and dispersion | Claims about speed, load, or frequency, after noise is characterized |
| Correlation | two metrics move together | Only to generate a hypothesis, never to confirm one |
| Source-reported or anecdotal | official docs, a user report, a single log line | Constraints and leads, never a verdict |

Never promote a lower rung into a higher one in the write-up. A timing win is not proof of causal work reduction; a correlation is not a cause.

## Cost classes

A cost class is one kind of price a system pays. Observations belong to the class of the mechanism they measure, and the closest observation wins over a convenient proxy.

| Class | Examples of cost | Observations closest to the cause |
|---|---|---|
| Volume | requests, operations, rows, records, bytes, files, round trips | counts by operation and collection |
| Time | latency, duration, build time, queue delay | measured duration with protocol and dispersion |
| Capacity | memory, storage, connections, tokens, money | retained/allocated counts and their bounds |
| Correctness | duplicate, missing, or wrong state; broken invariants | identity sets, digests, invariant checks |
| Stability | retries, aborts, flakiness, error rates | counts by identity and by cause |
| Experience | steps, focus order, layout shift, comprehension | structured observation and user-visible state |
| Risk | unauthorized access, exposed data, weak boundaries | enumerated cases with a pass/fail per case |

This table is illustrative, not exhaustive. A new class belongs when its decisive observation is not already covered by a row; state its observation rule and keep the row in the class table rather than inventing a new format.

## Deterministic instrumentation

Instrument boundaries the application or process owns:

- transport client or server handler;
- storage adapter or repository;
- cache key and hit/miss path;
- state store or scheduler;
- response or artifact serializer;
- UI render, paint, or focus layer.

Record operation name, arguments, result cardinality, start/end order, and cancellation. Keep instrumentation out of production unless the project deliberately ships it.

The same counter exists in every runtime. One boundary, one count, whatever the language:

```ts
// TypeScript: count at the client wrapper, not in each caller
const counter = { calls: 0 };
async function query(text: string, params: unknown[] = []) {
  counter.calls += 1;
  return client.query(text, params);
}
```

```python
# Python: a thin proxy around the driver records the same boundary
class CountingCursor:
    def __init__(self, cursor):
        self._cursor, self.calls = cursor, 0

    def execute(self, sql, params=()):
        self.calls += 1
        return self._cursor.execute(sql, params)
```

```go
// Go: a decorator over *sql.DB keeps the count at one seam
type countingDB struct {
    inner *sql.DB
    calls atomic.Int64
}

func (c *countingDB) QueryContext(ctx context.Context, q string, args ...any) (*sql.Rows, error) {
    c.calls.Add(1)
    return c.inner.QueryContext(ctx, q, args...)
}
```

The mechanisms differ; the observation does not: how many times did the boundary fire, with what input cardinality.

## Fixtures

Freeze fixtures before the baseline. Include:

- empty and singleton cases;
- boundary values around limits;
- normal and worst-case cardinality;
- success, partial failure, and total failure;
- authorized and unauthorized principals;
- stale and fresh revisions;
- concurrency, cancellation, and teardown.

Use factories or builders when the project has them. Do not scatter domain literals through test bodies.

## Noisy observations

When duration, rate, or load matters:

1. Warm up the path.
2. Run paired baseline/after samples under identical conditions.
3. Record runtime, hardware, and background load.
4. Report median and dispersion.
5. Treat effects inside noise as inconclusive.
6. Keep deterministic observations as the verdict when noise is secondary.

Never hide a regression behind a favorable average. Preserve raw samples.

## Thresholds and limits

Do not invent universal sample counts, batch sizes, time budgets, or partial-failure policy. Derive them from:

- pinned API, protocol, and storage limits;
- existing product, atomicity, and error contracts;
- observed workload and cardinality;
- explicit user acceptance criteria.

Record the source and rationale for every threshold. If a choice changes behavior, risk, or cost and the evidence cannot settle it, ask at the hypothesis approval gate.

## Guardrails

Define guardrails before the change:

- output digest or semantic equality;
- status, error class, and message identity;
- authorization and permission decisions;
- freshness, revision ordering, and staleness policy;
- atomicity, rollback, and partial-failure behavior;
- cancellation and stale-response protection;
- accessibility, focus, and visual behavior where relevant;
- resource bounds and lifetime;
- failure-set identity.

Guardrails are the acceptance criteria. A change that improves its target while breaking a guardrail has failed.

## Comparator

`scripts/compare_observations.py` compares two JSON objects using explicit directions:

```bash
python scripts/compare_observations.py before.json after.json \
  --lower rows_fetched \
  --lower requests \
  --same output_digest
```

The script does not choose thresholds or interpret semantics. The caller declares which observations must decrease, increase, or remain equal.

## Evidence labels

- **Deterministic:** count, shape, digest, status, identity set, or plan.
- **Timing:** measured duration or rate with protocol and dispersion.
- **Source-reported:** official documentation or primary source only.
- **Inferred:** plausible transfer without local proof.
- **Environment-limited:** not proven because a required environment was unavailable.

## Clean sweep exit

If the evidence cannot reproduce a meaningful difference, stop. Return:

- paths, data, and workloads inspected;
- observations captured;
- why the effect was absent or inside noise;
- which hypotheses were rejected and by what;
- confirmation that nothing changed.

Do not manufacture a verdict from a cosmetic refactor or a favorable anecdote.
