# Worked example: a re-check scheduler for a rate-limited source

A condensed run of the full loop on one problem, so you can see what each phase produces. The domain is
deliberately generic; the numbers were produced by a small throwaway per-item model written for this
example (one function for the cadence, one for the assumed survival curve, one loop summing the work), not
recalled.

**The problem as the user stated it:** a service discovers new items from an external source about 100 times a
day. Each item must be re-checked repeatedly to see whether its status or activity changed. New items matter
most, so early re-checks should be frequent (every 2 minutes) and fade to about twice a day by day 14. A
separate discovery poll runs once a minute. The source throttles aggressively and has an undocumented cliff
somewhere in the low hundreds of requests in a short window. The user's worry: "it will look fine today and
starve in a month."

---

## Phase 1 - Frame

| Quantity | Value | Status |
|---|---|---|
| Arrivals | ~100 items/day | given |
| Item lifetime in the system | up to 14 days | assumed (design choice) |
| Discovery poll | 1 request/min | given |
| Re-check cadence | 2 min at birth, ~12 h at day 14 | given |
| Share of items that stop mattering early | ~20% on day 1, ~70% by day 7 | **assumed** |
| Share of items that go silent and never formally close | ~40% | **assumed** |
| Source's hard cliff | low hundreds of requests per short window | inferred |
| Working budget | 25-30 requests/min | chosen with margin below the cliff |

Invariants: never approach the cliff; no item may go unchecked indefinitely; an outage must not create a
permanent backlog.

## Phase 2 - Hypotheses

- **H1 (design):** a cadence that decays smoothly with age keeps steady-state load well under budget.
- **H2 (design):** a stepped-tier cadence does the same with less load.
- **H3 (failure):** if silent items are never retired, load grows without bound.
- **H4 (failure):** during sustained peak arrivals, strict priority for young items freezes older items.
- **H5 (failure):** after a throttle or outage, replaying missed checks creates a permanent backlog.
- **H6 (assumption):** the design still holds if far fewer items exit early than assumed.

Two structurally different candidates: **A** smooth linear-in-age interval; **B** seven stepped tiers.

## Phase 3 - Tests

Little's Law first: 100/day x 14 days means about 1,400 active items at steady state, not 100. Then the
per-item walk (computed):

| Candidate | Checks per item (worst) | Load, worst | Load, realistic | Load, sustained 3x arrivals |
|---|---|---|---|---|
| A: smooth decay | 169 | 12.7 /min | 9.6 /min | 26.9 /min |
| B: stepped tiers | 90 | 7.3 /min | 5.3 /min | 13.9 /min |

(Loads include the 1/min discovery poll.)

Accumulation test for H3, with 40% of items never retiring and checked twice a day forever (computed):

| Days running | Stuck items | Extra load |
|---|---|---|
| 14 | 560 | +0.8 /min |
| 90 | 3,600 | +5.0 /min |
| 365 | 14,600 | +20.3 /min |

## Phase 4 - Diagnosis

- **H1 held, narrowly.** Candidate A is fine on average (9.6 /min) but a sustained 3x peak lands at 26.9 /min,
  right against the 25-30 budget. The average hid the problem. Root cause: too many checks per item.
- **H2 held, with margin.** Candidate B costs about half as much per item. The apparent cost is coarser
  freshness inside each tier, which is acceptable here because status changes are slow relative to tier width.
- **H3 broke.** Today's load is fine; day 365's is not. This is exactly the "fine today, starves in a month"
  failure. Class: unbounded active set (accumulation).
- **H4 broke by reasoning, not by simulation.** With strict priority, a saturated young lane consumes every
  slot; older items are never reached. Class: strict-priority starvation. Worth confirming in a time-stepped
  simulation before finalising the quanta.
- **H5 broke by reasoning.** Replaying every missed check after an outage fires a burst that can itself
  trigger throttling. Class: debt build-up plus recovery overshoot.
- **H6 inconclusive.** Needs a sweep over the exit rate; recorded as an open assumption with telemetry.

## Phase 5 - Mechanisms, each tied to a failure

| Mechanism | Removes | Guarantees | Costs |
|---|---|---|---|
| Hard expiry at the horizon (14 days) | H3 | Active set converges to a fixed ceiling | Very old items stop being tracked |
| Fade out items whose state has not changed across several checks (stretch interval 1.5x, capped) | H3, load | Silent items cost less over time | Slight staleness for quiet items |
| Immediate exit on a terminal state | H3 | No checks after the item is finished | None |
| Lanes (young / middle / old) served by **deficit-weighted round robin** with quanta 6 : 3 : 2 | H4 | Under full saturation each lane gets at least 54.5% / 27.3% / 18.2% of re-check slots; an empty lane's share goes to the others | Quanta need tuning with real data |
| Order within a lane by **relative lateness** (overdue time divided by the item's own interval) | H4 | A very late item rises regardless of its cadence | One extra computation per pick |
| **Skip to now**: a missed item gets one check, next check scheduled from the present | H5 | Outages never leave a backlog to replay | Intermediate states are not observed |
| **Elastic stretch**: multiply all intervals by 1.0 / 1.35 / 1.75 as the due-backlog crosses thresholds | H1 peak, H5 | Everyone slows slightly before anyone is dropped; backlog drains by itself | Temporarily lower freshness |
| **Adaptive breaker** on throttle responses: halve rate (floor), pause the oldest lane, ramp back slowly | the unknown cliff | Rate is cut fast and restored slowly, so recovery does not re-trigger the limit | Slower recovery |
| Jitter of about +/-10% on every interval | synchronised work | Prevents lockstep bursts | None meaningful |
| Concurrency cap of a few workers with minimum spacing | the cliff | No instantaneous bursts | Slightly lower peak throughput |

Candidate B is chosen as the cadence (half the load of A, same qualitative guarantees); A's smooth curve is
kept as a documented alternative if freshness inside tiers proves too coarse.

## Phase 6 - Re-verification (what should be rerun on the combined design)

- Realistic steady state, worst case, and sustained 3x: confirm margin against the budget with the stretch
  and fade mechanisms active, because they lower load and should change the assumed survival curve.
- Saturate all lanes at once and measure realised shares against the 54.5 / 27.3 / 18.2 guarantee.
- Simulate a four-hour outage and confirm one catch-up check per item and no rebound burst.
- Simulate a throttle storm and confirm the breaker recovers without oscillating.

## Phase 7 - Specification highlights

- **Guaranteed:** bounded active set; a minimum share for every lane; no outage backlog.
- **Not guaranteed:** per-item freshness during stretch; accuracy of the exit-rate assumption.
- **Tripwires:** due-backlog depth, active-set size trending upward after day 14, throttle responses per hour,
  realised lane shares, and the observed exit rate versus the 20% / 70% assumption.
- **Open assumption:** the exit and silence rates. They drive everything, so measuring them in the first
  week is the cheapest way to confirm or reshape the design.

## What this example shows about the method

The design that looked best (smooth decay) was not the one chosen; the failure that mattered most (silent
accumulation) did not show up in any single-day test; and two of the mechanisms (skip-to-now, lane minimums)
came from failure hypotheses rather than from a known named algorithm. The named technique (deficit round
robin) was adopted late, as the answer to one specific diagnosed failure, after its assumptions were
checked against the problem.
