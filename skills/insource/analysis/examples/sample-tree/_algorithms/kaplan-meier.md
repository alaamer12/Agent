# Algorithm: Kaplan–Meier survival ("still open")

- **Used by:** lifecycle survival; funnel and time-to-sale quantiles (pending).
- **Input:** one `(duration, event)` per listing from `status-log`.
- **Origin:** standard (the Kaplan–Meier product-limit estimator).

## Definitions
| term | meaning |
|---|---|
| origin | `listed_at` |
| event | the listing leaves `open` (sold, closed, auto-closed): the curve answers "still open?" |
| censored | still open at the last successful poll: duration = `last_seen_open_at − listed_at`; vanished listings likewise |
| event duration | `exit_open_at − listed_at` (error ≤ `poll_gap`) |

## Procedure (pseudo-code)
```
S ← 1
FOR EACH distinct event time t in ascending order:
    at_risk ← number of listings with duration ≥ t
    exits   ← number of listings with event at exactly t
    S       ← S × (1 − exits / at_risk)
    record (t, at_risk, S)

value_at(m) ← S recorded at the last t ≤ m   (1 before the first event)
report value_at(m) for each milestone m
optional band: Greenwood variance, S² × Σ exits / (at_risk × (at_risk − exits))
mark a milestone TOO_FEW when at_risk is below the `at-risk` minimum
```

## Parameters
Algorithm-level only. The **cohort window** and the **milestones** are chosen by each chart that uses the algorithm.

| name | value | reason |
|---|---|---|
| minimum at risk | unit sample minimum `at-risk` ([`_states.md`](../_states.md)) | below it a milestone is `TOO_FEW` |

## Gotchas
- Censoring is the point: dropping still-open listings makes the curve fall too fast.
- A channel that auto-closes at day 21 has S(21 d) = 0 by rule, not by selling.
- Events at the same time are one step.

## Validation

- **Worked example** (10 listings, two still open): the computed milestones match the table in the `survival` chart (80 %, 60 %, 40 %, 27 %), and dropping the two open listings instead of censoring them gives 12.5 % at the last milestone, which shows why censoring matters.
- **Properties:** the curve never rises · with no censoring it equals the plain empirical survival fraction.

**Not yet validated:** behaviour with heavy polling gaps on real data (open decision O-4).
**Review:** standard method; no review needed beyond the polling question.
