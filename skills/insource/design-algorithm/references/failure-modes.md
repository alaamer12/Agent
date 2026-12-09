# Failure modes to hypothesise against

Use this list to generate failure hypotheses in Phase 2 and to classify breaks in Phase 4. For each
entry: ask the trigger question, and if the answer is "maybe", write it as a hypothesis with a test.

## Contents
1. Accumulation (unbounded growth)
2. Starvation and unfairness
3. Burst and peak behaviour
4. Faults, outages and recovery
5. Feedback loops and interactions
6. Assumption failure
7. Operability and observability
8. Correctness and ordering

---

## 1. Accumulation

| Failure | Trigger question | Typical test |
|---|---|---|
| **Unbounded active set** | Is there anything that enters the system and has no guaranteed exit? | Simulate long horizon with a fraction that never exits |
| **Slow leak** | Does a small per-item cost multiply by item count over months? | Project load at 1x, 10x and 100x the horizon |
| **Ghost items** | Can an item stop mattering without anyone telling the system? | Add a silent fraction to the survival model |
| **Debt build-up** | Does missed work get queued up for later? | Pause the system for a period, then observe the catch-up |

Typical fix families: hard time-to-live, state-based exit, decay of attention for items that do not change,
skip-to-now instead of replay.

## 2. Starvation and unfairness

| Failure | Trigger question | Typical test |
|---|---|---|
| **Strict-priority starvation** | If the top class is always busy, does the bottom class ever run? | Saturate the top class and measure the bottom's throughput |
| **Head-of-line blocking** | Can one slow or large item hold up many small ones? | Mix item sizes; look at tail latency |
| **Lateness blindness** | Does an item that is very overdue look the same as one that is barely due? | Compare ordering of two items with equal priority but different lateness |
| **Tenant or class monopoly** | Can one source of load crowd out all others? | Give one source 10x the traffic |

Typical fix families: guaranteed minimum shares between classes (weighted fair queueing, deficit round
robin), ordering by relative lateness (overdue time divided by the item's own interval), per-source caps.

## 3. Burst and peak behaviour

| Failure | Trigger question | Typical test |
|---|---|---|
| **Peak exceeds capacity** | What is the load at a sustained multiple of the average? | Sustained peak simulation, not a single spike |
| **Synchronised work** | Can many items become due at the same instant? | Look at the distribution of due times; add jitter |
| **Thundering herd** | After a pause or a deploy, does everything fire at once? | Restart the system and plot the first minute |
| **Spike on a hard edge** | Is there a cliff (a limit that bans or bills when crossed) rather than a slope? | Compare peak and burst rate against the cliff, not the average |

Typical fix families: jitter, spacing between calls, concurrency caps, elastic stretching of intervals
proportional to backlog depth.

## 4. Faults, outages and recovery

| Failure | Trigger question | Typical test |
|---|---|---|
| **Retry amplification** | Do failures cause more load than successes? | Fail 50% of calls and count total attempts |
| **Recovery overshoot** | After throttling or an outage, does the system immediately re-trigger the problem? | Simulate throttle, then ramp |
| **Restart amnesia** | Is any critical state only in memory? | Kill the process mid-run and check what is lost or duplicated |
| **Clock problems** | Does anything depend on wall-clock monotonicity, time zones, or DST? | Jump the clock; cross a day boundary |

Typical fix families: adaptive back-off (cut fast, recover slowly), circuit breakers, durable state,
idempotent work units, monotonic time for intervals.

## 5. Feedback loops and interactions

| Failure | Trigger question | Typical test |
|---|---|---|
| **Positive feedback** | Does overload cause behaviour that causes more overload? | Model the loop explicitly |
| **Mechanism collision** | Do two safeguards fight (one stretches intervals, one tightens them)? | Run the combined design, not each alone |
| **Oscillation** | Does a controller overreact and then overcorrect? | Step the load and watch the controller's output over time |
| **Shifted bottleneck** | After fixing the obvious limit, where does the next one appear? | Re-run the tests on the fixed design |

## 6. Assumption failure

| Failure | Trigger question | Typical test |
|---|---|---|
| **Wrong survival or distribution assumption** | If the assumed curve is off by half, does the design still hold? | Sweep the assumption across a wide range |
| **Wrong cost per unit** | If one unit of work costs 3x, what happens? | Scale the cost parameter |
| **Unknown limit** | Is a limit undocumented or inferred? | Treat it as lower than believed; keep margin and an adaptive valve |
| **Drift** | Will the workload shape change over time? | Compare two workload profiles |

The remedy is rarely "guess better". It is margin, plus telemetry that tells you early that the assumption
has failed (see `spec-template.md`).

## 7. Operability and observability

| Failure | Trigger question |
|---|---|
| **Invisible degradation** | Would anyone notice if the system were silently falling behind? |
| **Unexplainable behaviour** | Can an operator tell why item X was checked at time T? |
| **Untunable** | Does fixing a problem require a code change rather than a parameter? |
| **No off switch** | Can a bad mechanism be disabled without a deploy? |

## 8. Correctness and ordering

| Failure | Trigger question |
|---|---|
| **Duplicate work** | Can two workers pick up the same unit? |
| **Lost update** | Can concurrent updates overwrite each other? |
| **Stale decisions** | Does the algorithm decide using state that may have changed since it was read? |
| **Invariant violated under degradation** | When the pressure valve engages, do guarantees still hold? |
