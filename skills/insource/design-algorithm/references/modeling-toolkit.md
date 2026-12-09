# Modelling toolkit

How to test a hypothesis cheaply and honestly. Start at level 1 and stop as soon as the question is
answered.

## Contents
1. Back-of-envelope tools
2. Building an executable model
3. Sweeps, adversaries and long horizons
4. Reporting numbers honestly

---

## 1. Back-of-envelope tools

**Little's Law**: `L = lambda * W`. The average number of items in the system equals the arrival rate times
the average time each stays. It holds regardless of distribution, so it is the first tool for any "how many
active things will there be" question.

- If items arrive at 100/day and each lives 14 days, expect about 1,400 active at steady state, not 100.
- Per-stage version: active items in a stage = arrival rate x time spent in that stage (times the fraction
  that reach it).

**Work rate**: `work per minute = sum over stages of (active items in stage / interval of stage)`.
Equivalently: `arrival rate x total work units per item`. Use whichever is easier to check against the other;
if they disagree, one has a unit error.

**Utilisation**: `rho = demand / capacity`. Queues behave well far below 1 and degrade sharply approaching 1.
Aim for headroom, and state the headroom as a number ("2.5x the realistic steady state").

**Units check**: write units next to every number (per minute, per day, per item). Most arithmetic mistakes
in design work are a per-day figure used as per-hour.

**Rule for choosing the next tool**: if the back-of-envelope result is within 2x of a limit, or involves a
curve, a queue, or a time horizon, build the model. If it is 10x away from any limit in either direction, you
can stop.

## 2. Building an executable model

Write a small, throwaway model in whatever language is at hand (a short Python script is usually enough).
Do not look for a template to copy; the problem decides the shape. The structure that has proven reliable:

1. **Inputs at the top**, each labelled given / assumed / unknown. Nothing buried in the middle of a function.
2. **The candidate design as a pure function** (age -> interval, state -> next action). Pure functions are
   trivial to sweep and to compare.
3. **The assumption about reality as a separate function** (survival, arrival shape, cost). Keeping this apart
   from the design is what lets you vary it independently.
4. **An engine** that walks one item's life, or steps a clock, and accumulates counts.
5. **Printed output that answers the hypotheses directly**, one line per hypothesis, not a data dump.

When to use which style:

| Question | Model style |
|---|---|
| Steady-state load, expected cost per item | Analytical, or a per-item walk: step through one item's life and sum the work, weighted by the chance it is still alive |
| Interactions between classes, backlog, fairness, starvation | Discrete-time simulation with explicit queues |
| Rare events, tail behaviour | Monte Carlo with many runs and a fixed random seed |
| Controllers (valves, back-off) | Time-stepped simulation with a load profile as input |

For a time-stepped simulation, keep the clock explicit, make randomness seedable, and record time series for
backlog depth, throughput per class, and the controller's state. A plot or a few sampled rows often show
instantly what a summary statistic hides.

## 3. Sweeps, adversaries and long horizons

Run these three, in this order:

- **One-at-a-time sweeps**: vary one input across a wide range (0.5x to 3x of the believed value) and watch
  where the conclusion flips. The flip point is the real finding: "the design holds unless the exit rate falls
  below 15%".
- **Worst realistic input**: nothing exits early, cost at the high end, peak sustained rather than momentary.
- **Adversarial or degenerate input**: everything arrives at once, one source sends 10x, the clock jumps, the
  dependency is down for four hours.

And always include **a long horizon** (several times the longest item lifetime). Accumulation failures only
show up when the test runs longer than the thing that accumulates.

## 4. Reporting numbers honestly

- Say whether each figure is **computed** (you ran it), **derived** (arithmetic from stated inputs), or
  **assumed** (an input you chose).
- Give realistic and worst case together, with the budget beside them.
- State the margin. "Peak is 26.9 units/min against a budget of 30" is a different statement from "within
  budget".
- When a result is surprising, check it a second way before trusting it. A surprising number is as likely to
  be a bug in the model as a finding.
- List what the model does not capture. A model that ignores retries, for example, will understate load
  precisely when you need it most.
