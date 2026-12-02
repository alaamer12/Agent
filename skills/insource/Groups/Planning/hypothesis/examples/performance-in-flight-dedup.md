# Case — Share same-key in-flight work

Domain: performance (transfer volume, stability).

## Situation

Two synchronous startup paths request the same locale bundle before the first request completes. The second call aborts the first and starts another.

## Evidence

- Base locale: 2 requests, 1 abort.
- Dialect locale: 4 requests, 2 aborts.
- Bundles are public and keyed by locale.
- Explicit force refresh must still supersede.

## Competing hypotheses

1. **Duplicate in-flight work.** Both callers start the same key before either finishes. *Falsifier: the second request starts only after the first settles.*
2. **Cancellation is misowned.** The second caller aborts the first request, and neither result is retained. *Falsifier: the abort count stays at zero once callers share work.*
3. **The cache never stores the result.** *Falsifier: a third caller minutes later issues no request.*

The observations support (1) and (2) together: the duplicate is created by missing in-flight sharing, and the abort is the cancellation policy of the loser.

## Experiment

Same-key callers should share one in-flight operation. Force refresh should deliberately replace it. Normal callers must not cancel work another caller still needs.

- Add a store-local in-flight map keyed by locale.
- Return the active promise to normal callers.
- Bypass and supersede on explicit force.
- Clear the map with identity-guarded cleanup on success and error.
- Preserve parent/child precedence and revision ordering.

## Verification

- Call the loader twice immediately.
- Assert one request and no first-generation abort.
- Resolve child before parent and assert final precedence.
- Force a refresh and assert the previous in-flight entry is superseded, not left resolvable.
- Inject a failure and assert every sharer receives it.

## Result

- Base locale: 2 requests → 1.
- Dialect locale: 4 requests → 2.
- Aborts: 3 → 0.
- Precedence and force-refresh semantics unchanged.

## General lesson

Deduplicating work is only safe when the sharing key includes every dimension the result depends on, and when exactly one owner decides who may cancel it.
